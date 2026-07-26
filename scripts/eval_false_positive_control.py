import os
import sys

# Ensure the root directory is in sys.path so we can import from project modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from data_gen.generator import inject_insider_drift
from fusion.pipeline import get_pipeline

def evaluate_false_positive_control(n_sessions=100):
    print(f"=== Evaluating False Positive Control on {n_sessions} Insider Drift Sessions ===")
    
    pipeline = get_pipeline()
    
    correct_allow = 0
    incorrect_flag = 0
    
    # We will simulate `n_sessions` full sequences
    for i in range(n_sessions):
        # Generate the sequence of drift events
        drift_events = inject_insider_drift(f"user_eval_{i}")
        
        session_flagged = False
        
        for event in drift_events:
            # Process through the scoring pipeline (but do NOT persist to DB)
            result = pipeline.score_event(event, skip_shap=True)
            
            gate_decision = result["gate_decision"]
            if gate_decision != "ALLOW":
                session_flagged = True
                break
                
        if session_flagged:
            incorrect_flag += 1
        else:
            correct_allow += 1
            
    tn_rate = (correct_allow / n_sessions) * 100.0
    
    print("\n--- Evaluation Results ---")
    print(f"Total Insider Drift Sessions Evaluated: {n_sessions}")
    print(f"Correctly ALLOWED (True Negative): {correct_allow}")
    print(f"Incorrectly FLAGGED (False Positive): {incorrect_flag}")
    print(f"\nFinal Metric: False Positive Rate on ambiguous legitimate drift: {100.0 - tn_rate:.2f}%")
    print(f"True Negative Rate (Correctly Handled): {tn_rate:.2f}%")
    
if __name__ == "__main__":
    evaluate_false_positive_control(100)
