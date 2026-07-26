import numpy as np
from datetime import datetime, timedelta
from collections import Counter

from db.connect import SessionLocal
from db.schema import EventRecord, AlertRecord

class PathPredictor:
    def __init__(self, acm_engine):
        """Initialize with the ACM engine to access learned distributions."""
        self.acm = acm_engine
    
    def predict_next_targets(self, subject_id, k=3, n_samples=100):
        """
        Predict the k most likely next targets for a subject based on their 
        ACM cell distribution.
        """
        cells = self.acm.get_subject_cells(subject_id)
        
        if not cells or len(cells) == 0:
            return []
        
        # Monte Carlo sampling
        sampled_targets = []
        
        # Handle zero-sum case safely
        weights = [cell['mu_freq'] for cell in cells]
        weight_sum = sum(weights)
        if weight_sum == 0:
            weights = [1.0 / len(weights) for _ in weights]
        else:
            weights = [w / weight_sum for w in weights]
            
        target_ids = [cell['target_id'] for cell in cells]
        
        for _ in range(n_samples):
            sampled_target = np.random.choice(target_ids, p=weights)
            sampled_targets.append(sampled_target)
        
        target_counts = Counter(sampled_targets)
        top_k = target_counts.most_common(k)
        
        results = []
        for target_id, count in top_k:
            prob = count / n_samples
            cell = next((c for c in cells if c['target_id'] == target_id), None)
            if cell:
                reason = f"{prob*100:.0f}% of historical access, freq={cell['mu_freq']:.2f}"
            else:
                reason = f"{prob*100:.0f}% predicted"
            results.append((target_id, prob, reason))
        
        return results
    
    def get_session_actual_targets(self, subject_id, session_id):
        """
        Get the actual targets this subject accessed in this session.
        Uses a 30-minute lookback window from AlertRecord joined with EventRecord.
        """
        db = SessionLocal()
        try:
            # We fetch recent alerts and filter by subject_id in memory 
            # to avoid complex JSON querying if we don't need to join.
            # But the most robust way is to join on event_id.
            alerts = db.query(AlertRecord, EventRecord)\
                .join(EventRecord, AlertRecord.event_id == EventRecord.event_id)\
                .filter(EventRecord.source_node_id == subject_id)\
                .filter(AlertRecord.timestamp > datetime.utcnow() - timedelta(minutes=30))\
                .order_by(AlertRecord.timestamp).all()
            
            return [(event.target_node_id, alert.timestamp, alert.gate_decision) for alert, event in alerts]
        finally:
            db.close()
