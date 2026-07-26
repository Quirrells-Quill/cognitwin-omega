import math
import numpy as np
import torch
import torch.nn as nn
from typing import Dict, Any, Tuple, Optional, List


class AdaptiveContextMechanism(nn.Module):
    """
    Living Access Control Matrix (ACM) & Adaptive Context Mechanism.
    Tracks subject-object interaction dynamics (access frequency and time of day)
    with online exponential moving average updates and role-based cold start initialization.
    """

    def __init__(self, alpha: float = 0.1, feature_dim: int = 16):
        super(AdaptiveContextMechanism, self).__init__()
        self.alpha = alpha  # Exponential moving average learning rate
        self.feature_dim = feature_dim

        # In-memory living ACM store: key -> (subject_id, object_id)
        # value -> {"mu_freq": float, "sigma_freq": float, "mu_time": float, "sigma_time": float}
        self.acm_store: Dict[Tuple[str, str], Dict[str, float]] = {}

        # Neural Context Gating Network
        self.context_gate = nn.Sequential(
            nn.Linear(feature_dim * 2, 16),
            nn.Tanh(),
            nn.Linear(16, 1),
            nn.Sigmoid()
        )
        self.output_proj = nn.Linear(feature_dim, 1)

    def cold_start_init(
        self, new_subject_id: str, hr_role_cluster: str, role_subject_map: Optional[Dict[str, str]] = None
    ) -> None:
        """
        If no cell exists for a new subject, initializes its cell parameters as the centroid
        (mean of mu/sigma) of all cells belonging to role peers in the same hr_role_cluster.
        """
        peer_cells: List[Tuple[str, Dict[str, float]]] = []

        if role_subject_map:
            for (sub, obj), cell in self.acm_store.items():
                if role_subject_map.get(sub) == hr_role_cluster and sub != new_subject_id:
                    peer_cells.append((obj, cell))

        # Default fallback values if no role peers exist in store yet
        if not peer_cells:
            default_objs = ["server_prod_01", "server_db_01", "repo_core_01"]
            for obj in default_objs:
                self.acm_store[(new_subject_id, obj)] = {
                    "mu_freq": 2.5,
                    "sigma_freq": 0.8,
                    "mu_time": 14.0,  # 2:00 PM peak
                    "sigma_time": 3.0,
                }
            return

        # Compute centroid across role peers for each target object
        obj_grouped: Dict[str, List[Dict[str, float]]] = {}
        for obj, cell in peer_cells:
            if obj not in obj_grouped:
                obj_grouped[obj] = []
            obj_grouped[obj].append(cell)

        for obj, cells in obj_grouped.items():
            mean_mu_freq = float(np.mean([c["mu_freq"] for c in cells]))
            mean_sigma_freq = float(np.mean([c["sigma_freq"] for c in cells]))
            mean_mu_time = float(np.mean([c["mu_time"] for c in cells]))
            mean_sigma_time = float(np.mean([c["sigma_time"] for c in cells]))

            self.acm_store[(new_subject_id, obj)] = {
                "mu_freq": mean_mu_freq,
                "sigma_freq": max(0.1, mean_sigma_freq),
                "mu_time": mean_mu_time,
                "sigma_time": max(0.5, mean_sigma_time),
            }

    def update_cell(self, subject_id: str, object_id: str, observed_freq: float, observed_hour: float) -> None:
        """
        Updates Beta/Gaussian parameters for (subject, object) pair using exponential moving average.
        """
        key = (subject_id, object_id)
        if key not in self.acm_store:
            self.acm_store[key] = {
                "mu_freq": 0.0,
                "sigma_freq": 1.0,
                "mu_time": float(observed_hour),
                "sigma_time": 2.0,
            }
            return

        cell = self.acm_store[key]
        a = self.alpha

        # EMA update for mean
        new_mu_freq = (1.0 - a) * cell["mu_freq"] + a * observed_freq
        new_mu_time = (1.0 - a) * cell["mu_time"] + a * observed_hour

        # EMA update for variance / std dev
        diff_freq = abs(observed_freq - cell["mu_freq"])
        diff_time = abs(observed_hour - cell["mu_time"])

        new_sigma_freq = (1.0 - a) * cell["sigma_freq"] + a * max(0.1, diff_freq)
        new_sigma_time = (1.0 - a) * cell["sigma_time"] + a * max(0.5, diff_time)

        cell["mu_freq"] = new_mu_freq
        cell["sigma_freq"] = new_sigma_freq
        cell["mu_time"] = new_mu_time
        cell["sigma_time"] = new_sigma_time

    def score_cell(self, subject_id: str, object_id: str, observed_freq: float, observed_hour: float) -> float:
        """
        Calculates an anomaly probability score [0.0, 1.0] for the given interaction observation.
        """
        key = (subject_id, object_id)
        if key not in self.acm_store:
            # Unseen subject-object pair -> High initial anomaly score
            return 0.85

        cell = self.acm_store[key]

        # Calculate Z-scores for frequency and hour of day
        z_freq = abs(observed_freq - cell["mu_freq"]) / max(0.1, cell["sigma_freq"])
        
        # Circular hour difference (24h clock)
        hour_diff = abs(observed_hour - cell["mu_time"])
        hour_diff = min(hour_diff, 24.0 - hour_diff)
        z_time = hour_diff / max(0.5, cell["sigma_time"])

        # Combined z-score mapped to probability
        combined_z = math.sqrt(z_freq ** 2 + z_time ** 2)
        anomaly_prob = 1.0 / (1.0 + math.exp(-1.2 * (combined_z - 2.0)))
        return round(float(anomaly_prob), 4)

    def get_subject_cells(self, subject_id: str) -> List[Dict[str, Any]]:
        """
        Returns all learned object interactions and distributions for a given subject.
        """
        cells = []
        for (sub, obj), cell in self.acm_store.items():
            if sub == subject_id:
                cells.append({
                    "target_id": obj,
                    "mu_freq": cell["mu_freq"],
                    "mu_time": cell["mu_time"]
                })
        return cells

    def forward(self, physical_feats: torch.Tensor, cyber_feats: torch.Tensor) -> torch.Tensor:
        combined = torch.cat([physical_feats, cyber_feats], dim=-1)
        gate_weight = self.context_gate(combined)
        contextual_emb = gate_weight * physical_feats + (1.0 - gate_weight) * cyber_feats
        context_score = torch.sigmoid(self.output_proj(contextual_emb))
        return context_score
