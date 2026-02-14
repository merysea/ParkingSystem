from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


SCHEMA_VERSION = 1


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


@dataclass
class Spot:
    id: str
    zone: str
    r: int
    c: int
    status: str  # FREE | OCCUPIED | OUT_OF_SERVICE
    plate: str | None = None
    sensor_ts: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "zone": self.zone,
            "r": self.r,
            "c": self.c,
            "status": self.status,
            "plate": self.plate,
            "sensor_ts": self.sensor_ts,
        }

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Spot":
        return Spot(
            id=str(d["id"]),
            zone=str(d.get("zone") or ""),
            r=int(d["r"]),
            c=int(d["c"]),
            status=str(d.get("status", "FREE")),
            plate=d.get("plate"),
            sensor_ts=d.get("sensor_ts"),
        )


@dataclass
class Vehicle:
    plate: str
    status: str  # IN | OUT
    spot_id: str | None
    in_at: str | None = None
    out_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "plate": self.plate,
            "status": self.status,
            "spot_id": self.spot_id,
            "in_at": self.in_at,
            "out_at": self.out_at,
        }

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Vehicle":
        return Vehicle(
            plate=str(d["plate"]),
            status=str(d.get("status", "OUT")),
            spot_id=d.get("spot_id"),
            in_at=d.get("in_at"),
            out_at=d.get("out_at"),
        )


@dataclass
class Event:
    ts: str
    type: str
    payload: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"ts": self.ts, "type": self.type, "payload": self.payload}

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Event":
        return Event(ts=str(d["ts"]), type=str(d["type"]), payload=dict(d.get("payload") or {}))


@dataclass
class ParkingSession:
    in_at: str
    out_at: str | None = None
    spot_id: str | None = None
    entrance_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "in_at": self.in_at,
            "out_at": self.out_at,
            "spot_id": self.spot_id,
            "entrance_id": self.entrance_id,
        }

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "ParkingSession":
        return ParkingSession(
            in_at=str(d.get("in_at") or ""),
            out_at=d.get("out_at"),
            spot_id=d.get("spot_id"),
            entrance_id=d.get("entrance_id"),
        )


@dataclass
class ParkingState:
    meta: dict[str, Any]
    spots: list[Spot]
    vehicles: dict[str, Vehicle]
    events: list[Event]
    history: dict[str, list[ParkingSession]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "meta": self.meta,
            "spots": [s.to_dict() for s in self.spots],
            "vehicles": {k: v.to_dict() for k, v in self.vehicles.items()},
            "events": [e.to_dict() for e in self.events],
            "history": {
                plate: [s.to_dict() for s in sessions]
                for plate, sessions in self.history.items()
            },
        }

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "ParkingState":
        meta = dict(d.get("meta") or {})
        spots = [Spot.from_dict(x) for x in (d.get("spots") or [])]

        vehicles_raw = d.get("vehicles") or {}
        vehicles: dict[str, Vehicle] = {}
        for k, v in vehicles_raw.items():
            v2 = dict(v)
            v2["plate"] = v2.get("plate") or k
            vehicles[str(k)] = Vehicle.from_dict(v2)

        events = [Event.from_dict(x) for x in (d.get("events") or [])]

        history_raw = d.get("history") if "history" in d else None
        history: dict[str, list[ParkingSession]] = {}
        if isinstance(history_raw, dict):
            for plate, sessions_raw in history_raw.items():
                if not isinstance(sessions_raw, list):
                    continue
                history[str(plate)] = [ParkingSession.from_dict(x or {}) for x in sessions_raw]
        else:
            # Backfill from events when no explicit history exists (older data files).
            for e in events:
                payload = e.payload or {}
                plate = payload.get("plate")
                if not plate:
                    continue
                plate2 = str(plate)
                if e.type == "ENTRY":
                    history.setdefault(plate2, []).append(
                        ParkingSession(
                            in_at=e.ts,
                            out_at=None,
                            spot_id=payload.get("spot_id"),
                            entrance_id=payload.get("entrance_id"),
                        )
                    )
                elif e.type == "EXIT":
                    sessions = history.get(plate2) or []
                    for s in reversed(sessions):
                        if s.out_at is None:
                            s.out_at = e.ts
                            s.spot_id = s.spot_id or payload.get("spot_id")
                            break

        return ParkingState(meta=meta, spots=spots, vehicles=vehicles, events=events, history=history)
