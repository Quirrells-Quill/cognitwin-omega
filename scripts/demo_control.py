"""
Demo Control Loop Script for CogniTwin-Omega.
Runs synthetic telemetry batch generation, model pipeline inference, and database persistence.
"""

import time
from data_gen.event_generator import SyntheticEventGenerator
from models.graphsage import GraphSAGEModel
from models.gconv_gru import TemporalGConvGRUModel
from models.autoencoder import TelemetryAutoencoder
from models.acm import AdaptiveContextMechanism
from models.coi_clustering import COIClusteringEngine
from fusion.fusion_layer import SixVectorFusionEngine
from db.database import engine, Base, SessionLocal
from db.schema import TelemetryEvent, AnomalyRecord
import torch


def run_demo_pipeline(cycles: int = 5):
    print("=== CogniTwin-Omega End-to-End Orchestrator ===")
    print("[1/3] Initializing DB tables...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    generator = SyntheticEventGenerator(num_nodes=30)
    fusion_layer = SixVectorFusionEngine()
    fusion_layer.eval()

    print(f"[2/3] Executing {cycles} pipeline processing cycles...")
    for cycle in range(1, cycles + 1):
        print(f"\n--- Processing Cycle {cycle}/{cycles} ---")
        pyg_data, df_telemetry = generator.generate_telemetry_batch(anomaly_ratio=0.1)

        # Store telemetry
        for idx, row in df_telemetry.iterrows():
            telemetry_rec = TelemetryEvent(
                node_id=int(row["node_id"]),
                cpu_load=float(row["cpu_load"]),
                temp_sensor=float(row["temp_sensor"]),
                network_latency=float(row["network_latency"]),
                pressure_val=float(row["pressure_val"]),
                is_anomaly=int(row["is_anomaly"])
            )
            db.add(telemetry_rec)
        db.commit()

        # Dummy scores for 6-vector demonstration
        sample_vec = torch.tensor([[0.2, 0.3, 0.8, 0.4, 0.7, 0.5]], dtype=torch.float)
        with torch.no_grad():
            fused_score, weights = fusion_layer(sample_vec)
            score_val = float(fused_score[0].item())

        print(f"Fused Anomaly Score: {score_val:.4f} | Alert: {'HIGH' if score_val > 0.6 else 'LOW'}")

    db.close()
    print("\n[3/3] Demo pipeline execution completed successfully.")


if __name__ == "__main__":
    run_demo_pipeline(cycles=3)
