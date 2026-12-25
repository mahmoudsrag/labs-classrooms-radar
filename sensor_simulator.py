"""Simulated IoT motion sensors for the Labs & Classrooms Radar prototype.

Real deployment: one PIR motion sensor per room publishes an MQTT message
(`rooms/<room_id>/motion`) whenever it sees movement. This script fakes that
stream and writes a small JSON state file the dashboard reads:

    {"generated_at": "...", "rooms": [{"room_id": "...", "last_motion": "..."}]}

Run:
    python sensor_simulator.py --interval 5
"""
from __future__ import annotations

import argparse
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

ROOMS = [
    {"room_id": "LAB-101", "name": "Data Science Lab 1", "capacity": 30, "kind": "lab"},
    {"room_id": "LAB-102", "name": "AI Lab", "capacity": 24, "kind": "lab"},
    {"room_id": "LAB-103", "name": "Networks Lab", "capacity": 28, "kind": "lab"},
    {"room_id": "CLS-201", "name": "Lecture Hall A", "capacity": 80, "kind": "classroom"},
    {"room_id": "CLS-202", "name": "Lecture Hall B", "capacity": 60, "kind": "classroom"},
    {"room_id": "CLS-203", "name": "Seminar Room", "capacity": 20, "kind": "classroom"},
]

STATE_FILE = Path("data/state.json")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def tick(state: dict) -> dict:
    """Advance every room by one simulated interval.

    A room gets motion with a probability that depends on the time of day and
    the room kind, which is enough to make the dashboard look alive.
    """
    hour = datetime.now().hour
    in_class_hours = 8 <= hour <= 18
    for room in state["rooms"]:
        base = 0.55 if in_class_hours else 0.12
        if room["kind"] == "classroom":
            base += 0.1
        if random.random() < base:
            room["last_motion"] = now_iso()
            room["motion_events"] = room.get("motion_events", 0) + 1
    state["generated_at"] = now_iso()
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=float, default=5.0, help="seconds between ticks")
    parser.add_argument("--out", default=str(STATE_FILE), help="state file path")
    args = parser.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    state = {
        "generated_at": now_iso(),
        "rooms": [
            {
                "room_id": room["room_id"],
                "name": room["name"],
                "capacity": room["capacity"],
                "kind": room["kind"],
                "last_motion": now_iso(),
                "motion_events": 0,
            }
            for room in ROOMS
        ],
    }

    print(f"Writing simulated sensor state to {out} every {args.interval:g}s (Ctrl+C to stop).")
    try:
        while True:
            state = tick(state)
            out.write_text(json.dumps(state, indent=2), encoding="utf-8")
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
