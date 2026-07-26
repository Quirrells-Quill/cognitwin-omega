import torch
import torch.nn as nn
from typing import Tuple

# --- Vector Dimension Constants ---
DIM_GNN = 128     # v_gnn: TemporalGNN output
DIM_COI = 8       # v_coi: COIClusterer output
DIM_COG = 16      # v_cog: CognitiveAutoencoder bottleneck
DIM_TWIN = 4      # v_twindev: TwinDeviation output
DIM_CTX = 8       # v_ctx: ContextVector output
DIM_ENV = 9       # v_env: EnvVector output
DIM_MASTER = DIM_GNN + DIM_COI + DIM_COG + DIM_TWIN + DIM_CTX + DIM_ENV  # 173

DIM_STRUCTURAL = DIM_GNN + DIM_COI   # 136
DIM_BEHAVIORAL = DIM_COG + DIM_TWIN + DIM_ENV  # 29


def build_master_vector(
    v_gnn: torch.Tensor,
    v_coi: torch.Tensor,
    v_cog: torch.Tensor,
    v_twindev: torch.Tensor,
    v_ctx: torch.Tensor,
    v_env: torch.Tensor,
) -> torch.Tensor:
    """
    Concatenates the 6 sub-vectors into a master feature vector of shape [1, 172].
    Asserts each sub-vector has the expected shape before concatenation.
    """
    assert v_gnn.shape == (1, DIM_GNN),     f"v_gnn shape mismatch: expected (1,{DIM_GNN}), got {v_gnn.shape}"
    assert v_coi.shape == (1, DIM_COI),     f"v_coi shape mismatch: expected (1,{DIM_COI}), got {v_coi.shape}"
    assert v_cog.shape == (1, DIM_COG),     f"v_cog shape mismatch: expected (1,{DIM_COG}), got {v_cog.shape}"
    assert v_twindev.shape == (1, DIM_TWIN), f"v_twindev shape mismatch: expected (1,{DIM_TWIN}), got {v_twindev.shape}"
    assert v_ctx.shape == (1, DIM_CTX),     f"v_ctx shape mismatch: expected (1,{DIM_CTX}), got {v_ctx.shape}"
    assert v_env.shape == (1, DIM_ENV),     f"v_env shape mismatch: expected (1,{DIM_ENV}), got {v_env.shape}"

    master = torch.cat([v_gnn, v_coi, v_cog, v_twindev, v_ctx, v_env], dim=-1)
    assert master.shape == (1, DIM_MASTER), f"Master vector shape mismatch: {master.shape}"
    return master


class FusionMLP(nn.Module):
    """
    Master Fusion MLP: [1,172] -> [1,1] producing y_hat (dashboard confidence display).
    Architecture: Linear(172,64)->ReLU->Dropout(0.2)->Linear(64,16)->ReLU->Linear(16,1)->Sigmoid
    """

    def __init__(self):
        super(FusionMLP, self).__init__()
        self.net = nn.Sequential(
            nn.Linear(DIM_MASTER, 64),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(64, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid()
        )

    def forward(self, master_vector: torch.Tensor) -> torch.Tensor:
        return self.net(master_vector)


class StructuralHead(nn.Module):
    """
    MLP1 — Structural Head: [v_gnn || v_coi] (136-dim) -> S1 scalar score.
    Captures graph topology, temporal patterns, and COI cluster boundary signals.
    """

    def __init__(self):
        super(StructuralHead, self).__init__()
        self.net = nn.Sequential(
            nn.Linear(DIM_STRUCTURAL, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )

    def forward(self, v_gnn: torch.Tensor, v_coi: torch.Tensor) -> torch.Tensor:
        x = torch.cat([v_gnn, v_coi], dim=-1)
        return self.net(x)


class BehavioralHead(nn.Module):
    """
    MLP2 — Behavioral Head: [v_cog || v_twindev || v_env] (28-dim) -> S2 scalar score.
    Captures cognitive/biometric anomaly, twin deviation, and environmental context.
    """

    def __init__(self):
        super(BehavioralHead, self).__init__()
        self.net = nn.Sequential(
            nn.Linear(DIM_BEHAVIORAL, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )

    def forward(
        self, v_cog: torch.Tensor, v_twindev: torch.Tensor, v_env: torch.Tensor
    ) -> torch.Tensor:
        x = torch.cat([v_cog, v_twindev, v_env], dim=-1)
        return self.net(x)


def separation_of_privilege_gate(
    S1: float,
    S2: float,
    v_ctx: torch.Tensor,
    tau1: float = 0.7,
    tau2: float = 0.7,
) -> str:
    """
    Separation-of-Privilege Gate implementing dual-head gating logic with context dampening.

    Context Neutralizes Deviation Rule:
      If active_jira_ticket (v_ctx dim 0 == 1.0): multiply S1 and S2 by 0.5 before threshold check.

    Gate Outcomes:
      AUTO_BLOCK          : S1 >= tau1 AND S2 >= tau2
      ABSTAIN_ESCALATE    : One of S1/S2 exceeds threshold (ambiguous, escalate to analyst)
      ALLOW               : Neither S1 nor S2 exceeds threshold
    """
    ctx_flat = v_ctx.squeeze().tolist()
    has_approved_ticket = float(ctx_flat[0]) >= 0.5 if len(ctx_flat) > 0 else False

    # Context dampening: authorized work context reduces suspicion
    s1_eff = S1 * 0.5 if has_approved_ticket else S1
    s2_eff = S2 * 0.5 if has_approved_ticket else S2

    s1_triggered = s1_eff >= tau1
    s2_triggered = s2_eff >= tau2

    if s1_triggered and s2_triggered:
        return "AUTO_BLOCK"
    elif s1_triggered or s2_triggered:
        return "ABSTAIN_ESCALATE"
    else:
        return "ALLOW"


class SixVectorFusionEngine(nn.Module):
    """
    Legacy 6-scalar-vector gating fusion layer (retained for backwards compatibility).
    """

    def __init__(self, in_features: int = 6, hidden_dim: int = 16):
        super(SixVectorFusionEngine, self).__init__()
        self.gate_network = nn.Sequential(
            nn.Linear(in_features, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, in_features),
            nn.Sigmoid()
        )
        self.mlp = nn.Sequential(
            nn.Linear(in_features, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(hidden_dim, 8),
            nn.ReLU(),
            nn.Linear(8, 1),
            nn.Sigmoid()
        )

    def forward(self, vector_6d: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        gate_weights = self.gate_network(vector_6d)
        gated_vectors = vector_6d * gate_weights
        final_score = self.mlp(gated_vectors)
        return final_score, gate_weights
