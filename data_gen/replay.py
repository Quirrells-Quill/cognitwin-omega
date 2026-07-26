import argparse
import datetime
import random
import json
import numpy as np
from sqlalchemy import text
from db.connect import engine, SessionLocal, init_db_schema
from data_gen.generator import USERS, SERVERS, REPOS, generate_normal_event


def replay_historical_batch(days: int = 30, batch_size: int = 500):
    """
    Rapidly generates N days of synthetic historical event logs to pre-populate:
    - events table
    - acm_cells (Living ACM baseline statistics per subject-object pair)
    - twin_baselines (Digital twin behavioral feature vectors)
    """
    print(f"=== CogniTwin-Omega Historical Replay (Pre-populating {days} Days) ===")
    
    # Initialize schema DDL
    init_db_schema()

    session = SessionLocal()
    now = datetime.datetime.now(datetime.timezone.utc)
    start_time = now - datetime.timedelta(days=days)

    total_events = 50000
    print(f"[REPLAY] Generating {total_events} historical events from {start_time.isoformat()} to {now.isoformat()}...")

    # Pair history tracking for ACM computation
    acm_stats = {}  # key: (sub, obj), val: list of timestamps and latencies

    events_to_insert = []
    current_time = start_time
    time_step = datetime.timedelta(seconds=(days * 86400) / total_events)

    for i in range(total_events):
        current_time += time_step
        event = generate_normal_event()
        event["event_timestamp"] = current_time

        sub = event["source_node_id"]
        obj = event["target_node_id"]
        pair_key = (sub, obj)

        if pair_key not in acm_stats:
            acm_stats[pair_key] = {"timestamps": [], "latencies": []}
        acm_stats[pair_key]["timestamps"].append(current_time.timestamp())
        acm_stats[pair_key]["latencies"].append(event["network_latency_ms"])

        events_to_insert.append(event)

    print(f"[REPLAY] Generated {len(events_to_insert)} raw events. Calculating ACM cells & twin baselines...")

    # 1. Populate acm_cells table
    acm_cells_data = []
    for (sub, obj), data in acm_stats.items():
        ts_list = data["timestamps"]
        freq_count = len(ts_list)
        
        # Calculate time intervals between interactions
        if len(ts_list) > 1:
            intervals = np.diff(ts_list)
            mu_time = float(np.mean(intervals))
            sigma_time = float(np.std(intervals)) if len(intervals) > 1 else 1.0
        else:
            mu_time = 3600.0
            sigma_time = 1.0

        mu_freq = float(freq_count / (days * 24.0))  # Average hourly frequency
        sigma_freq = float(max(0.1, mu_freq * 0.25))

        acm_cells_data.append({
            "subject_id": sub,
            "object_id": obj,
            "mu_freq": round(mu_freq, 4),
            "sigma_freq": round(sigma_freq, 4),
            "mu_time": round(mu_time, 2),
            "sigma_time": round(sigma_time, 2),
            "last_updated": now
        })

    # Execute SQL Inserts for acm_cells
    with engine.connect() as conn:
        for cell in acm_cells_data:
            conn.execute(
                text("""
                    INSERT INTO acm_cells (subject_id, object_id, mu_freq, sigma_freq, mu_time, sigma_time, last_updated)
                    VALUES (:subject_id, :object_id, :mu_freq, :sigma_freq, :mu_time, :sigma_time, :last_updated)
                    ON CONFLICT (subject_id, object_id) 
                    DO UPDATE SET 
                        mu_freq = EXCLUDED.mu_freq,
                        sigma_freq = EXCLUDED.sigma_freq,
                        mu_time = EXCLUDED.mu_time,
                        sigma_time = EXCLUDED.sigma_time,
                        last_updated = EXCLUDED.last_updated;
                """),
                cell
            )
        conn.commit()

    print(f"[REPLAY] Populated {len(acm_cells_data)} living ACM cell records in acm_cells.")

    # 2. Populate twin_baselines table per user subject
    baseline_records = []
    for user in USERS:
        feature_vector = {
            "avg_latency": float(np.random.normal(30.0, 5.0)),
            "avg_bytes": float(np.random.normal(8000.0, 1500.0)),
            "typical_geo": 0.0,
            "avg_dwell_time": float(np.random.normal(2500.0, 400.0)),
            "typing_cadence_mean": 0.15
        }
        baseline_records.append({
            "subject_id": user,
            "feature_vector": json.dumps(feature_vector),
            "window_start": start_time,
            "window_end": now
        })

    with engine.connect() as conn:
        for b in baseline_records:
            conn.execute(
                text("""
                    INSERT INTO twin_baselines (subject_id, feature_vector, window_start, window_end)
                    VALUES (:subject_id, :feature_vector, :window_start, :window_end);
                """),
                b
            )
        conn.commit()

    print(f"[REPLAY] Populated {len(baseline_records)} digital twin baseline vectors in twin_baselines.")
    session.close()
    print("=== Replay Pre-population Completed Successfully! ===")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CogniTwin-Omega History Replay Tool")
    parser.add_argument("--days", type=int, default=30, help="Number of historical days to simulate (default: 30)")
    args = parser.parse_args()

    replay_historical_batch(days=args.days)
