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


@pages_bp.get("/")
def dashboard():
    state = _store().load_state()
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
    return render_template(
        "dashboard.html",
        meta=state.meta,
        free_n=free_n,
        occ_n=occ_n,
        oos_n=oos_n,
        vehicles=vehicles,
    )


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


@pages_bp.get("/in")
def in_form():
    state = _store().load_state()
    entrances = state.meta.get("entrances") or [{"id": "E1"}]
    return render_template("in.html", entrances=entrances)


@pages_bp.post("/in")
def in_submit():
    plate = request.form.get("plate", "")
    entrance_id = request.form.get("entrance_id", "E1")
    prefer_zone = request.form.get("prefer_zone") or None

    def op(st):
        return entry_vehicle(st, plate=plate, entrance_id=entrance_id, prefer_zone=prefer_zone)

    result = _store().update(op)
    if not result.ok:
        state = _store().load_state()
        entrances = state.meta.get("entrances") or [{"id": "E1"}]
        return render_template("in.html", entrances=entrances, error=result.error, plate=plate), 400

    data = result.data or {}
    spot = (data.get("spot") or {}).get("id")
    return render_template("in_result.html", data=data, highlight=spot)


@pages_bp.get("/out")
def out_form():
    return render_template("out.html")


@pages_bp.post("/out")
def out_submit():
    plate = request.form.get("plate", "")

    def op(st):
        return exit_vehicle(st, plate=plate)

    result = _store().update(op)
    if not result.ok:
        return render_template("out.html", error=result.error, plate=plate), 400
    return render_template("out_result.html", data=result.data)


@pages_bp.get("/find")
def find_form():
    return render_template("find.html")


@pages_bp.post("/find")
def find_submit():
    plate = request.form.get("plate", "")
    state = _store().load_state()
    result = find_vehicle(state, plate=plate)
    if not result.ok:
        return render_template("find.html", error=result.error, plate=plate), 400
    spot_id = (result.data or {}).get("spot", {}).get("id")
    return redirect(url_for("pages.map_page", highlight=spot_id))


@pages_bp.get("/admin/spots")
def admin_spots():
    state = _store().load_state()
    grid = state.meta.get("grid") or {"rows": 10, "cols": 10}
    return render_template("admin_spots.html", meta=state.meta, grid=grid, poll_seconds=_cfg().poll_seconds)
