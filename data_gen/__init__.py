"""
Synthetic Enterprise Event Stream & Historical Replay Generator.
"""

from .generator import (
    event_queue,
    generate_normal_event,
    inject_credential_misuse,
    inject_impossible_travel,
    inject_machine_speed_movement,
    inject_privilege_escalation,
    ATTACK_INJECTORS,
    start_event_stream
)
from .replay import replay_historical_batch

__all__ = [
    "event_queue",
    "generate_normal_event",
    "inject_credential_misuse",
    "inject_impossible_travel",
    "inject_machine_speed_movement",
    "inject_privilege_escalation",
    "ATTACK_INJECTORS",
    "start_event_stream",
    "replay_historical_batch"
]
