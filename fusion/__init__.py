"""
Fusion Layer Package for CogniTwin-Omega.
"""

from .fusion_layer import (
    build_master_vector,
    FusionMLP,
    StructuralHead,
    BehavioralHead,
    separation_of_privilege_gate,
    SixVectorFusionEngine,
    DIM_MASTER,
    DIM_STRUCTURAL,
    DIM_BEHAVIORAL,
)
from .pipeline import CognitiveTwinPipeline, get_pipeline
from .explain import compute_shap, to_physics_report

__all__ = [
    "build_master_vector",
    "FusionMLP",
    "StructuralHead",
    "BehavioralHead",
    "separation_of_privilege_gate",
    "SixVectorFusionEngine",
    "DIM_MASTER",
    "DIM_STRUCTURAL",
    "DIM_BEHAVIORAL",
    "CognitiveTwinPipeline",
    "get_pipeline",
    "compute_shap",
    "to_physics_report",
]
