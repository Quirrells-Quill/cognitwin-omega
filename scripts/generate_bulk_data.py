import os
import sys
import math
import random
import datetime
import numpy as np
from typing import List, Dict, Any

# Ensure project root is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.connect import engine, SessionLocal
from db.schema import Base, EventRecord

# --- CONFIGURATION ---
TOTAL_EVENTS = 50000
DAYS = 30
START_TIME = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=DAYS)

USERS = [f"user_{i:02d}" for i in range(1, 26)]
SERVERS = [f"server_prod_{i:02d}" for i in range(1, 6)] + [f"server_db_{i:02d}" for i in range(1, 4)]
REPOS = [f"repo_core_{i:02d}" for i in range(1, 3)]
ALL_TARGETS = SERVERS + REPOS

USER_PROFILES = {}
for i, u in enumerate(USERS):
    if i < 5:
        USER_PROFILES[u] = "DevOps_Eng"
    elif i < 10:
        USER_PROFILES[u] = "Data_Analyst"
    elif i < 20:
        USER_PROFILES[u] = "Jr_Dev"
    else:
        USER_PROFILES[u] = "Manager"

USER_DEVICE_MAP = {u: f"fp_{u}_primary" for u in USERS}

def get_base_latency(profile: str) -> (float, float):
    if profile == "DevOps_Eng": return 25.0, 10.0
    if profile == "Data_Analyst": return 200.0, 50.0
    if profile == "Jr_Dev": return 150.0, 100.0
    return 80.0, 20.0

def get_base_dwell(profile: str) -> (float, float):
    if profile == "DevOps_Eng": return 500.0, 200.0
    if profile == "Data_Analyst": return 15000.0, 5000.0
    if profile == "Jr_Dev": return 5000.0, 2000.0
    return 2000.0, 1000.0

def get_targets(profile: str) -> List[str]:
    if profile == "DevOps_Eng": return SERVERS
    if profile == "Data_Analyst": return [s for s in SERVERS if "db" in s] + REPOS
    if profile == "Jr_Dev": return REPOS + [SERVERS[0]]
    return [SERVERS[0], REPOS[0]]

def _generate_attack_credential_misuse(base_time: datetime.datetime) -> List[Dict[str, Any]]:
    # Attacker steals low-priv credentials, attempts 3-5 accesses with wrong device
    events = []
    user = random.choice([u for u, p in USER_PROFILES.items() if p == "Jr_Dev"])
    targets = get_targets("Jr_Dev")
    
    t = base_time
    num_events = random.randint(3, 5)
    for i in range(num_events):
        target = random.choice(targets) if i < num_events - 1 else "server_db_01_root"
        events.append({
            "event_timestamp": t,
            "source_node_id": user,
            "target_node_id": target,
            "hr_role_cluster": "Jr_Dev",
            "device_fingerprint": f"hacked_foreign_device_{random.randint(100,999)}",
            "network_latency_ms": random.uniform(200.0, 400.0),
            "geo_distance_km": random.uniform(500.0, 2000.0),
            "bytes_transferred": int(random.uniform(1000, 5000)),
            "dwell_time_ms": random.uniform(100.0, 200.0),
            "ui_network_delta_ms": random.uniform(10.0, 50.0),
            "typing_cadence_variance": random.uniform(0.05, 0.1),
            "active_jira_ticket": False,
            "days_to_quarter_end": 15,
            "attack_type": "CREDENTIAL_MISUSE"
        })
        t += datetime.timedelta(seconds=random.randint(30, 120))
    return events

def _generate_attack_impossible_travel(base_time: datetime.datetime) -> List[Dict[str, Any]]:
    user = random.choice(USERS)
    profile = USER_PROFILES[user]
    events = []
    
    # Event 1: Normal login
    events.append({
        "event_timestamp": base_time,
        "source_node_id": user,
        "target_node_id": random.choice(get_targets(profile)),
        "hr_role_cluster": profile,
        "device_fingerprint": USER_DEVICE_MAP[user],
        "network_latency_ms": get_base_latency(profile)[0],
        "geo_distance_km": 10.0,
        "bytes_transferred": 5000,
        "dwell_time_ms": get_base_dwell(profile)[0],
        "ui_network_delta_ms": 400.0,
        "typing_cadence_variance": 0.15,
        "active_jira_ticket": True,
        "days_to_quarter_end": 15,
        "attack_type": "NORMAL"
    })
    
    # Event 2: Impossible travel login 1 hour later
    events.append({
        "event_timestamp": base_time + datetime.timedelta(minutes=45),
        "source_node_id": user,
        "target_node_id": random.choice(get_targets(profile)),
        "hr_role_cluster": profile,
        "device_fingerprint": f"fp_{user}_spoofed",
        "network_latency_ms": 400.0,
        "geo_distance_km": random.uniform(8000.0, 12000.0),
        "bytes_transferred": 5000,
        "dwell_time_ms": 100.0,
        "ui_network_delta_ms": 50.0,
        "typing_cadence_variance": 0.2,
        "active_jira_ticket": False,
        "days_to_quarter_end": 15,
        "attack_type": "IMPOSSIBLE_TRAVEL"
    })
    return events

def _generate_attack_machine_speed(base_time: datetime.datetime) -> List[Dict[str, Any]]:
    user = random.choice(USERS)
    profile = USER_PROFILES[user]
    events = []
    t = base_time
    
    # 1 normal, then 5 bot speed
    for i in range(6):
        events.append({
            "event_timestamp": t,
            "source_node_id": user,
            "target_node_id": ALL_TARGETS[i % len(ALL_TARGETS)],
            "hr_role_cluster": profile,
            "device_fingerprint": USER_DEVICE_MAP[user],
            "network_latency_ms": get_base_latency(profile)[0] if i == 0 else 300.0,
            "geo_distance_km": 10.0,
            "bytes_transferred": 5000 if i == 0 else random.randint(500000, 1000000),
            "dwell_time_ms": get_base_dwell(profile)[0] if i == 0 else random.uniform(1.0, 5.0),
            "ui_network_delta_ms": 400.0 if i == 0 else random.uniform(0.1, 2.0),
            "typing_cadence_variance": 0.15 if i == 0 else 0.0001,
            "active_jira_ticket": i == 0,
            "days_to_quarter_end": 15,
            "attack_type": "NORMAL" if i == 0 else "MACHINE_SPEED_LATERAL_MOVEMENT"
        })
        t += datetime.timedelta(seconds=random.randint(1, 3))
    return events

def _generate_attack_privilege_escalation(base_time: datetime.datetime) -> List[Dict[str, Any]]:
    user = random.choice([u for u, p in USER_PROFILES.items() if p == "Manager"])
    events = []
    t = base_time
    
    for i in range(6):
        events.append({
            "event_timestamp": t,
            "source_node_id": user,
            "target_node_id": "server_prod_root" if i > 0 else random.choice(get_targets("Manager")),
            "hr_role_cluster": "Manager",
            "device_fingerprint": USER_DEVICE_MAP[user],
            "network_latency_ms": get_base_latency("Manager")[0],
            "geo_distance_km": 10.0,
            "bytes_transferred": 5000 if i == 0 else random.randint(1000000, 5000000),
            "dwell_time_ms": get_base_dwell("Manager")[0],
            "ui_network_delta_ms": 400.0,
            "typing_cadence_variance": 0.15,
            "active_jira_ticket": False,
            "days_to_quarter_end": 15,
            "attack_type": "NORMAL" if i == 0 else "PRIVILEGE_ESCALATION"
        })
        t += datetime.timedelta(minutes=random.randint(5, 15))
    return events


def generate_bulk_events():
    print("Resetting database...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    
    events = []
    current_time = START_TIME
    
    # Pre-generate attacks
    attack_events = []
    for _ in range(100):
        t = START_TIME + datetime.timedelta(seconds=random.randint(0, DAYS * 86400))
        attack_events.extend(_generate_attack_credential_misuse(t))
        t = START_TIME + datetime.timedelta(seconds=random.randint(0, DAYS * 86400))
        attack_events.extend(_generate_attack_impossible_travel(t))
        t = START_TIME + datetime.timedelta(seconds=random.randint(0, DAYS * 86400))
        attack_events.extend(_generate_attack_machine_speed(t))
        t = START_TIME + datetime.timedelta(seconds=random.randint(0, DAYS * 86400))
        attack_events.extend(_generate_attack_privilege_escalation(t))
    
    print(f"Generated {len(attack_events)} attack events.")
    events.extend(attack_events)
    
    # Generate normal events
    normal_target = TOTAL_EVENTS - len(attack_events)
    print(f"Generating {normal_target} normal events...")
    
    # Simple temporal simulation
    for i in range(normal_target):
        # Time distribution: Peak during 9-5
        if random.random() < 0.8:
            # Work hours
            h = random.randint(9, 16)
        else:
            h = random.choice(list(range(0, 9)) + list(range(17, 24)))
            
        days_passed = random.randint(0, DAYS - 1)
        # Weekends 5% chance
        is_weekend = (START_TIME + datetime.timedelta(days=days_passed)).weekday() >= 5
        if is_weekend and random.random() > 0.05:
            continue
            
        m = random.randint(0, 59)
        s = random.randint(0, 59)
        ev_time = START_TIME + datetime.timedelta(days=days_passed, hours=h, minutes=m, seconds=s)
        
        user = random.choice(USERS)
        profile = USER_PROFILES[user]
        
        # Monthly spike logic
        month_end = days_passed >= 25
        
        lat_mu, lat_sig = get_base_latency(profile)
        if random.random() < 0.05:
            lat_mu = 300.0  # outlier
            
        dw_mu, dw_sig = get_base_dwell(profile)
        
        bytes_tx = int(np.random.lognormal(mean=9.0, sigma=1.2))
        if month_end:
            bytes_tx *= 3
            
        geo = float(np.random.exponential(scale=10.0))
        if random.random() < 0.04:
            geo = random.uniform(500, 5000) # Legitimate travel
            
        device = USER_DEVICE_MAP[user]
        if random.random() < 0.08:
            device = f"fp_{user}_secondary"
            
        events.append({
            "event_timestamp": ev_time,
            "source_node_id": user,
            "target_node_id": random.choice(get_targets(profile)),
            "hr_role_cluster": profile,
            "device_fingerprint": device,
            "network_latency_ms": max(5.0, random.gauss(lat_mu, lat_sig)),
            "geo_distance_km": round(geo, 2),
            "bytes_transferred": bytes_tx,
            "dwell_time_ms": max(50.0, random.gauss(dw_mu, dw_sig)),
            "ui_network_delta_ms": max(20.0, random.gauss(400, 100)),
            "typing_cadence_variance": max(0.01, random.gauss(0.1, 0.05) if profile != "Jr_Dev" else random.gauss(0.15, 0.05)),
            "active_jira_ticket": random.random() < 0.7,
            "days_to_quarter_end": 30 - days_passed,
            "attack_type": "NORMAL"
        })
        
        if i % 10000 == 0 and i > 0:
            print(f"  {i} events generated...")

    print("Sorting events chronologically...")
    events.sort(key=lambda x: x["event_timestamp"])
    
    # Cap to exactly TOTAL_EVENTS
    events = events[:TOTAL_EVENTS]

    print("Inserting into database...")
    db = SessionLocal()
    batch_size = 5000
    for i in range(0, len(events), batch_size):
        batch = events[i:i+batch_size]
        records = [EventRecord(**e) for e in batch]
        db.add_all(records)
        db.commit()
        print(f"  Inserted {i+len(batch)} / {len(events)}")
    
    db.close()
    
    # Stats
    attacks = {}
    for e in events:
        t = e["attack_type"]
        attacks[t] = attacks.get(t, 0) + 1
        
    print("\nGeneration Complete!")
    print(f"Total Events: {len(events)}")
    print("Class Distribution:")
    for k, v in attacks.items():
        print(f"  {k}: {v} ({v/len(events)*100:.2f}%)")

if __name__ == "__main__":
    generate_bulk_events()
