from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from ..models import Event, ParkingSession, ParkingState, Vehicle, now_iso
from .guidance import recommend_spot


def _norm_plate(plate: str) -> str:
    return plate.strip().upper()


def _find_spot(state: ParkingState, spot_id: str):
    for s in state.spots:
        if s.id == spot_id:
            return s
    return None


def _append_event(state: ParkingState, type_: str, payload: dict[str, Any]) -> None:
    state.events.append(Event(ts=now_iso(), type=type_, payload=payload))
    if len(state.events) > 200:
        state.events = state.events[-200:]


@dataclass(frozen=True)
class OpResult:
    ok: bool
    data: dict[str, Any] | None = None
    error: dict[str, str] | None = None

    def to_api(self) -> dict[str, Any]:
        return {"ok": self.ok, "data": self.data, "error": self.error}


def entry_vehicle(state: ParkingState, plate: str, entrance_id: str = "E1", prefer_zone: str | None = None) -> OpResult:
    plate2 = _norm_plate(plate)
    if not plate2:
        return OpResult(ok=False, error={"code": "INVALID_PLATE", "message": "车牌号不能为空"})

    existing = state.vehicles.get(plate2)
    if existing and existing.status == "IN":
        return OpResult(
            ok=False,
            error={"code": "ALREADY_IN", "message": f"车辆已在场内，车位：{existing.spot_id or '未知'}"},
        )

    guide = recommend_spot(state, entrance_id=entrance_id, prefer_zone=prefer_zone)
    if not guide.ok or not guide.spot:
        return OpResult(ok=False, error={"code": "NO_SPOT", "message": guide.message or "无可用车位"})

    spot = _find_spot(state, guide.spot.id)
    if not spot or spot.status != "FREE":
        return OpResult(ok=False, error={"code": "RACE", "message": "推荐车位已不可用，请重试"})

    spot.status = "OCCUPIED"
    spot.plate = plate2
    ts_in = now_iso()
    spot.sensor_ts = ts_in

    v = Vehicle(plate=plate2, status="IN", spot_id=spot.id, in_at=ts_in, out_at=None)
    state.vehicles[plate2] = v

    sessions = state.history.setdefault(plate2, [])
    sessions.append(ParkingSession(in_at=ts_in, out_at=None, spot_id=spot.id, entrance_id=entrance_id))
    if len(sessions) > 500:
        state.history[plate2] = sessions[-500:]

    _append_event(state, "ENTRY", {"plate": plate2, "spot_id": spot.id, "entrance_id": entrance_id})
    return OpResult(
        ok=True,
        data={
            "plate": plate2,
            "spot": spot.to_dict(),
            "guidance": guide.to_dict(),
        },
    )


def exit_vehicle(state: ParkingState, plate: str) -> OpResult:
    plate2 = _norm_plate(plate)
    if not plate2:
        return OpResult(ok=False, error={"code": "INVALID_PLATE", "message": "车牌号不能为空"})

    v = state.vehicles.get(plate2)
    if not v or v.status != "IN":
        return OpResult(ok=False, error={"code": "NOT_IN", "message": "未找到在场内的车辆记录"})

    spot_id = v.spot_id
    if spot_id:
        spot = _find_spot(state, spot_id)
        if spot:
            spot.status = "FREE"
            spot.plate = None
            spot.sensor_ts = now_iso()

    out_at = now_iso()
    v.status = "OUT"
    v.out_at = out_at
    v.spot_id = None

    session_in_at = v.in_at
    sessions = state.history.get(plate2) or []
    for s in reversed(sessions):
        if s.out_at is None:
            s.out_at = out_at
            s.spot_id = s.spot_id or spot_id
            session_in_at = s.in_at or session_in_at
            break

    minutes = None
    if session_in_at:
        try:
            t_in = datetime.fromisoformat(session_in_at)
            t_out = datetime.fromisoformat(out_at)
            seconds = max(0, int((t_out - t_in).total_seconds()))
            minutes = max(1, (seconds + 59) // 60)
        except Exception:
            minutes = None

    _append_event(state, "EXIT", {"plate": plate2, "spot_id": spot_id})
    return OpResult(ok=True, data={"plate": plate2, "spot_id": spot_id, "minutes": minutes})


def find_vehicle(state: ParkingState, plate: str) -> OpResult:
    plate2 = _norm_plate(plate)
    if not plate2:
        return OpResult(ok=False, error={"code": "INVALID_PLATE", "message": "车牌号不能为空"})

    v = state.vehicles.get(plate2)
    if not v or v.status != "IN" or not v.spot_id:
        return OpResult(ok=False, error={"code": "NOT_FOUND", "message": "车辆不在场内或无车位信息"})

    spot = _find_spot(state, v.spot_id)
    if not spot:
        return OpResult(ok=False, error={"code": "SPOT_MISSING", "message": "车辆车位信息异常"})

    return OpResult(ok=True, data={"plate": plate2, "spot": spot.to_dict()})


def set_spot_status(state: ParkingState, spot_id: str, status: str, plate: str | None) -> OpResult:
    spot = _find_spot(state, spot_id)
    if not spot:
        return OpResult(ok=False, error={"code": "SPOT_NOT_FOUND", "message": "车位不存在"})

    status2 = status.strip().upper()
    if status2 not in {"FREE", "OCCUPIED", "OUT_OF_SERVICE"}:
        return OpResult(ok=False, error={"code": "INVALID_STATUS", "message": "非法状态"})

    plate2 = _norm_plate(plate) if plate else None

    prev_plate = spot.plate
    if prev_plate and prev_plate in state.vehicles and state.vehicles[prev_plate].spot_id == spot.id:
        state.vehicles[prev_plate].status = "OUT"
        state.vehicles[prev_plate].out_at = now_iso()
        state.vehicles[prev_plate].spot_id = None

    if status2 == "FREE":
        spot.status = "FREE"
        spot.plate = None
    elif status2 == "OUT_OF_SERVICE":
        spot.status = "OUT_OF_SERVICE"
        spot.plate = None
    else:
        spot.status = "OCCUPIED"
        spot.plate = plate2
        if plate2:
            v = state.vehicles.get(plate2) or Vehicle(plate=plate2, status="OUT", spot_id=None)
            v.status = "IN"
            v.spot_id = spot.id
            v.in_at = v.in_at or now_iso()
            v.out_at = None
            state.vehicles[plate2] = v

    spot.sensor_ts = now_iso()
    _append_event(state, "SENSOR_UPDATE", {"spot_id": spot.id, "status": spot.status, "plate": spot.plate})
    return OpResult(ok=True, data={"spot": spot.to_dict()})
