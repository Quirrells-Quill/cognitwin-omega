import os
import sys
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import pickle
import datetime
from collections import defaultdict
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import precision_recall_fscore_support
from imblearn.over_sampling import SMOTE

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.connect import SessionLocal
from db.schema import EventRecord
from models.graph_engine import build_snapshot, GraphSAGEEncoder, TemporalGNN, COIClusterer
from models.behavioral_engine import CognitiveAutoencoder
from models.acm import AdaptiveContextMechanism
from fusion.train_classifier import ATTACK_CLASSES

def retrain_all_models():
    print("=== CogniTwin-Omega Retraining Pipeline ===")
    
    db = SessionLocal()
    print("Loading events from database...")
    db_events = db.query(EventRecord).order_by(EventRecord.event_timestamp).all()
    
    events = []
    for ev in db_events:
        events.append({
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
        })
    print(f"Loaded {len(events)} events.")
    
    # --- 1. Graph Engine Training ---
    print("\n[1/3] Training Graph Engine (GraphSAGE + Temporal LSTM)...")
    # Group events into 5-minute snapshots
    snapshots = []
    current_window = []
    window_start = events[0]["event_timestamp"]
    for ev in events:
        if (ev["event_timestamp"] - window_start).total_seconds() >= 300:
            snapshots.append(current_window)
            current_window = []
            window_start = ev["event_timestamp"]
        current_window.append(ev)
    if current_window:
        snapshots.append(current_window)
    
    # Randomly sample snapshots to keep training tractable
    import random
    if len(snapshots) > 50:
        snapshots_subset = random.sample(snapshots, 50)
    else:
        snapshots_subset = snapshots
        
    acm_model = AdaptiveContextMechanism()
    sage_encoder = GraphSAGEEncoder(in_channels=36, hidden_channels=64, out_channels=64)
    temporal_gnn = TemporalGNN(embedding_dim=64, hidden_size=128, window_size=12)
    edge_predictor = nn.Sequential(nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 1), nn.Sigmoid())
    
    optimizer = optim.Adam(list(sage_encoder.parameters()) + list(temporal_gnn.parameters()) + list(edge_predictor.parameters()), lr=0.005)
    criterion = nn.MSELoss()
    
    sage_encoder.train()
    temporal_gnn.train()
    epochs = 3
    for epoch in range(1, epochs + 1):
        total_loss = 0.0
        steps = 0
        for snapshot in snapshots_subset:
            optimizer.zero_grad()
            data, node_list = build_snapshot(snapshot, acm_model=acm_model)
            if data.x.size(0) == 0 or data.edge_index.size(1) == 0:
                continue
                
            spatial_emb = sage_encoder(data.x, data.edge_index)
            temporal_gnn.update_buffers(node_list, spatial_emb)
            
            num_edges = data.edge_index.size(1)
            if num_edges > 0 and len(node_list) > 1:
                sample_count = min(num_edges, 10)
                loss_w = torch.tensor(0.0, requires_grad=True)
                for e_idx in range(sample_count):
                    src_node = node_list[int(data.edge_index[0, e_idx])]
                    tgt_node = node_list[int(data.edge_index[1, e_idx])]
                    v_GNN = temporal_gnn.forward_edge(src_node, tgt_node)
                    loss_w = loss_w + criterion(edge_predictor(v_GNN), torch.tensor([[1.0]]))
                    
                    # Negative sample
                    ns_idx = random.randint(0, len(node_list)-1)
                    nt_idx = random.randint(0, len(node_list)-1)
                    if ns_idx != nt_idx:
                        v_GNN_neg = temporal_gnn.forward_edge(node_list[ns_idx], node_list[nt_idx])
                        loss_w = loss_w + criterion(edge_predictor(v_GNN_neg), torch.tensor([[0.0]]))
                
                loss_w = loss_w / (sample_count * 2)
                loss_w.backward()
                optimizer.step()
                total_loss += loss_w.item()
                steps += 1
        print(f"  Graph Engine Epoch {epoch}/{epochs} Loss: {total_loss/max(1, steps):.6f}")

    torch.save({
        "sage_encoder": sage_encoder.state_dict(),
        "temporal_gnn": temporal_gnn.state_dict()
    }, "models/trained_graph_engine.pt")
    
    
    # --- 2. Behavioral Engine Training ---
    print("\n[2/3] Training Behavioral Engine (Cognitive Autoencoder)...")
    normal_events = [e for e in events if e.get("attack_type", "NORMAL") == "NORMAL"]
    
    def _extract(e):
        return [
            float(np.log1p(e["dwell_time_ms"])),
            float(np.log1p(e["ui_network_delta_ms"])),
            float(e["typing_cadence_variance"]) * 10.0
        ]
    
    X_behavior = torch.tensor([_extract(e) for e in normal_events], dtype=torch.float)
    if len(X_behavior) > 5000:
        indices = torch.randperm(len(X_behavior))[:5000]
        X_behavior = X_behavior[indices]
        
    cog_autoencoder = CognitiveAutoencoder(input_dim=3, bottleneck_dim=16)
    opt_cog = optim.Adam(cog_autoencoder.parameters(), lr=0.01)
    crit_cog = nn.MSELoss()
    
    cog_autoencoder.train()
    for ep in range(1, 11):
        opt_cog.zero_grad()
        recon = cog_autoencoder(X_behavior)
        # Using [1] because forward returns (v_Cog, reconstructed)
        loss = crit_cog(recon[1], X_behavior)
        loss.backward()
        opt_cog.step()
        if ep % 5 == 0:
            print(f"  Autoencoder Epoch {ep}/10 MSE Loss: {loss.item():.4f}")
            
    torch.save(cog_autoencoder.state_dict(), "models/trained_autoencoder.pt")
    
    
    # --- 3. Attack Classifier Training (5-Fold CV + SMOTE) ---
    print("\n[3/3] Training Attack Classifier (Random Forest)...")
    
    # Instantiate a fresh pipeline which will load the newly trained weights above!
    from fusion.pipeline import CognitiveTwinPipeline
    pipeline = CognitiveTwinPipeline(classifier_path="invalid_path.pkl") # Don't load old classifier
    
    X_clf = []
    y_clf = []
    
    print("  Processing all events chronologically to extract final feature vectors...")
    events_window = []
    window_start = events[0]["event_timestamp"]
    for i, ev in enumerate(events):
        events_window.append(ev)
        
        # We need skip_shap=True because we just want the classifier_features
        res = pipeline.score_event(ev, skip_shap=True)
        
        # classifier_features contains [10 raw + 172 derived]
        feat = res["classifier_features"]
        X_clf.append(feat)
        aty = ev.get("attack_type", "NORMAL")
        y_clf.append(ATTACK_CLASSES.get(aty, 0))
        
        if (ev["event_timestamp"] - window_start).total_seconds() >= 300:
            pipeline.update_graph_snapshot(events_window)
            events_window = []
            window_start = ev["event_timestamp"]
            
        if i % 10000 == 0 and i > 0:
            print(f"    Extracted features for {i} / {len(events)} events...")
            
    X_clf = np.array(X_clf)
    y_clf = np.array(y_clf)
    
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    f1_scores = defaultdict(list)
    
    for fold, (train_idx, test_idx) in enumerate(skf.split(X_clf, y_clf)):
        X_train, y_train = X_clf[train_idx], y_clf[train_idx]
        X_test, y_test = X_clf[test_idx], y_clf[test_idx]
        
        # Check if we have minority classes in this fold's train set before SMOTE
        unique_train, counts_train = np.unique(y_train, return_counts=True)
        count_dict = dict(zip(unique_train, counts_train))
        target_ratio = {}
        n_total = len(y_train)
        target_minority = int(n_total * 0.15 / 4)
        for cls in [1, 2, 3, 4]:
            target_ratio[cls] = max(count_dict.get(cls, 1), target_minority)
            
        try:
            smote = SMOTE(sampling_strategy=target_ratio, random_state=42, k_neighbors=3)
            X_train_res, y_train_res = smote.fit_resample(X_train, y_train)
        except Exception as e:
            # Fallback if too few samples for SMOTE neighbors
            X_train_res, y_train_res = X_train, y_train
            
        clf = RandomForestClassifier(n_estimators=50, max_depth=10, class_weight="balanced", random_state=42)
        clf.fit(X_train_res, y_train_res)
        
        y_pred = clf.predict(X_test)
        
        prec, rec, f1, _ = precision_recall_fscore_support(y_test, y_pred, average=None, labels=[0,1,2,3,4], zero_division=0)
        
        for k, v in ATTACK_CLASSES.items():
            f1_scores[k].append(f1[v])
            
    print("\n  === 5-Fold Stratified CV Results (F1-Score) ===")
    for k in ATTACK_CLASSES.keys():
        scores = f1_scores[k]
        print(f"  {k:35s} : {np.mean(scores):.4f} ± {np.std(scores):.4f}")
        
    print("\n  Retraining production model on full dataset with SMOTE...")
    unique_full, counts_full = np.unique(y_clf, return_counts=True)
    count_dict = dict(zip(unique_full, counts_full))
    target_ratio = {}
    n_total = len(y_clf)
    target_minority = int(n_total * 0.15 / 4)
    for cls in [1, 2, 3, 4]:
        target_ratio[cls] = max(count_dict.get(cls, 1), target_minority)
    
    try:
        smote = SMOTE(sampling_strategy=target_ratio, random_state=42, k_neighbors=3)
        X_full, y_full = smote.fit_resample(X_clf, y_clf)
    except:
        X_full, y_full = X_clf, y_clf
        
    final_clf = RandomForestClassifier(n_estimators=100, max_depth=15, class_weight="balanced", random_state=42)
    final_clf.fit(X_full, y_full)
    
    with open("models/attack_classifier.pkl", "wb") as f:
        pickle.dump(final_clf, f)
        
    print("\n=== Retraining Pipeline Complete! ===")

if __name__ == "__main__":
    retrain_all_models()
