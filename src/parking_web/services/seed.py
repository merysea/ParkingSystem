from __future__ import annotations

from typing import Any

from ..models import Event, ParkingState, SCHEMA_VERSION, Spot, now_iso


def _zone_for_col(c: int, cols: int) -> str:
    quarter = max(1, cols // 4)
    if c < quarter:
        return "A"
    if c < quarter * 2:
        return "B"
    if c < quarter * 3:
        return "C"
    return "D"


def build_default_state(rows: int, cols: int, entrances: list[dict[str, Any]]) -> ParkingState:
    meta = {
        "schema_version": SCHEMA_VERSION,
        "grid": {"rows": rows, "cols": cols},
        "entrances": entrances,
        "updated_at": now_iso(),
    }

    counts: dict[str, int] = {"A": 0, "B": 0, "C": 0, "D": 0}
    spots: list[Spot] = []
    for r in range(rows):
        for c in range(cols):
            zone = _zone_for_col(c, cols)
            counts[zone] += 1
            sid = f"{zone}-{counts[zone]:02d}"
            spots.append(Spot(id=sid, zone=zone, r=r, c=c, status="FREE", plate=None, sensor_ts=None))

    events = [Event(ts=now_iso(), type="INIT", payload={"rows": rows, "cols": cols, "entrances": entrances})]
    return ParkingState(meta=meta, spots=spots, vehicles={}, events=events, history={})
