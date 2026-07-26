"""
Cyber-Physical Attack Simulation Script for CogniTwin-Omega.
Simulates False Data Injection Attack (FDIA), Man-in-the-Middle (MITM), and Node Compromise vectors.
"""

import time
import requests
import numpy as np

API_URL = "http://127.0.0.1:8000"


def simulate_fdia_attack():
    """Simulates a False Data Injection Attack targeting physical sensors."""
    print("[SIMULATION] Launching False Data Injection Attack (FDIA)...")
    payload = {
        "graphsage_score": 0.35,
        "gconv_gru_score": 0.40,
        "autoencoder_score": 0.95,  # High physical reconstruction error
        "acm_context_score": 0.88,
        "coi_outlier_score": 0.20,
        "heuristic_risk_score": 0.90
    }
    try:
        res = requests.post(f"{API_URL}/predict", json=payload, timeout=5)
        print(f"FDIA Prediction Result: {res.json()}")
        exp = requests.post(f"{API_URL}/explain", json=payload, timeout=5)
        print(f"FDIA SHAP Feature Attributions: {exp.json()}")
    except Exception as e:
        print(f"API Connection Error (Make sure uvicorn backend is running): {e}")


def simulate_node_compromise():
    """Simulates Node Compromise with topological and COI cluster anomaly spikes."""
    print("\n[SIMULATION] Launching Node Compromise Attack Vector...")
    payload = {
        "graphsage_score": 0.92,  # High graph structural anomaly
        "gconv_gru_score": 0.89,  # Temporal shift
        "autoencoder_score": 0.45,
        "acm_context_score": 0.78,
        "coi_outlier_score": 0.95,  # Deviates from COI cluster
        "heuristic_risk_score": 0.85
    }
    try:
        res = requests.post(f"{API_URL}/predict", json=payload, timeout=5)
        print(f"Node Compromise Result: {res.json()}")
    except Exception as e:
        print(f"API Connection Error: {e}")


if __name__ == "__main__":
    print("=== CogniTwin-Omega Attack Simulator ===")
    simulate_fdia_attack()
    simulate_node_compromise()
