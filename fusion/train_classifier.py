"""
Attack-Type Classifier with SMOTE oversampling.
Trains ONLY on the labeled 0.2% anomalous events. SMOTE is applied HERE only —
never in the main scoring pipeline.
"""

import numpy as np
import torch
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import pickle

from data_gen.generator import (
    generate_normal_event,
    inject_credential_misuse,
    inject_impossible_travel,
    inject_machine_speed_movement,
    inject_privilege_escalation,
    inject_brute_force,
    inject_credential_stuffing,
    inject_device_spoofing
)

try:
    from imblearn.over_sampling import SMOTE
    HAS_SMOTE = True
except ImportError:
    HAS_SMOTE = False
    print("[WARNING] imbalanced-learn not installed. Running without SMOTE.")


ATTACK_CLASSES = {
    "NORMAL": 0,
    "INSIDER_DRIFT": 0,
    "CREDENTIAL_MISUSE": 1,
    "IMPOSSIBLE_TRAVEL": 2,
    "MACHINE_SPEED_LATERAL_MOVEMENT": 3,
    "PRIVILEGE_ESCALATION": 4,
    "BRUTE_FORCE": 5,
    "CREDENTIAL_STUFFING": 6,
    "DEVICE_SPOOFING": 7
}


def event_to_feature_row(event: dict) -> list:
    """Converts a raw event dict to a flat numeric feature vector for the classifier."""
    return [
        float(event.get("network_latency_ms", 30.0)),
        float(event.get("geo_distance_km", 0.0)),
        float(event.get("bytes_transferred", 8000)),
        float(event.get("dwell_time_ms", 2500.0)),
        float(event.get("ui_network_delta_ms", 450.0)),
        float(event.get("typing_cadence_variance", 0.15)),
        1.0 if event.get("active_jira_ticket") else 0.0,
        float(event.get("days_to_quarter_end", 30)),
        1.0 if event.get("is_on_call") else 0.0,
        1.0 if event.get("manager_override_active") else 0.0,
        1.0 if event.get("auth_success", True) else 0.0,
        1.0 if "fp_novel_hash" in str(event.get("device_fingerprint", "")) else 0.0,
    ]


def build_training_dataset(n_normal: int = 5000, n_attack_each: int = 5):
    """
    Builds a naturally imbalanced training dataset:
    ~5000 normal events + ~20 attack events total (0.4% attack ratio).
    SMOTE will be applied after this step to raise attack representation to 15%.
    """
    X, y = [], []

    # Normal events
    for _ in range(n_normal):
        ev = generate_normal_event()
        X.append(event_to_feature_row(ev))
        y.append(ATTACK_CLASSES["NORMAL"])

    # Attack events
    for inj_fn, label in [
        (inject_credential_misuse, "CREDENTIAL_MISUSE"),
        (inject_impossible_travel, "IMPOSSIBLE_TRAVEL"),
        (inject_machine_speed_movement, "MACHINE_SPEED_LATERAL_MOVEMENT"),
        (inject_privilege_escalation, "PRIVILEGE_ESCALATION"),
        (inject_brute_force, "BRUTE_FORCE"),
        (inject_credential_stuffing, "CREDENTIAL_STUFFING"),
        (inject_device_spoofing, "DEVICE_SPOOFING"),
    ]:
        for _ in range(n_attack_each):
            ev = inj_fn()
            X.append(event_to_feature_row(ev))
            y.append(ATTACK_CLASSES[label])

    return np.array(X, dtype=np.float32), np.array(y, dtype=int)


def train_attack_classifier():
    from sklearn.model_selection import StratifiedKFold
    from sklearn.metrics import precision_recall_fscore_support
    import collections

    print("=== Training CogniTwin-Omega Attack-Type Classifier (RF + SMOTE + CV) ===")

    # 1. Raise attack injection for training corpus (50 raw samples per class)
    X, y = build_training_dataset(n_normal=5000, n_attack_each=50)
    unique, counts = np.unique(y, return_counts=True)
    print(f"[CLASSIFIER] Raw class distribution: {dict(zip(unique, counts))}")

    # 2. Stratified 5-Fold Cross Validation
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    
    label_names = ["NORMAL", "CREDENTIAL_MISUSE", "IMPOSSIBLE_TRAVEL",
                   "MACHINE_SPEED_LATERAL_MOVEMENT", "PRIVILEGE_ESCALATION",
                   "BRUTE_FORCE", "CREDENTIAL_STUFFING", "DEVICE_SPOOFING"]
                   
    fold_metrics = collections.defaultdict(lambda: {"p": [], "r": [], "f1": []})

    for fold, (train_idx, test_idx) in enumerate(skf.split(X, y)):
        X_train, X_test = X[train_idx], X[test_idx]
        y_train, y_test = y[train_idx], y[test_idx]

        if HAS_SMOTE:
            unique_train, counts_train = np.unique(y_train, return_counts=True)
            count_dict = dict(zip(unique_train, counts_train))
            target_ratio = {}
            n_total = len(y_train)
            target_minority = int(n_total * 0.15 / 7)
            for cls in [1, 2, 3, 4, 5, 6, 7]:
                target_ratio[cls] = max(count_dict.get(cls, 1), target_minority)

            smote = SMOTE(sampling_strategy=target_ratio, random_state=42, k_neighbors=3)
            X_train, y_train = smote.fit_resample(X_train, y_train)

        clf = RandomForestClassifier(n_estimators=100, max_depth=8, class_weight="balanced", random_state=42, n_jobs=-1)
        clf.fit(X_train, y_train)
        y_pred = clf.predict(X_test)
        
        p, r, f1, _ = precision_recall_fscore_support(y_test, y_pred, labels=[0, 1, 2, 3, 4, 5, 6, 7], zero_division=0)
        for i, name in enumerate(label_names):
            fold_metrics[name]["p"].append(p[i])
            fold_metrics[name]["r"].append(r[i])
            fold_metrics[name]["f1"].append(f1[i])

    print("\n[CLASSIFIER] 5-Fold Cross-Validation Report (Mean ± Std):")
    print(f"{'Class':<35} | {'Precision':<15} | {'Recall':<15} | {'F1-Score':<15}")
    print("-" * 88)
    for name in label_names:
        p_mean, p_std = np.mean(fold_metrics[name]["p"]), np.std(fold_metrics[name]["p"])
        r_mean, r_std = np.mean(fold_metrics[name]["r"]), np.std(fold_metrics[name]["r"])
        f_mean, f_std = np.mean(fold_metrics[name]["f1"]), np.std(fold_metrics[name]["f1"])
        print(f"{name:<35} | {p_mean:.2f} ± {p_std:.2f} | {r_mean:.2f} ± {r_std:.2f} | {f_mean:.2f} ± {f_std:.2f}")

    # 3. Retrain on full dataset for final model
    print("\n[CLASSIFIER] Retraining final model on full dataset with SMOTE...")
    if HAS_SMOTE:
        unique_full, counts_full = np.unique(y, return_counts=True)
        count_dict = dict(zip(unique_full, counts_full))
        target_ratio = {}
        n_total = len(y)
        target_minority = int(n_total * 0.15 / 7)
        for cls in [1, 2, 3, 4, 5, 6, 7]:
            target_ratio[cls] = max(count_dict.get(cls, 1), target_minority)
        smote = SMOTE(sampling_strategy=target_ratio, random_state=42, k_neighbors=3)
        X_final, y_final = smote.fit_resample(X, y)
    else:
        X_final, y_final = X, y

    final_clf = RandomForestClassifier(n_estimators=100, max_depth=8, class_weight="balanced", random_state=42, n_jobs=-1)
    final_clf.fit(X_final, y_final)

    with open("models/attack_classifier.pkl", "wb") as f:
        pickle.dump(final_clf, f)
    print("[CLASSIFIER] Saved attack classifier to 'models/attack_classifier.pkl'")
    return final_clf


if __name__ == "__main__":
    train_attack_classifier()
