import argparse
import asyncio
import datetime
import math
import random
import sys
import time
import numpy as np
from typing import Dict, Any, List, Optional
from db.connect import SessionLocal, engine
from db.schema import Base, TelemetryEvent

# Global in-process asyncio event queue (Kafka stand-in for hackathon demo)
event_queue: asyncio.Queue = asyncio.Queue()

# Node Definitions
ROLE_GROUPS = ["DevOps_Eng", "Finance_Exec", "Sales_Rep", "SecOps_Analyst", "HR_Admin"]
USERS = [f"user_{i:02d}" for i in range(1, 27)]
SERVICE_ACCOUNTS = ["svc_backup_01", "svc_etl_01", "svc_monitoring_01"]
EDGE_DEVICES = ["edge_sensor_01", "edge_sensor_02", "edge_scanner_01"]
DEVICES = [f"device_{i:02d}" for i in range(1, 16)]
SERVERS = [f"server_prod_{i:02d}" for i in range(1, 6)] + [f"server_db_{i:02d}" for i in range(1, 4)]
REPOS = [f"repo_core_{i:02d}" for i in range(1, 3)]

ALL_NODES = USERS + SERVICE_ACCOUNTS + EDGE_DEVICES + SERVERS + REPOS

USER_ROLE_MAP = {user: ROLE_GROUPS[i % len(ROLE_GROUPS)] for i, user in enumerate(USERS)}
USER_DEVICE_MAP = {user: f"fp_{user}_trusted_{i%2}" for i, user in enumerate(USERS)}
USER_ON_CALL_MAP = {user: (i % 3 == 0) for i, user in enumerate(USERS)}


def generate_normal_event(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Generates a normal enterprise network telemetry event (99.8% baseline)."""
    # 90% user, 6% service account, 4% edge device
    src = user_id if user_id else random.choices(
        [random.choice(USERS), random.choice(SERVICE_ACCOUNTS), random.choice(EDGE_DEVICES)],
        weights=[90, 6, 4]
    )[0]
    
    entity_type = "user"
    if src in SERVICE_ACCOUNTS:
        entity_type = "service_account"
    elif src in EDGE_DEVICES:
        entity_type = "edge_device"

    target = random.choice(SERVERS + REPOS)
    role = USER_ROLE_MAP.get(src, "DevOps_Eng")
    if entity_type == "service_account":
        role = "Service_Account"
    elif entity_type == "edge_device":
        role = "Edge_Device"

    device_fp = USER_DEVICE_MAP.get(src, "fp_generic_device")
    is_on_call = USER_ON_CALL_MAP.get(src, False)
    mgr_override = random.random() < 0.05 if entity_type == "user" else False  # No overrides for machines

    # Baseline for Humans
    latency = max(5.0, float(np.random.normal(loc=30.0, scale=10.0)))
    geo_dist = float(np.random.exponential(scale=0.5))  # Near 0 km baseline
    bytes_tx = int(np.random.lognormal(mean=9.0, sigma=1.2))  # ~8KB baseline
    dwell = max(100.0, float(np.random.normal(loc=2500.0, scale=800.0)))
    ui_net_delta = max(50.0, float(np.random.normal(loc=450.0, scale=120.0)))
    typing_cadence = max(0.01, float(np.random.normal(loc=0.15, scale=0.04)))
    jira_active = random.random() < 0.75  # 75% normal ops have tickets
    days_q_end = random.randint(1, 90)

    # Behavior tweaks for Non-Humans
    if entity_type == "service_account":
        target = "server_db_01" if "etl" in src else "server_prod_01"  # Very narrow target
        ui_net_delta = max(1.0, float(np.random.normal(loc=15.0, scale=2.0)))  # Near zero UI latency
        typing_cadence = 0.01  # Zero variance
        jira_active = False
    elif entity_type == "edge_device":
        target = "server_prod_05"  # Edge devices only hit specific ingestion servers
        latency = max(1.0, float(np.random.normal(loc=120.0, scale=5.0))) # Remote, stable latency
        dwell = max(10.0, float(np.random.normal(loc=50.0, scale=2.0))) # Tiny dwell
        ui_net_delta = 0.0 # No UI
        typing_cadence = 0.0 # Automated
        jira_active = False

    # Baseline: Majority from India
    location = random.choices(["Mumbai, India", "Bengaluru, India", "Delhi, India", "San Francisco, USA"], weights=[40, 40, 10, 10])[0]

    return {
        "event_timestamp": datetime.datetime.now(datetime.timezone.utc),
        "source_node_id": src,
        "target_node_id": target,
        "hr_role_cluster": role,
        "device_fingerprint": device_fp,
        "network_latency_ms": round(latency, 2),
        "geo_distance_km": round(geo_dist, 2),
        "bytes_transferred": bytes_tx,
        "dwell_time_ms": round(dwell, 2),
        "ui_network_delta_ms": round(ui_net_delta, 2),
        "typing_cadence_variance": round(typing_cadence, 4),
        "active_jira_ticket": jira_active,
        "is_on_call": is_on_call,
        "manager_override": mgr_override,
        "location": location,
        "days_to_quarter_end": days_q_end,
        "attack_type": "NORMAL",
        "auth_method": "certificate" if entity_type != "user" else random.choice(["password", "token", "biometric", "password", "password"]),
        "auth_success": True if entity_type != "user" else random.random() > 0.05,
        "entity_type": entity_type
    }


def inject_credential_misuse(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Attack Vector 1: Credential Misuse / Foreign Device Access."""
    event = generate_normal_event(user_id)
    event["device_fingerprint"] = f"unrecognized_foreign_fp_{random.randint(1000, 9999)}"
    event["active_jira_ticket"] = False
    event["manager_override_active"] = False
    event["dwell_time_ms"] = round(float(np.random.normal(loc=150.0, scale=30.0)), 2)
    locations = ["Shenzhen, CN (Unknown Device)", "Lagos, NG (Unrecognized OS)", "Bucharest, RO (Proxy)"]
    event["location_name"] = random.choice(locations)
    event["attack_type"] = "CREDENTIAL_MISUSE"
    return event


def inject_impossible_travel(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Attack Vector 2: Impossible Travel (e.g. 8500 km jump within seconds)."""
    event = generate_normal_event(user_id)
    event["geo_distance_km"] = round(float(np.random.uniform(7500.0, 12000.0)), 2)
    event["ui_network_delta_ms"] = round(float(np.random.uniform(10.0, 50.0)), 2)
    event["network_latency_ms"] = round(float(np.random.uniform(250.0, 600.0)), 2)
    locations = ["London, UK (VPN)", "Moscow, RU (Tor)", "Beijing, CN (Proxy)", "Pyongyang, KP (VPN)", "Tehran, IR", "Hanoi, VN (Proxy)", "Saint Petersburg, RU"]
    event["location_name"] = random.choice(locations)
    event["attack_type"] = "IMPOSSIBLE_TRAVEL"
    return event


def inject_machine_speed_movement(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Attack Vector 3: Machine-Speed Automated Script Lateral Movement."""
    event = generate_normal_event(user_id)
    event["ui_network_delta_ms"] = round(float(np.random.uniform(0.1, 4.0)), 2)  # < 5ms bot speed
    event["typing_cadence_variance"] = 0.0001  # Robotic lack of human variance
    event["dwell_time_ms"] = round(float(np.random.uniform(10.0, 40.0)), 2)
    event["bytes_transferred"] = int(np.random.uniform(500000, 5000000))
    event["attack_type"] = "MACHINE_SPEED_LATERAL_MOVEMENT"
    return event


def inject_privilege_escalation(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Attack Vector 4: Privilege Escalation & Sensitive Target Probing."""
    event = generate_normal_event(user_id)
    event["hr_role_cluster"] = "HR_Admin"  # Non-tech role accessing core prod DB
    event["target_node_id"] = "server_db_01_root"
    event["active_jira_ticket"] = False
    event["manager_override_active"] = False
    event["days_to_quarter_end"] = 1  # Escalation spike at quarter-end threshold
    event["bytes_transferred"] = int(np.random.uniform(10000000, 50000000))
    event["attack_type"] = "PRIVILEGE_ESCALATION"
    return event


def inject_brute_force(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Attack Vector 5: Brute Force Authentication (many failures from one source)."""
    event = generate_normal_event(user_id)
    event["auth_method"] = "password"
    event["auth_success"] = False
    event["ui_network_delta_ms"] = round(float(np.random.uniform(1.0, 5.0)), 2) # Bot speed
    event["typing_cadence_variance"] = 0.0001
    event["attack_type"] = "BRUTE_FORCE"
    return event

def inject_credential_stuffing(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Attack Vector 6: Credential Stuffing (failures across many subjects from one source)."""
    event = generate_normal_event(user_id)
    event["auth_method"] = "password"
    event["auth_success"] = False
    event["geo_distance_km"] = round(float(np.random.uniform(3000.0, 8000.0)), 2) # Botnet distance
    event["ui_network_delta_ms"] = round(float(np.random.uniform(1.0, 5.0)), 2)
    # To simulate stuffing, we should randomize the subject_id
    event["source_node_id"] = f"user_stuffed_{random.randint(100, 999)}"
    event["attack_type"] = "CREDENTIAL_STUFFING"
    return event

def inject_device_spoofing(user_id: Optional[str] = None) -> Dict[str, Any]:
    """Attack Vector 7: Device Spoofing (novel fingerprint, otherwise normal)."""
    event = generate_normal_event(user_id)
    event["device_fingerprint"] = f"fp_novel_hash_{random.randint(10000, 99999)}"
    locations = ["Shenzhen, CN (Unknown Device)", "Lagos, NG (Unrecognized OS)", "Bucharest, RO (Proxy)", "Kuala Lumpur, MY (Spoofed)"]
    event["location_name"] = random.choice(locations)
    event["attack_type"] = "DEVICE_SPOOFING"
    return event

def inject_insider_drift(user_id: Optional[str] = None) -> list[Dict[str, Any]]:
    """False-Positive Control: Insider Drift (Legitimate footprint expansion over time)."""
    uid = user_id if user_id else "user_02"
    base_time = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=2)
    events = []
    
    # Start with 5 events to normal database
    for i in range(5):
        ev = generate_normal_event(uid)
        ev["event_timestamp"] = base_time + datetime.timedelta(hours=i*2)
        ev["target_node_id"] = "server_db_01"
        ev["attack_type"] = "INSIDER_DRIFT"
        events.append(ev)
        
    # Drift 1: Adjacent database over the next day
    for i in range(5, 12):
        ev = generate_normal_event(uid)
        ev["event_timestamp"] = base_time + datetime.timedelta(hours=i*2)
        ev["target_node_id"] = "server_db_02"
        ev["attack_type"] = "INSIDER_DRIFT"
        events.append(ev)
        
    # Drift 2: Starts accessing related repos
    for i in range(12, 25):
        ev = generate_normal_event(uid)
        ev["event_timestamp"] = base_time + datetime.timedelta(hours=i*2)
        ev["target_node_id"] = random.choice(["repo_frontend", "repo_backend"])
        ev["attack_type"] = "INSIDER_DRIFT"
        events.append(ev)
        
    return events

def inject_role_change(user_id: Optional[str] = None) -> list[Dict[str, Any]]:
    """Concept Drift: Subject starts a new role with a new primary target and shifted working hours."""
    uid = user_id if user_id else "user_03"
    base_time = datetime.datetime.now(datetime.timezone.utc)
    events = []
    
    # 20 sequential events hitting a new server at a new time (e.g., 3:00 AM)
    for i in range(20):
        ev = generate_normal_event(uid)
        ev["event_timestamp"] = base_time + datetime.timedelta(hours=i*0.5)
        ev["event_timestamp"] = ev["event_timestamp"].replace(hour=3) # Force off-hours for new role
        ev["target_node_id"] = "server_new_role"
        ev["attack_type"] = "CONCEPT_DRIFT"
        events.append(ev)
        
    return events

ATTACK_INJECTORS = {
    "credential_misuse": inject_credential_misuse,
    "impossible_travel": inject_impossible_travel,
    "machine_speed": inject_machine_speed_movement,
    "privilege_escalation": inject_privilege_escalation,
    "brute_force": inject_brute_force,
    "credential_stuffing": inject_credential_stuffing,
    "device_spoofing": inject_device_spoofing,
    "insider_drift": inject_insider_drift,
    "concept_drift": inject_role_change
}


import requests

# Global persistent session to prevent socket exhaustion (TIME_WAIT state) on rapid requests
http_session = requests.Session()

def write_event_to_db(event_dict: Dict[str, Any]) -> None:
    """Sends generated telemetry event to FastAPI /ingest endpoint to trigger scoring and WS broadcast."""
    import json
    
    # We must serialize datetime to isoformat string
    payload = dict(event_dict)
    if isinstance(payload.get("event_timestamp"), datetime.datetime):
        payload["event_timestamp"] = payload["event_timestamp"].isoformat()
        
    try:
        response = http_session.post(
            "http://127.0.0.1:8000/ingest",
            json=payload,
            timeout=2.0
        )
        response.raise_for_status()
    except Exception as e:
        print(f"[STREAM] Failed to post event to /ingest: {e}")


async def start_event_stream(rate: float = 0.25, forced_attack: Optional[str] = None):
    rate = 0.25  # Force 0.25 as per strict fix directive
    interval = 4.0
    print(f"[STREAM] Starting event generator at {rate} events/sec. Target queue initialized.")

    if forced_attack and forced_attack in ATTACK_INJECTORS:
        print(f"[DEMO TRIGGER] Manually injecting forced attack: {forced_attack.upper()}")
        event = ATTACK_INJECTORS[forced_attack]()
        await event_queue.put(event)
        write_event_to_db(event)

    while True:
        event = generate_normal_event()
        write_event_to_db(event)
        await event_queue.put(event)
        await asyncio.sleep(interval)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CogniTwin-Omega Synthetic Event Generator")
    parser.add_argument("--rate", type=float, default=0.25, help="Events per second (default: 0.25)")
    parser.add_argument(
        "--inject",
        type=str,
        choices=["credential_misuse", "impossible_travel", "machine_speed", "privilege_escalation"],
        help="Manually inject a specific attack event on start"
    )
    args = parser.parse_args()

    try:
        asyncio.run(start_event_stream(rate=args.rate, forced_attack=args.inject))
    except KeyboardInterrupt:
        print("\n[STREAM] Event generator stopped by user.")
