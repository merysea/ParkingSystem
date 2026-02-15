from __future__ import annotations

from datetime import datetime
from flask import Blueprint, current_app, redirect, render_template, request, url_for

from ..config import Config
from ..services.parking_ops import entry_vehicle, exit_vehicle, find_vehicle
from ..storage.json_store import JsonStore

pages_bp = Blueprint("pages", __name__)


def _cfg() -> Config:
    return current_app.config["PARKING_CONFIG"]


def _store() -> JsonStore:
    return current_app.extensions["parking_store"]


def _dashboard_ctx(state):
    free_n = sum(1 for s in state.spots if s.status == "FREE")
    occ_n = sum(1 for s in state.spots if s.status == "OCCUPIED")
    oos_n = sum(1 for s in state.spots if s.status == "OUT_OF_SERVICE")

    def last_dt(v) -> datetime:
        ts = v.out_at or v.in_at or ""
        try:
            return datetime.fromisoformat(ts)
        except Exception:
            return datetime.min

    vehicles = sorted(state.vehicles.values(), key=last_dt, reverse=True)[:20]
    entrances = state.meta.get("entrances") or [{"id": "E1"}]
    return {
        "meta": state.meta,
        "free_n": free_n,
        "occ_n": occ_n,
        "oos_n": oos_n,
        "vehicles": vehicles,
        "entrances": entrances,
    }


def _render_dashboard(*, state, **extra):
    ctx = _dashboard_ctx(state)
    ctx.update(extra)
    return render_template("dashboard.html", **ctx)


@pages_bp.route("/", methods=["GET", "POST"])
def dashboard():
    if request.method == "POST":
        action = (request.form.get("action") or "").strip().lower()

        if action == "entry":
            plate = request.form.get("plate", "")
            entrance_id = request.form.get("entrance_id", "E1")
            prefer_zone = request.form.get("prefer_zone") or None

            def op(st):
                return entry_vehicle(st, plate=plate, entrance_id=entrance_id, prefer_zone=prefer_zone)

            result = _store().update(op)
            state2 = _store().load_state()
            extra = {
                "ops_focus": "entry",
                "entry_plate": plate,
                "entry_entrance_id": entrance_id,
                "entry_prefer_zone": prefer_zone or "",
            }
            if result.ok:
                extra["entry_data"] = result.data or {}
                extra["highlight"] = ((extra["entry_data"].get("spot") or {}).get("id")) or ""
            else:
                extra["entry_error"] = result.error
            return _render_dashboard(state=state2, **extra)

        if action == "exit":
            plate = request.form.get("plate", "")

            def op(st):
                return exit_vehicle(st, plate=plate)

            result = _store().update(op)
            state2 = _store().load_state()
            extra = {"ops_focus": "exit", "exit_plate": plate}
            if result.ok:
                extra["exit_data"] = result.data or {}
            else:
                extra["exit_error"] = result.error
            return _render_dashboard(state=state2, **extra)

        if action == "find":
            plate = request.form.get("plate", "")
            state = _store().load_state()
            result = find_vehicle(state, plate=plate)
            extra = {"ops_focus": "find", "find_plate": plate}
            if result.ok:
                extra["find_data"] = result.data or {}
                extra["highlight"] = ((extra["find_data"].get("spot") or {}).get("id")) or ""
            else:
                extra["find_error"] = result.error
            return _render_dashboard(state=state, **extra)

    state = _store().load_state()
    return _render_dashboard(state=state)


@pages_bp.route("/in", methods=["GET", "POST"])
def in_form():
    if request.method == "POST":
        return dashboard()
    return redirect(url_for("pages.dashboard") + "#ops-entry")


@pages_bp.route("/out", methods=["GET", "POST"])
def out_form():
    if request.method == "POST":
        return dashboard()
    return redirect(url_for("pages.dashboard") + "#ops-exit")


@pages_bp.route("/find", methods=["GET", "POST"])
def find_form():
    if request.method == "POST":
        return dashboard()
    return redirect(url_for("pages.dashboard") + "#ops-find")


@pages_bp.get("/map")
def map_page():
    state = _store().load_state()
    grid = state.meta.get("grid") or {"rows": 10, "cols": 10}
    highlight = request.args.get("highlight")
    return render_template(
        "map.html",
        meta=state.meta,
        grid=grid,
        poll_seconds=_cfg().poll_seconds,
        highlight=highlight,
    )


@pages_bp.get("/admin/spots")
def admin_spots():
    state = _store().load_state()
    grid = state.meta.get("grid") or {"rows": 10, "cols": 10}
    return render_template("admin_spots.html", meta=state.meta, grid=grid, poll_seconds=_cfg().poll_seconds)


@pages_bp.get("/history")
def history_page():
    plate = (request.args.get("plate") or "").strip().upper()
    state = _store().load_state()

    def parse_dt(ts: str | None) -> datetime | None:
        if not ts:
            return None
        try:
            return datetime.fromisoformat(ts)
        except Exception:
            return None

    recent: list[tuple[datetime, str]] = []
    for p, sessions in (state.history or {}).items():
        if not p or not sessions:
            continue
        last = None
        for s in sessions:
            t = parse_dt(getattr(s, "out_at", None)) or parse_dt(getattr(s, "in_at", None))
            if t and (last is None or t > last):
                last = t
        if last:
            recent.append((last, str(p).upper()))
    recent.sort(key=lambda x: x[0], reverse=True)
    recent_plates = [p for _, p in recent][:20]

    rows = []
    summary = None
    if plate:
        sessions = state.history.get(plate, [])
        total_minutes = 0
        now_dt = datetime.now()

        for idx, s in enumerate(sessions, start=1):
            t_in = parse_dt(s.in_at)
            t_out = parse_dt(s.out_at)
            status = "IN" if s.out_at is None else "OUT"

            minutes = None
            if t_in:
                t_end = t_out or now_dt
                seconds = max(0, int((t_end - t_in).total_seconds()))
                minutes = max(1, (seconds + 59) // 60)
                total_minutes += minutes

            rows.append(
                {
                    "idx": idx,
                    "status": status,
                    "in_at": s.in_at,
                    "out_at": s.out_at,
                    "spot_id": s.spot_id,
                    "minutes": minutes,
                }
            )

        h = total_minutes // 60
        m = total_minutes % 60
        summary = {
            "count": len(sessions),
            "total_minutes": total_minutes,
            "h": h,
            "m": m,
            "text": f"一共停车{len(sessions)}次，一共停{h}h{m}min",
        }

        rows = list(reversed(rows))

    return render_template(
        "history.html",
        plate=plate,
        rows=rows,
        summary=summary,
        recent_plates=recent_plates,
    )
