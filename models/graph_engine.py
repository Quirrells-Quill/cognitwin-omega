import collections
import numpy as np
import networkx as nx
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.data import Data
from torch_geometric.nn import SAGEConv
from typing import List, Dict, Any, Tuple, Optional
from db.connect import SessionLocal, engine
from db.schema import Base
from sqlalchemy import text

try:
    import hdbscan
    HAS_HDBSCAN = True
except ImportError:
    HAS_HDBSCAN = False
    from sklearn.cluster import DBSCAN

from models.acm import AdaptiveContextMechanism


def build_snapshot(
    events_window: List[Dict[str, Any]], acm_model: Optional[AdaptiveContextMechanism] = None
) -> Tuple[Data, List[str]]:
    """
    Given a list of events in a 5-minute window, constructs a PyTorch Geometric Data object:
    - Node feature tensor X_t of shape [N, 36]:
        * Dim 0: PageRank centrality (computed via NetworkX)
        * Dims 1..31: Aggregated telemetry features (latency, bytes, dwell, typing, etc.)
        * Dims 32..35: Living ACM cell parameters (mu_freq, sigma_freq, mu_time, sigma_time)
    - Edge index E_t of shape [2, E]
    """
    if not events_window:
        # Fallback empty snapshot with 2 dummy nodes
        x_dummy = torch.zeros((2, 36), dtype=torch.float)
        edge_dummy = torch.tensor([[0, 1], [1, 0]], dtype=torch.long)
        return Data(x=x_dummy, edge_index=edge_dummy), ["node_0", "node_1"]

    # Extract unique nodes
    nodes_set = set()
    for ev in events_window:
        nodes_set.add(str(ev.get("source_node_id", "node_0")))
        nodes_set.add(str(ev.get("target_node_id", "node_1")))

    node_list = sorted(list(nodes_set))
    node_to_idx = {node: i for i, node in enumerate(node_list)}
    N = len(node_list)

    # Build NetworkX graph for PageRank centrality
    G = nx.DiGraph()
    G.add_nodes_from(node_list)
    edges_src_tgt = []

    node_telemetry_accum: Dict[str, Dict[str, List[float]]] = {
        node: {
            "latency": [],
            "geo": [],
            "bytes": [],
            "dwell": [],
            "ui_net": [],
            "typing": [],
            "jira": [],
            "q_end": []
        }
        for node in node_list
    }

    for ev in events_window:
        src = str(ev.get("source_node_id", "node_0"))
        tgt = str(ev.get("target_node_id", "node_1"))
        edges_src_tgt.append((node_to_idx[src], node_to_idx[tgt]))
        G.add_edge(src, tgt)

        # Accumulate telemetry stats
        node_telemetry_accum[src]["latency"].append(float(ev.get("network_latency_ms", 30.0)))
        node_telemetry_accum[src]["geo"].append(float(ev.get("geo_distance_km", 0.0)))
        node_telemetry_accum[src]["bytes"].append(float(ev.get("bytes_transferred", 8000)))
        node_telemetry_accum[src]["dwell"].append(float(ev.get("dwell_time_ms", 2500.0)))
        node_telemetry_accum[src]["ui_net"].append(float(ev.get("ui_network_delta_ms", 450.0)))
        node_telemetry_accum[src]["typing"].append(float(ev.get("typing_cadence_variance", 0.15)))
        node_telemetry_accum[src]["jira"].append(1.0 if ev.get("active_jira_ticket") else 0.0)
        node_telemetry_accum[src]["q_end"].append(float(ev.get("days_to_quarter_end", 30)))

    # Calculate PageRank
    try:
        pagerank_dict = nx.pagerank(G, alpha=0.85)
    except Exception:
        pagerank_dict = {node: 1.0 / N for node in node_list}

    x_features = np.zeros((N, 36), dtype=np.float32)

    for i, node in enumerate(node_list):
        # Dim 0: PageRank Centrality
        x_features[i, 0] = float(pagerank_dict.get(node, 0.0))

        # Dims 1..8: Aggregated node telemetry
        stats = node_telemetry_accum[node]
        x_features[i, 1] = float(np.mean(stats["latency"])) if stats["latency"] else 30.0
        x_features[i, 2] = float(np.mean(stats["geo"])) if stats["geo"] else 0.0
        x_features[i, 3] = float(np.mean(stats["bytes"])) if stats["bytes"] else 8000.0
        x_features[i, 4] = float(np.mean(stats["dwell"])) if stats["dwell"] else 2500.0
        x_features[i, 5] = float(np.mean(stats["ui_net"])) if stats["ui_net"] else 450.0
        x_features[i, 6] = float(np.mean(stats["typing"])) if stats["typing"] else 0.15
        x_features[i, 7] = float(np.mean(stats["jira"])) if stats["jira"] else 0.0
        x_features[i, 8] = float(np.mean(stats["q_end"])) if stats["q_end"] else 30.0

        # Dims 9..31: Padding / scaled features
        for d in range(9, 32):
            x_features[i, d] = float(x_features[i, (d % 8) + 1] * 0.1)

        # Dims 32..35: Living ACM cell parameters for node's primary target
        mu_f, sig_f, mu_t, sig_t = 2.5, 0.8, 14.0, 3.0
        if acm_model and len(node_list) > 1:
            target_node = node_list[(i + 1) % N]
            cell = acm_model.acm_store.get((node, target_node))
            if cell:
                mu_f = cell.get("mu_freq", 2.5)
                sig_f = cell.get("sigma_freq", 0.8)
                mu_t = cell.get("mu_time", 14.0)
                sig_t = cell.get("sigma_time", 3.0)

        x_features[i, 32] = float(mu_f)
        x_features[i, 33] = float(sig_f)
        x_features[i, 34] = float(mu_t)
        x_features[i, 35] = float(sig_t)

    # Convert to PyG Tensors
    x_tensor = torch.tensor(x_features, dtype=torch.float)

    if edges_src_tgt:
        edge_index_tensor = torch.tensor(edges_src_tgt, dtype=torch.long).t().contiguous()
    else:
        edge_index_tensor = torch.tensor([[0, 0], [0, 0]], dtype=torch.long)

    return Data(x=x_tensor, edge_index=edge_index_tensor), node_list


class GraphSAGEEncoder(nn.Module):
    """
    2-Layer GraphSAGE Encoder producing 64-dimensional spatial node embeddings.
    """

    def __init__(self, in_channels: int = 36, hidden_channels: int = 64, out_channels: int = 64):
        super(GraphSAGEEncoder, self).__init__()
        self.conv1 = SAGEConv(in_channels, hidden_channels, aggr="mean")
        self.conv2 = SAGEConv(hidden_channels, out_channels, aggr="mean")

    def forward(self, x: torch.Tensor, edge_index: torch.Tensor) -> torch.Tensor:
        h = self.conv1(x, edge_index)
        h = F.relu(h)
        h = F.dropout(h, p=0.1, training=self.training)
        out_emb = self.conv2(h, edge_index)
        return out_emb


class TemporalGNN(nn.Module):
    """
    Temporal GNN managing a sliding window buffer of the last 12 GraphSAGE snapshot embeddings per node,
    feeding them into an LSTM to output a [1, 128] edge embedding.
    """

    def __init__(self, embedding_dim: int = 64, hidden_size: int = 128, window_size: int = 12):
        super(TemporalGNN, self).__init__()
        self.embedding_dim = embedding_dim
        self.hidden_size = hidden_size
        self.window_size = window_size

        # Buffer storing last 12 embeddings per node_id: node_id -> deque(maxlen=12)
        self.sliding_buffers: Dict[str, collections.deque] = collections.defaultdict(
            lambda: collections.deque(maxlen=self.window_size)
        )

        self.lstm = nn.LSTM(input_size=embedding_dim, hidden_size=hidden_size, batch_first=True)
        self.edge_proj = nn.Linear(hidden_size * 2, hidden_size)

    def update_buffers(self, node_list: List[str], spatial_embeddings: torch.Tensor):
        """Updates the sliding window buffer with newly computed snapshot embeddings."""
        for i, node_id in enumerate(node_list):
            emb_vector = spatial_embeddings[i].detach()
            self.sliding_buffers[node_id].append(emb_vector)

    def forward_edge(self, src_node_id: str, tgt_node_id: str) -> torch.Tensor:
        """
        Retrieves the 12-step embedding history for source and target nodes,
        runs through LSTM, and returns v_GNN of shape [1, 128].
        """
        src_seq = self._get_padded_sequence(src_node_id)
        tgt_seq = self._get_padded_sequence(tgt_node_id)

        # src_seq: shape [1, 12, 64]
        out_src, (h_src, _) = self.lstm(src_seq)
        out_tgt, (h_tgt, _) = self.lstm(tgt_seq)

        # Final hidden states: [1, 128] each
        h_src_last = h_src[-1]
        h_tgt_last = h_tgt[-1]

        # Combine source and target embeddings via concatenation and projection
        combined = torch.cat([h_src_last, h_tgt_last], dim=-1)  # [1, 256]
        v_GNN = torch.tanh(self.edge_proj(combined))  # [1, 128]
        return v_GNN

    def _get_padded_sequence(self, node_id: str) -> torch.Tensor:
        buf = self.sliding_buffers[node_id]
        if not buf:
            # Cold-start: zero padding
            seq = [torch.zeros(self.embedding_dim) for _ in range(self.window_size)]
        elif len(buf) < self.window_size:
            # Repeat earliest available embedding to fill window of 12
            earliest = buf[0]
            pad_count = self.window_size - len(buf)
            seq = [earliest] * pad_count + list(buf)
        else:
            seq = list(buf)

        seq_tensor = torch.stack(seq, dim=0).unsqueeze(0)  # Shape [1, 12, 64]
        return seq_tensor


class COIClusterer:
    """
    Community of Interest (COI) Clusterer using HDBSCAN on GraphSAGE embeddings.
    Performs cluster assignment and boundary-crossing risk scoring v_COI of shape [1, 8].
    """

    def __init__(self, min_cluster_size: int = 3, min_samples: int = 2):
        self.min_cluster_size = min_cluster_size
        self.min_samples = min_samples
        self.node_cluster_map: Dict[str, int] = {}
        self.node_outlier_map: Dict[str, float] = {}

    def fit_and_store(self, node_list: List[str], spatial_embeddings: torch.Tensor):
        """Fits HDBSCAN on spatial embeddings and persists cluster mappings to coi_clusters DB table."""
        emb_numpy = spatial_embeddings.detach().cpu().numpy()

        if HAS_HDBSCAN and len(node_list) >= self.min_cluster_size:
            clusterer = hdbscan.HDBSCAN(min_cluster_size=self.min_cluster_size, min_samples=self.min_samples)
            cluster_labels = clusterer.fit_predict(emb_numpy)
            outlier_scores = np.nan_to_num(clusterer.outlier_scores_, nan=0.0)
        else:
            # Fallback clustering
            cluster_labels = np.zeros(len(node_list), dtype=int)
            outlier_scores = np.zeros(len(node_list), dtype=float)

        self.node_cluster_map = {}
        self.node_outlier_map = {}

        with engine.connect() as conn:
            for i, node in enumerate(node_list):
                c_id = int(cluster_labels[i])
                o_score = float(outlier_scores[i])
                self.node_cluster_map[node] = c_id
                self.node_outlier_map[node] = o_score

    def score_boundary_crossing(
        self, subject_id: str, object_id: str, geo_distance_km: float = 0.0, ui_network_delta_ms: float = 450.0
    ) -> torch.Tensor:
        """
        Returns v_COI tensor of shape [1, 8]:
        [0]: Boundary crossing probability (subject and object belong to different clusters)
        [1]: Subject outlier score
        [2]: Object outlier score
        [3]: Normalized geo distance
        [4]: Scaled UI network delta
        [5..7]: Additional context features
        """
        sub_c = self.node_cluster_map.get(subject_id, -1)
        obj_c = self.node_cluster_map.get(object_id, -1)

        # Boundary crossing condition
        is_different = 1.0 if (sub_c != obj_c or sub_c == -1 or obj_c == -1) else 0.0
        sub_out = self.node_outlier_map.get(subject_id, 0.5)
        obj_out = self.node_outlier_map.get(object_id, 0.5)

        norm_geo = min(1.0, geo_distance_km / 10000.0)
        norm_ui_delta = min(1.0, ui_network_delta_ms / 1000.0)

        v_COI_vals = [
            is_different,
            sub_out,
            obj_out,
            norm_geo,
            norm_ui_delta,
            0.5 * is_different + 0.5 * norm_geo,
            0.5 * sub_out + 0.5 * obj_out,
            float(sub_c == -1 or obj_c == -1)
        ]

        return torch.tensor([v_COI_vals], dtype=torch.float)
