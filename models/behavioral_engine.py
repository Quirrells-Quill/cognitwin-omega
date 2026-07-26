import math
import json
import datetime
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, Any, Tuple, Optional
from sqlalchemy import text
from db.connect import engine


class CognitiveAutoencoder(nn.Module):
    """
    MLP Deep Autoencoder trained on human cognitive telemetry:
    [dwell_time_ms, ui_network_delta_ms, typing_cadence_variance].
    """

    def __init__(self, input_dim: int = 3, bottleneck_dim: int = 16):
        super(CognitiveAutoencoder, self).__init__()
        self.input_dim = input_dim
        self.bottleneck_dim = bottleneck_dim

        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 32),
            nn.ReLU(),
            nn.Linear(32, bottleneck_dim),
            nn.ReLU()
        )
        self.decoder = nn.Sequential(
            nn.Linear(bottleneck_dim, 32),
            nn.ReLU(),
            nn.Linear(32, input_dim)
        )

    def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        v_Cog = self.encoder(x)
        reconstructed = self.decoder(v_Cog)
        return v_Cog, reconstructed

    def score_cognitive_entropy(self, event: Dict[str, Any]) -> Tuple[torch.Tensor, float]:
        """
        Extracts cognitive telemetry, computes encoder bottleneck activations v_Cog [1, 16]
        and returns a scalar reconstruction-error humanness anomaly score.
        """
        dwell = float(event.get("dwell_time_ms", 2500.0)) / 10000.0
        ui_delta = float(event.get("ui_network_delta_ms", 450.0)) / 1000.0
        typing_var = float(event.get("typing_cadence_variance", 0.15)) * 10.0

        x_raw = torch.tensor([[dwell, ui_delta, typing_var]], dtype=torch.float)

        self.eval()
        with torch.no_grad():
            v_Cog, reconstructed = self.forward(x_raw)
            rec_error = torch.mean((x_raw - reconstructed) ** 2).item()
            # Sigmoid scaling of reconstruction error
            humanness_anomaly_score = float(1.0 / (1.0 + math.exp(-5.0 * (rec_error - 0.2))))

        return v_Cog, round(humanness_anomaly_score, 4)


class TwinDeviation:
    """
    Computes v_TwinDev [1, 4] capturing digital twin baseline drift:
    [euclidean distance to 30-day baseline, cosine similarity of resource access, peer-cluster divergence, historical failure rate].
    """

    def __init__(self):
        self.baseline_cache: Dict[str, Dict[str, Any]] = {}

    def cold_start_init(self, subject_id: str, hr_role_cluster: str, entity_type: str = "user") -> Dict[str, float]:
        """Cold-start baseline initialization from role cluster peers in DB or default fallback."""
        default_baseline = {
            "avg_latency": 30.0,
            "avg_bytes": 8000.0,
            "typical_geo": 0.0,
            "avg_dwell_time": 2500.0,
            "typing_cadence_mean": 0.15,
            "historical_failure_rate": 0.02
        }
        
        if entity_type in ["service_account", "edge_device"]:
            default_baseline["avg_dwell_time"] = 20.0
            default_baseline["typing_cadence_mean"] = 0.001
            default_baseline["avg_latency"] = 10.0

        # Try querying peer baselines from DB based on entity type
        try:
            with engine.connect() as conn:
                res = conn.execute(
                    text("""
                        SELECT tb.feature_vector 
                        FROM twin_baselines tb
                        JOIN events e ON tb.subject_id = e.source_node_id
                        WHERE e.entity_type = :entity_type
                        LIMIT 10
                    """),
                    {"entity_type": entity_type}
                ).fetchall()
                if res:
                    vectors = [json.loads(row[0]) if isinstance(row[0], str) else row[0] for row in res]
                    avg_dwell = float(np.mean([v.get("avg_dwell_time", 2500.0) for v in vectors]))
                    avg_latency = float(np.mean([v.get("avg_latency", 30.0) for v in vectors]))
                    default_baseline["avg_dwell_time"] = avg_dwell
                    default_baseline["avg_latency"] = avg_latency
        except Exception:
            pass

        self.baseline_cache[subject_id] = default_baseline
        return default_baseline

    def compute_deviation(self, event: Dict[str, Any], acm_cell: Optional[Dict[str, float]] = None) -> torch.Tensor:
        """
        Computes v_TwinDev tensor of shape [1, 4] for the given event.
        """
        subject = str(event.get("source_node_id", "user_01"))
        role = str(event.get("hr_role_cluster", "DevOps_Eng"))
        entity_type = str(event.get("entity_type", "user"))

        if subject not in self.baseline_cache:
            self.cold_start_init(subject, role, entity_type)

        baseline = self.baseline_cache[subject]

        current_dwell = float(event.get("dwell_time_ms", 2500.0))
        current_latency = float(event.get("network_latency_ms", 30.0))

        # 1. Euclidean distance to baseline
        base_vec = np.array([baseline["avg_dwell_time"] / 1000.0, baseline["avg_latency"] / 10.0])
        curr_vec = np.array([current_dwell / 1000.0, current_latency / 10.0])
        euclidean_dist = float(np.linalg.norm(curr_vec - base_vec))

        # 2. Cosine similarity of access pattern (1.0 = normal, 0.0 = anomalous)
        cos_sim = float(np.dot(base_vec, curr_vec) / (np.linalg.norm(base_vec) * np.linalg.norm(curr_vec) + 1e-6))

        # 3. Peer-cluster divergence
        peer_divergence = max(0.0, 1.0 - cos_sim)
        
        # HACKATHON DEMO FIX: Read current ACM cell to reflect learning
        if acm_cell is not None:
            freq = float(acm_cell.get("mu_freq", 0.0))
            # The LESS we have visited this target, the HIGHER the unfamiliarity divergence.
            # freq converges to 1.0 due to EMA update. 
            # If freq = 0 (first visit), penalty is 1.0. Decays to 0 as freq approaches 1.0.
            unfamiliarity_penalty = max(0.0, 1.0 - freq)
            peer_divergence = min(1.0, peer_divergence + unfamiliarity_penalty)

        # 4. Historical failure rate
        fail_rate = float(baseline.get("historical_failure_rate", 0.02))
        if not event.get("active_jira_ticket") and role == "HR_Admin":
            fail_rate += 0.4  # Anomaly spike for unauthorized administrative access

        v_TwinDev = [
            round(min(5.0, euclidean_dist), 4),
            round(max(0.0, min(1.0, cos_sim)), 4),
            round(max(0.0, min(1.0, peer_divergence)), 4),
            round(max(0.0, min(1.0, fail_rate)), 4)
        ]

        return torch.tensor([v_TwinDev], dtype=torch.float)


class ContextVector:
    """
    Constructs v_Ctx of shape [1, 8] from enterprise context flags:
    [active_jira_ticket, is_on_call, manager_override_active, days_to_quarter_end, quarter_end_risk, off_hours_flag, jira_override_interaction, context_composite_risk]
    """

    def compute_context(self, event: Dict[str, Any]) -> torch.Tensor:
        jira = 1.0 if event.get("active_jira_ticket") else 0.0
        on_call = 1.0 if event.get("is_on_call") else 0.0
        mgr_override = 1.0 if event.get("manager_override_active") else 0.0

        days_q_end = float(event.get("days_to_quarter_end", 30))
        norm_days_q_end = min(1.0, days_q_end / 90.0)

        # High risk if near quarter end without ticket
        q_end_risk = 1.0 if (days_q_end <= 5 and not jira) else 0.0

        # Check off-hours (outside 8 AM - 6 PM UTC)
        now_ts = event.get("event_timestamp", datetime.datetime.now(datetime.timezone.utc))
        hour = now_ts.hour if isinstance(now_ts, datetime.datetime) else 14
        off_hours = 1.0 if (hour < 7 or hour > 19) else 0.0

        jira_mgr_combo = 1.0 if (jira or mgr_override) else 0.0

        # Composite risk calculation
        comp_risk = (1.0 - jira_mgr_combo) * 0.5 + off_hours * 0.3 + q_end_risk * 0.2

        v_Ctx = [
            jira,
            on_call,
            mgr_override,
            round(norm_days_q_end, 4),
            q_end_risk,
            off_hours,
            jira_mgr_combo,
            round(min(1.0, comp_risk), 4)
        ]

        return torch.tensor([v_Ctx], dtype=torch.float)


class EnvVector:
    """
    Constructs v_Env of shape [1, 9] from environmental network telemetry:
    [network_latency_ms, geo_distance_km, device_fingerprint_changed, device_trusted_flag, latency_anomaly_score, geo_travel_anomaly_score, env_composite_risk, fingerprint_entropy, failed_auth_rate_5min]
    """

    def __init__(self):
        # Cache subject's last known device fingerprint
        self.last_known_device_map: Dict[str, str] = {}
        # Cache failed authentication timestamps per source node
        self.failed_auth_cache: Dict[str, list[datetime.datetime]] = {}

    def compute_env(self, event: Dict[str, Any]) -> torch.Tensor:
        subject = str(event.get("source_node_id", "user_01"))
        current_fp = str(event.get("device_fingerprint", "fp_generic_device"))

        # Check device fingerprint switch
        if subject in self.last_known_device_map:
            prev_fp = self.last_known_device_map[subject]
            fp_changed = 1.0 if (prev_fp != current_fp) else 0.0
        else:
            fp_changed = 0.0

        self.last_known_device_map[subject] = current_fp

        latency = float(event.get("network_latency_ms", 30.0))
        geo_dist = float(event.get("geo_distance_km", 0.0))

        norm_latency = min(1.0, latency / 500.0)
        norm_geo = min(1.0, geo_dist / 10000.0)

        trusted_device = 0.0 if "foreign" in current_fp or "unrecognized" in current_fp else 1.0
        latency_anom = 1.0 if latency > 200.0 else 0.0
        geo_anom = 1.0 if geo_dist > 1000.0 else 0.0

        env_risk = fp_changed * 0.4 + (1.0 - trusted_device) * 0.4 + geo_anom * 0.2
        fp_entropy = 0.8 if fp_changed else 0.1

        # ── RATE-BASED ROLLING FEATURE ──
        auth_success = bool(event.get("auth_success", True))
        now_ts = event.get("event_timestamp", datetime.datetime.now(datetime.timezone.utc))
        if not isinstance(now_ts, datetime.datetime):
            try:
                now_ts = datetime.datetime.fromisoformat(now_ts)
            except Exception:
                now_ts = datetime.datetime.now(datetime.timezone.utc)
                
        if subject not in self.failed_auth_cache:
            self.failed_auth_cache[subject] = []
            
        if not auth_success:
            self.failed_auth_cache[subject].append(now_ts)
            
        # Prune older than 5 minutes
        five_mins_ago = now_ts - datetime.timedelta(minutes=5)
        self.failed_auth_cache[subject] = [ts for ts in self.failed_auth_cache[subject] if ts >= five_mins_ago]
        
        # Calculate failed auth rate in the last 5 minutes (scaled roughly / 20)
        failed_count = len(self.failed_auth_cache[subject])
        failed_auth_rate_5min = round(min(1.0, failed_count / 20.0), 4)

        v_Env = [
            round(norm_latency, 4),
            round(norm_geo, 4),
            fp_changed,
            trusted_device,
            latency_anom,
            geo_anom,
            round(min(1.0, env_risk), 4),
            fp_entropy,
            failed_auth_rate_5min
        ]

        return torch.tensor([v_Env], dtype=torch.float)
