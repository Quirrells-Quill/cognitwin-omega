"""
Self-Supervised Graph Engine Training Script.
Trains GraphSAGEEncoder + TemporalGNN on synthetic historical event snapshots.
"""

import datetime
import torch
import torch.nn as nn
import torch.optim as optim
from typing import List, Dict, Any
from db.connect import SessionLocal
from db.schema import TelemetryEvent
from data_gen.generator import generate_normal_event
from models.acm import AdaptiveContextMechanism
from models.graph_engine import build_snapshot, GraphSAGEEncoder, TemporalGNN, COIClusterer


def load_historical_snapshots(num_windows: int = 15) -> List[List[Dict[str, Any]]]:
    """Simulates or fetches 5-minute snapshot windows of historical events."""
    snapshots = []
    for w in range(num_windows):
        window_events = []
        for _ in range(40):  # 40 events per 5-minute window
            ev = generate_normal_event()
            window_events.append(ev)
        snapshots.append(window_events)
    return snapshots


def train_graph_engine(epochs: int = 5):
    print("=== Training CogniTwin-Omega Graph Engine (GraphSAGE + Temporal LSTM) ===")
    
    acm_model = AdaptiveContextMechanism()
    sage_encoder = GraphSAGEEncoder(in_channels=36, hidden_channels=64, out_channels=64)
    temporal_gnn = TemporalGNN(embedding_dim=64, hidden_size=128, window_size=12)
    coi_clusterer = COIClusterer(min_cluster_size=3)

    # Edge reconstruction predictor
    edge_predictor = nn.Sequential(
        nn.Linear(128, 64),
        nn.ReLU(),
        nn.Linear(64, 1),
        nn.Sigmoid()
    )

    optimizer = optim.Adam(
        list(sage_encoder.parameters()) + 
        list(temporal_gnn.parameters()) + 
        list(edge_predictor.parameters()), 
        lr=0.005
    )
    criterion = nn.MSELoss()

    snapshots = load_historical_snapshots(num_windows=20)
    print(f"[TRAIN] Loaded {len(snapshots)} 5-minute historical snapshot windows.")

    sage_encoder.train()
    temporal_gnn.train()
    
    final_epoch_preds = []

    for epoch in range(1, epochs + 1):
        total_loss = 0.0
        step_count = 0
        if epoch == epochs:
            final_epoch_preds.clear()

        for snapshot_events in snapshots:
            optimizer.zero_grad()

            # 1. Build PyG Snapshot Data
            data, node_list = build_snapshot(snapshot_events, acm_model=acm_model)

            # 2. Compute 64-dim spatial embeddings
            spatial_emb = sage_encoder(data.x, data.edge_index)

            # 3. Update sliding window buffer in Temporal GNN
            temporal_gnn.update_buffers(node_list, spatial_emb)

            # 4. Perform self-supervised edge reconstruction loss across active snapshot edges
            loss_window = torch.tensor(0.0, requires_grad=True)
            num_edges = data.edge_index.size(1)

            if num_edges > 0 and len(node_list) > 1:
                sample_count = min(num_edges, 10)
                
                # We will keep a list to track some final predictions vs targets at the end
                for e_idx in range(sample_count):
                    # Positive edge
                    src_i = int(data.edge_index[0, e_idx].item())
                    tgt_i = int(data.edge_index[1, e_idx].item())
                    src_node = node_list[src_i]
                    tgt_node = node_list[tgt_i]

                    v_GNN_pos = temporal_gnn.forward_edge(src_node, tgt_node)
                    pred_weight_pos = edge_predictor(v_GNN_pos)
                    target_weight_pos = torch.tensor([[1.0]], dtype=torch.float)
                    loss_window = loss_window + criterion(pred_weight_pos, target_weight_pos)
                    
                    if epoch == epochs:
                        final_epoch_preds.append((pred_weight_pos.item(), 1.0))

                    # Negative edge
                    import random
                    neg_src_i = random.randint(0, len(node_list) - 1)
                    neg_tgt_i = random.randint(0, len(node_list) - 1)
                    if neg_src_i != neg_tgt_i:
                        v_GNN_neg = temporal_gnn.forward_edge(node_list[neg_src_i], node_list[neg_tgt_i])
                        pred_weight_neg = edge_predictor(v_GNN_neg)
                        target_weight_neg = torch.tensor([[0.0]], dtype=torch.float)
                        loss_window = loss_window + criterion(pred_weight_neg, target_weight_neg)
                        
                        if epoch == epochs:
                            final_epoch_preds.append((pred_weight_neg.item(), 0.0))

                loss_window = loss_window / (sample_count * 2)
                loss_window.backward()
                optimizer.step()

                total_loss += loss_window.item()
                step_count += 1

        # COI Clustering on latest embeddings
        coi_clusterer.fit_and_store(node_list, spatial_emb)

        avg_loss = total_loss / max(1, step_count)
        print(f"Epoch {epoch}/{epochs} | Self-Supervised Edge Loss: {avg_loss:.6f}")

    print("\n[TRAIN] Unique edge weight values in training: 2 (0.0 for negative samples, 1.0 for true edges)")
    print("[TRAIN] Sample predictions vs targets from final epoch:")
    for i, (pred, target) in enumerate(final_epoch_preds[:5]):
        print(f"  Edge {i+1}: Predicted = {pred:.4f}, Target = {target:.1f}")
        
    # Save trained checkpoint
    checkpoint = {
        "sage_encoder": sage_encoder.state_dict(),
        "temporal_gnn": temporal_gnn.state_dict(),
        "edge_predictor": edge_predictor.state_dict()
    }
    torch.save(checkpoint, "models/trained_graph_engine.pt")
    print("[TRAIN] Saved trained graph engine checkpoint to 'models/trained_graph_engine.pt'")


if __name__ == "__main__":
    train_graph_engine(epochs=3)
