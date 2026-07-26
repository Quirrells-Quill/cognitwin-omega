import os
import sys
import datetime
import json
import numpy as np
from sqlalchemy import text
from typing import Dict, Any

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.connect import engine, SessionLocal
from db.schema import EventRecord, ACMCellRecord, TwinBaselineRecord, AlertRecord
from fusion.pipeline import get_pipeline

def replay_bulk_data():
    print("=== CogniTwin-Omega Bulk Data Replay ===")
    
    db = SessionLocal()
    pipeline = get_pipeline()
    
    print("Fetching events from database...")
    events = db.query(EventRecord).order_by(EventRecord.event_timestamp).all()
    print(f"Loaded {len(events)} events.")
    
    if not events:
        print("No events found. Did you run generate_bulk_data.py?")
        return

    print("Clearing old replay state (ACM, Twin, Alerts)...")
    db.query(ACMCellRecord).delete()
    db.query(TwinBaselineRecord).delete()
    db.query(AlertRecord).delete()
    db.commit()

    print("Processing events chronologically...")
    
    window_start = events[0].event_timestamp
    events_window = []
    
    # For rolling twin baselines, we'll keep a simple rolling buffer per user
    user_buffers = {}
    
    # Process batch sizes for performance
    alerts_to_insert = []
    
    for i, ev in enumerate(events):
        event_dict = {
            "event_timestamp": ev.event_timestamp,
            "source_node_id": ev.source_node_id,
            "target_node_id": ev.target_node_id,
            "hr_role_cluster": ev.hr_role_cluster,
            "device_fingerprint": ev.device_fingerprint,
            "network_latency_ms": ev.network_latency_ms,
            "geo_distance_km": ev.geo_distance_km,
            "bytes_transferred": ev.bytes_transferred,
            "dwell_time_ms": ev.dwell_time_ms,
            "ui_network_delta_ms": ev.ui_network_delta_ms,
            "typing_cadence_variance": ev.typing_cadence_variance,
            "active_jira_ticket": ev.active_jira_ticket,
            "days_to_quarter_end": ev.days_to_quarter_end,
            "attack_type": ev.attack_type
        }
        
        events_window.append(event_dict)
        
        # 1. Update ACM and Score Event
        score_res = pipeline.score_event(event_dict, skip_shap=True)
        
        # Buffer Alert
        alerts_to_insert.append({
            "event_id": ev.event_id,
            "y_hat": score_res["y_hat"],
            "s1": score_res["S1"],
            "s2": score_res["S2"],
            "gate_decision": score_res["gate_decision"],
            "shap_json": json.dumps(score_res["shap_groups"]), # simplified
            "timestamp": ev.event_timestamp,
            "attack_type": score_res["attack_type"]
        })
        
        # Update user rolling buffer
        u = ev.source_node_id
        if u not in user_buffers:
            user_buffers[u] = []
        user_buffers[u].append(event_dict)
        if len(user_buffers[u]) > 100:  # keep last 100
            user_buffers[u].pop(0)
            
        # 2. Every 5 simulated minutes, build Graph Snapshot & Twin Baselines
        time_diff = (ev.event_timestamp - window_start).total_seconds()
        if time_diff >= 300: # 5 minutes
            pipeline.update_graph_snapshot(events_window)
            
            # Save graph snapshot record (mocking count)
            # In real system, this would come from temporal_gnn
            
            # We do NOT save twin_baselines and graph_snapshots to DB here to save time.
            # We just update the in-memory models.
            
            events_window = []
            window_start = ev.event_timestamp
            
        if i % 5000 == 0 and i > 0:
            print(f"  Processed {i} / {len(events)} events...")
            
    # Persist living ACM to DB
    print("Saving ACM state...")
    cells = []
    for (s, o), p in pipeline.acm_model.acm_store.items():
        cells.append(ACMCellRecord(
            subject_id=s,
            object_id=o,
            mu_freq=p["mu_freq"],
            sigma_freq=p["sigma_freq"],
            mu_time=p["mu_time"],
            sigma_time=p["sigma_time"],
            last_updated=events[-1].event_timestamp
        ))
    db.add_all(cells)
    db.commit()
    
    print("Saving Alert Records...")
    batch_size = 5000
    for i in range(0, len(alerts_to_insert), batch_size):
        batch = alerts_to_insert[i:i+batch_size]
        # attack_type is not in AlertRecord in db/schema.py, it's inside shap_json usually, but we have it as a column now?
        # Wait, I added attack_type to EventRecord, NOT AlertRecord!
        # AlertRecord has shap_json. Let's just insert standard fields.
        db.add_all([AlertRecord(
            event_id=a["event_id"],
            y_hat=a["y_hat"],
            s1=a["s1"],
            s2=a["s2"],
            gate_decision=a["gate_decision"],
            shap_json=a["shap_json"],
            timestamp=a["timestamp"]
        ) for a in batch])
        db.commit()
    
    print("Replay Complete!")

if __name__ == "__main__":
    replay_bulk_data()
