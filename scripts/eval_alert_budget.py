import os
import sys
import random

# Ensure the root directory is in sys.path so we can import from project modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from data_gen.generator import (
    generate_normal_event,
    ATTACK_INJECTORS
)
from fusion.pipeline import get_pipeline

def evaluate_alert_budget(n_normal=9900):
    print(f"=== Evaluating False Positive Rate at Realistic Alert Budget (Top 1%) ===")
    
    pipeline = get_pipeline()
    events_to_score = []
    
    # 1. Generate Normal Events
    print(f"Generating {n_normal} normal events...")
    for i in range(n_normal):
        # random user
        user = f"user_{random.randint(1, 100):03d}"
        ev = generate_normal_event(user)
        ev["is_true_attack"] = False
        events_to_score.append(ev)
        
    # 2. Generate Attack Events
    attack_types_to_inject = [
        "credential_misuse",
        "impossible_travel",
        "machine_speed",
        "privilege_escalation",
        "brute_force",
        "credential_stuffing",
        "device_spoofing"
    ]
    
    n_attacks = 100 # Approx 1% of total dataset
    attacks_per_type = n_attacks // len(attack_types_to_inject)
    print(f"Generating ~{attacks_per_type * len(attack_types_to_inject)} attack events...")
    
    for atk_type in attack_types_to_inject:
        injector = ATTACK_INJECTORS[atk_type]
        for _ in range(attacks_per_type):
            res = injector()
            # Handle sequence if it returns a list (e.g. concept drift, but we're only using single event attacks here)
            if isinstance(res, list):
                for r in res:
                    r["is_true_attack"] = True
                    events_to_score.append(r)
            else:
                res["is_true_attack"] = True
                events_to_score.append(res)
                
    # 3. Shuffle and Score
    random.shuffle(events_to_score)
    print(f"Total events to score: {len(events_to_score)}")
    print("Scoring events through the pipeline (this may take a minute)...")
    
    scored_results = []
    for idx, ev in enumerate(events_to_score):
        if idx > 0 and idx % 1000 == 0:
            print(f"  Scored {idx} events...")
        is_attack = ev.pop("is_true_attack")
        
        # Score event (disable SHAP to speed up evaluation)
        result = pipeline.score_event(ev, skip_shap=True)
        scored_results.append({
            "y_hat": result["y_hat"],
            "is_true_attack": is_attack,
            "gate_decision": result["gate_decision"]
        })
        
    # 4. Sort by y_hat descending
    scored_results.sort(key=lambda x: x["y_hat"], reverse=True)
    
    # 5. Evaluate Top 1%
    top_1_percent_count = max(1, len(scored_results) // 100)
    top_events = scored_results[:top_1_percent_count]
    
    true_attacks_in_top = sum(1 for e in top_events if e["is_true_attack"])
    false_positives_in_top = top_1_percent_count - true_attacks_in_top
    
    total_true_attacks = sum(1 for e in scored_results if e["is_true_attack"])
    
    precision = (true_attacks_in_top / top_1_percent_count) * 100.0 if top_1_percent_count > 0 else 0
    recall = (true_attacks_in_top / total_true_attacks) * 100.0 if total_true_attacks > 0 else 0
    
    print("\n--- Evaluation Results (Top 1% Alert Budget) ---")
    print(f"Total Events: {len(scored_results)}")
    print(f"Total True Attacks: {total_true_attacks}")
    print(f"Alert Budget (Top 1% Volume): {top_1_percent_count} events")
    print(f"True Attacks Caught in Budget: {true_attacks_in_top}")
    print(f"False Positives in Budget: {false_positives_in_top}")
    print(f"\nPrecision (of alerts shown, how many are real): {precision:.2f}%")
    print(f"Recall (fraction of true attacks caught): {recall:.2f}%")
    print(f"False Positive Rate in Budget: {(false_positives_in_top / top_1_percent_count) * 100.0:.2f}%")

if __name__ == "__main__":
    evaluate_alert_budget()
