"""
SHAP-based explainability for CogniTwin-Omega fusion layer.
Computes per-vector group SHAP contributions and maps them to
human-readable physics-language report cards.
"""

import json
import math
import numpy as np
import torch
import shap
from typing import Dict, Any, List, Tuple, Optional
from fusion.fusion_layer import (
    FusionMLP,
    DIM_GNN, DIM_COI, DIM_COG, DIM_TWIN, DIM_CTX, DIM_ENV, DIM_MASTER,
)

# Vector group slice indices within the [1, 172] master vector
_SLICES: Dict[str, Tuple[int, int]] = {
    "v_gnn":    (0,                         DIM_GNN),
    "v_coi":    (DIM_GNN,                   DIM_GNN + DIM_COI),
    "v_cog":    (DIM_GNN + DIM_COI,         DIM_GNN + DIM_COI + DIM_COG),
    "v_twindev":(DIM_GNN + DIM_COI + DIM_COG,
                 DIM_GNN + DIM_COI + DIM_COG + DIM_TWIN),
    "v_ctx":    (DIM_GNN + DIM_COI + DIM_COG + DIM_TWIN,
                 DIM_GNN + DIM_COI + DIM_COG + DIM_TWIN + DIM_CTX),
    "v_env":    (DIM_GNN + DIM_COI + DIM_COG + DIM_TWIN + DIM_CTX,
                 DIM_MASTER),
}

# Human-readable group labels for the report card
_GROUP_LABELS: Dict[str, str] = {
    "v_gnn":    "Temporal Graph Topology",
    "v_coi":    "Chinese Wall Boundary Crossing",
    "v_cog":    "Cognitive Entropy",
    "v_twindev":"Digital Twin Deviation",
    "v_ctx":    "Context Authorization",
    "v_env":    "Environmental Fingerprint",
}


def _make_wrapper(fusion_mlp: FusionMLP):
    """Returns a numpy-in / numpy-out wrapper for SHAP compatibility."""
    fusion_mlp.eval()

    def _predict(x_numpy: np.ndarray) -> np.ndarray:
        with torch.no_grad():
            t = torch.tensor(x_numpy, dtype=torch.float)
            out = fusion_mlp(t)
        return out.numpy()

    return _predict


def compute_shap(
    master_vector: torch.Tensor,
    fusion_mlp: FusionMLP,
    background_size: int = 50,
) -> Dict[str, float]:
    """
    Computes per-feature SHAP values for the given master_vector using
    KernelExplainer (works with any model; avoids torch compilation issues).

    Aggregates the 172 raw SHAP values into 6 group sums — one per sub-vector:
      v_gnn, v_coi, v_cog, v_twindev, v_ctx, v_env

    Returns a dict: { "v_gnn": float, "v_coi": float, ... }
    """
    mv_np = master_vector.detach().cpu().numpy()     # shape (1, 172)
    predict_fn = _make_wrapper(fusion_mlp)

    # Background distribution: random normal centred on master vector
    rng = np.random.default_rng(seed=42)
    background = rng.normal(
        loc=mv_np.mean(),
        scale=max(mv_np.std(), 0.1),
        size=(background_size, DIM_MASTER),
    ).astype(np.float32)

    explainer = shap.KernelExplainer(predict_fn, background)
    # nsamples="auto" → typically ~2*D+2048; use a smaller budget for speed
    raw_shap = explainer.shap_values(mv_np, nsamples=256, silent=True)

    # raw_shap may be list (multi-output) or ndarray (single-output)
    if isinstance(raw_shap, list):
        raw_shap = raw_shap[0]
    shap_flat = np.array(raw_shap).flatten()   # (172,)

    # Aggregate into 6 group sums
    group_shap: Dict[str, float] = {}
    for group, (lo, hi) in _SLICES.items():
        group_shap[group] = float(np.sum(shap_flat[lo:hi]))

    return group_shap


def _pct_str(value: float, invert: bool = False) -> str:
    """Converts a raw SHAP contribution to a signed percentage string."""
    pct = value * 100.0
    if invert:
        pct = -pct
    sign = "+" if pct >= 0 else ""
    return f"{sign}{pct:.0f}%"


def _risk_label(shap_val: float, threshold: float = 0.02) -> str:
    if shap_val > threshold:
        return "ELEVATED"
    elif shap_val < -threshold:
        return "SUPPRESSED"
    return "NOMINAL"


def to_physics_report(
    shap_groups: Dict[str, float],
    event: Dict[str, Any],
    gate_decision: str,
    S1: float = 0.0,
    S2: float = 0.0,
    y_hat: float = 0.0,
    attack_type: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Maps SHAP group contributions into a human-readable JSON report card
    the frontend can render directly.

    Physics-language mapping:
      v_cog    → Cognitive Entropy
      v_ctx    → Context Authorization
      v_twindev → Digital Twin Deviation
      v_coi    → Chinese Wall Boundary Crossing
      v_gnn    → Temporal Graph Topology
      v_env    → Environmental Fingerprint
    """
    has_ticket  = bool(event.get("active_jira_ticket", False))
    is_on_call  = bool(event.get("is_on_call", False))
    mgr_override = bool(event.get("manager_override_active", False))
    geo_km      = float(event.get("geo_distance_km", 0.0))
    typing_var  = float(event.get("typing_cadence_variance", 0.15))
    ui_delta    = float(event.get("ui_network_delta_ms", 450.0))
    latency     = float(event.get("network_latency_ms", 30.0))
    twin_s      = shap_groups.get("v_twindev", 0.0)
    cog_s       = shap_groups.get("v_cog", 0.0)
    coi_s       = shap_groups.get("v_coi", 0.0)
    gnn_s       = shap_groups.get("v_gnn", 0.0)
    ctx_s       = shap_groups.get("v_ctx", 0.0)
    env_s       = shap_groups.get("v_env", 0.0)

    # --- per-card narrative building ---

    # Cognitive Entropy card
    entity_type = event.get("entity_type", "user")
    human_variance_pct = int((1.0 - min(typing_var / 0.15, 1.0)) * 100)
    
    if entity_type in ["service_account", "edge_device"]:
        cog_detail = f"expected zero variance for {entity_type} (baseline OT/IoT behavior)"
        if ui_delta < 20.0:
            cog_detail += " · automated API access profile"
    else:
        cog_detail = (
            f"{_pct_str(-human_variance_pct / 100.0)} human variance"
            if typing_var < 0.05
            else f"typing cadence {typing_var:.3f} σ"
        )
        if ui_delta < 20.0:
            cog_detail += " · machine-speed UI delta detected"

    # Context Authorization card
    approvals = []
    if has_ticket:  approvals.append("Jira ticket")
    if is_on_call:  approvals.append("on-call rotation")
    if mgr_override: approvals.append("manager override")
    ctx_approval_pct = int(len(approvals) / 3.0 * 100)
    ctx_detail = (
        f"{ctx_approval_pct}% approval · " + ", ".join(approvals)
        if approvals
        else "0% approval · no active authorization found"
    )

    # Digital Twin Deviation card
    twin_pct = int(min(abs(twin_s) * 500.0, 100.0))
    twin_direction = "above" if twin_s > 0 else "within"
    twin_detail = f"+{twin_pct}% divergence from 30-day baseline" if twin_s > 0.01 \
        else f"within normal baseline envelope"

    # Chinese Wall / COI Boundary card
    coi_crossing = coi_s > 0.01
    coi_detail = (
        "unfamiliar cluster — boundary crossing detected"
        if coi_crossing
        else "within known Community of Interest cluster"
    )

    # Temporal Graph Topology card
    gnn_detail = (
        f"lateral path anomaly score {_pct_str(gnn_s)}"
        if abs(gnn_s) > 0.01
        else "edge traversal consistent with historical graph"
    )

    # Environmental Fingerprint card
    device_fp = str(event.get("device_fingerprint", ""))
    fp_trusted = "foreign" not in device_fp and "unrecognized" not in device_fp
    env_detail_parts = []
    if not fp_trusted:
        env_detail_parts.append("unrecognized device fingerprint")
    if geo_km > 1000.0:
        env_detail_parts.append(f"geo jump {geo_km:.0f} km")
    if latency > 200.0:
        env_detail_parts.append(f"high latency {latency:.0f} ms")
    env_detail = " · ".join(env_detail_parts) if env_detail_parts else "trusted device, normal geography"

    # Assemble the report card
    report_cards = [
        {
            "dimension": "Cognitive Entropy",
            "icon": "brain",
            "shap_contribution": round(cog_s, 4),
            "risk_level": _risk_label(cog_s),
            "detail": cog_detail,
        },
        {
            "dimension": "Context Authorization",
            "icon": "shield-check",
            "shap_contribution": round(ctx_s, 4),
            "risk_level": _risk_label(-ctx_s),       # negative ctx shap = lack of auth
            "detail": ctx_detail,
        },
        {
            "dimension": "Digital Twin Deviation",
            "icon": "activity",
            "shap_contribution": round(twin_s, 4),
            "risk_level": _risk_label(twin_s),
            "detail": twin_detail,
        },
        {
            "dimension": "Chinese Wall Boundary Crossing",
            "icon": "git-branch",
            "shap_contribution": round(coi_s, 4),
            "risk_level": "ELEVATED" if coi_crossing else "NOMINAL",
            "detail": coi_detail,
        },
        {
            "dimension": "Temporal Graph Topology",
            "icon": "share-2",
            "shap_contribution": round(gnn_s, 4),
            "risk_level": _risk_label(gnn_s),
            "detail": gnn_detail,
        },
        {
            "dimension": "Environmental Fingerprint",
            "icon": "monitor",
            "shap_contribution": round(env_s, 4),
            "risk_level": _risk_label(env_s),
            "detail": env_detail,
        },
    ]

    # Sort cards by absolute SHAP contribution (highest driver first)
    report_cards.sort(key=lambda c: abs(c["shap_contribution"]), reverse=True)

    # Gate decision human narrative
    if attack_type == "INSIDER_DRIFT":
        gate_narrative = "v_Ctx and gradual v_TwinDev shift remained within threshold — behavioral evolution, not anomaly."
    else:
        gate_narrative = {
            "AUTO_BLOCK":         "Session automatically blocked. Both structural and behavioural anomaly heads exceeded threshold simultaneously.",
            "ABSTAIN_ESCALATE":   "Ambiguous signal. One anomaly head exceeded threshold. Escalated to human analyst for review.",
            "ALLOW":              "Access permitted. Both anomaly heads within acceptable bounds.",
        }.get(gate_decision, gate_decision)

    return {
        "gate_decision": gate_decision,
        "gate_narrative": gate_narrative,
        "y_hat": round(y_hat, 4),
        "S1": round(S1, 4),
        "S2": round(S2, 4),
        "attack_type": attack_type,
        "source_node": str(event.get("source_node_id", "unknown")),
        "target_node": str(event.get("target_node_id", "unknown")),
        "hr_role_cluster": str(event.get("hr_role_cluster", "unknown")),
        "entity_type": str(event.get("entity_type", "user")),
        "report_cards": report_cards,
        "shap_groups": {k: round(v, 4) for k, v in shap_groups.items()},
    }
