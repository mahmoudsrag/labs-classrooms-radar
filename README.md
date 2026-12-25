# Labs & Classrooms Radar

Real-time occupancy radar for university labs and classrooms: which rooms are free **right now**, how many seats that adds up to, and how long each room has been quiet. This repo holds the system design and a working prototype (simulated sensors + Streamlit dashboard).

**Stack:** Python · Streamlit · pandas · IoT motion sensors (PIR) · MQTT (target architecture)

> Status: prototype. The sensor feed is simulated; the architecture below is the deployment target.

---

## The problem

Students walk between labs and classrooms looking for a free room, and a room that looks empty from the corridor may be booked, or the other way around. Printed schedules do not reflect reality, and asking around wastes the ten minutes between lectures. The radar answers one question fast: **where can I sit right now?**

## System design

```mermaid
flowchart LR
    subgraph Rooms
        P1[PIR sensor LAB-101]
        P2[PIR sensor LAB-102]
        P3[PIR sensor CLS-201]
    end

    P1 -- MQTT rooms/LAB-101/motion --> B[(MQTT broker)]
    P2 -- MQTT rooms/LAB-102/motion --> B
    P3 -- MQTT rooms/CLS-201/motion --> B

    B --> I[Ingest service<br/>last-motion timestamps]
    I --> S[(State store<br/>rooms + last_motion)]
    S --> API[Availability API]
    API --> D[Streamlit dashboard]
    API --> M[Mobile / kiosk view]

    T[(Timetable data)] --> API
```

### Components

| Layer | Prototype | Production target |
|---|---|---|
| Sensors | `sensor_simulator.py` | PIR motion sensors, one per room, ESP32 or Raspberry Pi Pico W |
| Transport | JSON file written every tick | MQTT (`rooms/<room_id>/motion`), QoS 0 is enough for motion |
| Ingest | `tick()` in the simulator | Small service that keeps `last_motion` per room and drops duplicate bursts |
| State | `data/state.json` | Redis (hot state) + Postgres (history for utilisation reports) |
| API | read straight from the state file | FastAPI: `GET /rooms`, `GET /rooms/{id}`, websocket push |
| UI | `dashboard/app.py` | Same dashboard, plus a kiosk mode for each floor |

### Occupancy rule

A room is **occupied** while motion has been seen within the last **10 minutes**; after that it flips to **free**. The window is a single constant (`FREE_AFTER_MINUTES`), chosen because a quiet reading session produces no motion for minutes at a time, while a real 10-minute silence in a used room is rare.

## Data flow

1. A sensor detects movement and publishes a timestamped message.
2. The ingest service overwrites that room's `last_motion`.
3. The dashboard reads all rooms, computes `now - last_motion`, and labels each room free or occupied.
4. Aggregates (rooms free, seats free) are computed from the same frame, so the numbers always agree with the table.

## Running the prototype

```bash
git clone https://github.com/mahmoudsrag/labs-classrooms-radar.git
cd labs-classrooms-radar

python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python sensor_simulator.py --interval 5     # terminal 1: fake the sensors
streamlit run dashboard/app.py              # terminal 2: the radar
```

The simulator writes `data/state.json`; the dashboard reads it and refreshes every few seconds. Stop the simulator and every room eventually flips to **free**, which is exactly the failure mode a real deployment has to handle.

## Honest limitations

- **Motion is not a headcount.** A full room where everyone is reading looks quiet, and a single person walking through a corridor-adjacent room can keep it "occupied".
- **No booking awareness yet.** The timetable is in the target architecture but not wired in; joining bookings with sensor state is what turns this from "is someone there" into "is this room actually free for me".
- **No historical analytics in the prototype.** Persisting `last_motion` transitions would give utilisation heatmaps per room and per hour, which is the most valuable thing a university gets from this.

## Next steps

1. Replace the JSON file with MQTT + Redis and add a `/rooms` API.
2. Join the timetable so a booked room shows as "free until 14:00" instead of just "occupied".
3. Log transitions to Postgres and build a weekly utilisation report.
4. Add a second signal (door sensor or power draw on the lab benches) to correct the motion blind spots.

## License

MIT — see [LICENSE](LICENSE).
