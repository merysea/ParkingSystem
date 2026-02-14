from __future__ import annotations

from datetime import datetime
from flask import Blueprint, current_app, jsonify, request

from ..services.parking_ops import entry_vehicle, exit_vehicle, set_spot_status
from ..storage.json_store import JsonStore

api_bp = Blueprint("api", __name__)


def _store() -> JsonStore:
    return current_app.extensions["parking_store"]


def _ok(data):
    return jsonify({"ok": True, "data": data, "error": None})


def _err(code: str, message: str, status: int = 400):
    return jsonify({"ok": False, "data": None, "error": {"code": code, "message": message}}), status


@api_bp.get("/status")
def status():
    state = _store().load_state()
    free_n = sum(1 for s in state.spots if s.status == "FREE")
    occ_n = sum(1 for s in state.spots if s.status == "OCCUPIED")
    oos_n = sum(1 for s in state.spots if s.status == "OUT_OF_SERVICE")
    return _ok(
        {
            "meta": state.meta,
            "counts": {"free": free_n, "occupied": occ_n, "out_of_service": oos_n},
        }
    )


@api_bp.get("/spots")
def spots():
    state = _store().load_state()
    return _ok(
        {
            "meta": state.meta,
            "spots": [s.to_dict() for s in state.spots],
        }
    )


@api_bp.post("/entry")
def entry():
    body = request.get_json(silent=True) or {}
    plate = body.get("plate", "")
    entrance_id = body.get("entrance_id", "E1")
    prefer_zone = body.get("prefer_zone") or None

    def op(st):
        return entry_vehicle(st, plate=plate, entrance_id=entrance_id, prefer_zone=prefer_zone)

    result = _store().update(op)
    if not result.ok:
        e = result.error or {"code": "ERROR", "message": "unknown"}
        return _err(e["code"], e["message"])
    return _ok(result.data)


@api_bp.post("/exit")
def exit_():
    body = request.get_json(silent=True) or {}
    plate = body.get("plate", "")

    def op(st):
        return exit_vehicle(st, plate=plate)

    result = _store().update(op)
    if not result.ok:
        e = result.error or {"code": "ERROR", "message": "unknown"}
        return _err(e["code"], e["message"])
    return _ok(result.data)


@api_bp.post("/spots/set")
def spots_set():
    body = request.get_json(silent=True) or {}
    spot_id = body.get("spot_id", "")
    status = body.get("status", "")
    plate = body.get("plate")

    def op(st):
        return set_spot_status(st, spot_id=spot_id, status=status, plate=plate)

    result = _store().update(op)
    if not result.ok:
        e = result.error or {"code": "ERROR", "message": "unknown"}
        return _err(e["code"], e["message"])
    return _ok(result.data)


@api_bp.get("/history")
def history():
    plate = (request.args.get("plate") or "").strip().upper()
    if not plate:
        return _err("INVALID_PLATE", "车牌号不能为空")

    state = _store().load_state()
    sessions = state.history.get(plate, [])

    total_minutes = 0
    now_dt = datetime.now()

    def parse_dt(ts: str | None) -> datetime | None:
        if not ts:
            return None
        try:
            return datetime.fromisoformat(ts)
        except Exception:
            return None

    out_sessions = []
    for s in sessions:
        t_in = parse_dt(s.in_at)
        t_out = parse_dt(s.out_at)
        minutes = None
        if t_in:
            t_end = t_out or now_dt
            seconds = max(0, int((t_end - t_in).total_seconds()))
            minutes = max(1, (seconds + 59) // 60)
            total_minutes += minutes
        out_sessions.append(
            {
                **s.to_dict(),
                "status": "IN" if s.out_at is None else "OUT",
                "minutes": minutes,
            }
        )

    h = total_minutes // 60
    m = total_minutes % 60

    return _ok(
        {
            "plate": plate,
            "summary": {
                "count": len(sessions),
                "total_minutes": total_minutes,
                "h": h,
                "m": m,
                "text": f"一共停车{len(sessions)}次，一共停{h}h{m}min",
            },
            "sessions": out_sessions,
        }
    )
