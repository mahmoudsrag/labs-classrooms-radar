"""Streamlit dashboard: live room availability from the sensor state file.

Run the simulator in one terminal, the dashboard in another:

    python sensor_simulator.py --interval 5
    streamlit run dashboard/app.py
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

STATE_FILE = Path("data/state.json")
FREE_AFTER_MINUTES = 10  # no motion for this long means the room is free

st.set_page_config(page_title="Labs & Classrooms Radar", page_icon="🏫", layout="wide")


@st.cache_data(ttl=3)
def load_state(path: str) -> dict | None:
    file = Path(path)
    if not file.exists():
        return None
    return json.loads(file.read_text(encoding="utf-8"))


def minutes_since(timestamp: str) -> float:
    seen = datetime.fromisoformat(timestamp)
    if seen.tzinfo is None:
        seen = seen.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - seen).total_seconds() / 60.0


def build_frame(state: dict) -> pd.DataFrame:
    rows = []
    for room in state["rooms"]:
        idle = minutes_since(room["last_motion"])
        rows.append(
            {
                "Room": room["room_id"],
                "Name": room["name"],
                "Type": room["kind"],
                "Capacity": room["capacity"],
                "Status": "Occupied" if idle < FREE_AFTER_MINUTES else "Free",
                "Idle (min)": round(idle, 1),
                "Motion events": room.get("motion_events", 0),
            }
        )
    return pd.DataFrame(rows)


st.title("🏫 Labs & Classrooms Radar")
st.caption(
    "Live availability estimated from IoT motion sensors. "
    f"A room counts as free after {FREE_AFTER_MINUTES} minutes without motion."
)

state = load_state(str(STATE_FILE))
if state is None:
    st.warning(
        "No sensor state found. Start the simulator first: `python sensor_simulator.py --interval 5`"
    )
    st.stop()

frame = build_frame(state)
free = frame[frame["Status"] == "Free"]
occupied = frame[frame["Status"] == "Occupied"]

left, middle, right = st.columns(3)
left.metric("Rooms free now", len(free))
middle.metric("Rooms occupied", len(occupied))
right.metric("Seats free (est.)", int(free["Capacity"].sum()))

tab_all, tab_free, tab_occupied = st.tabs(["All rooms", "Free now", "Occupied"])
with tab_all:
    st.dataframe(frame, use_container_width=True, hide_index=True)
with tab_free:
    st.dataframe(free, use_container_width=True, hide_index=True)
with tab_occupied:
    st.dataframe(occupied, use_container_width=True, hide_index=True)

st.divider()
st.caption(f"Last sensor update: {state['generated_at']}")
st.caption(
    "Prototype: occupancy is inferred from motion, not counted. "
    "A room can be marked free while people sit still."
)
