from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..models import ParkingState, Spot


@dataclass(frozen=True)
class GuidanceResult:
    ok: bool
    spot: Spot | None
    distance: int | None
    path_points: list[dict[str, int]]
    message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "spot": self.spot.to_dict() if self.spot else None,
            "distance": self.distance,
            "path_points": self.path_points,
            "message": self.message,
        }


def manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def build_path_points(start: tuple[int, int], end: tuple[int, int]) -> list[dict[str, int]]:
    (r0, c0) = start
    (r1, c1) = end
    points: list[dict[str, int]] = [{"r": r0, "c": c0}]

    r = r0
    while r != r1:
        r += 1 if r1 > r else -1
        points.append({"r": r, "c": c0})

    c = c0
    while c != c1:
        c += 1 if c1 > c else -1
        points.append({"r": r1, "c": c})

    return points


def recommend_spot(
    state: ParkingState,
    entrance_id: str = "E1",
    prefer_zone: str | None = None,
) -> GuidanceResult:
    entrances = state.meta.get("entrances") or []
    ent = next((e for e in entrances if e.get("id") == entrance_id), None) or (entrances[0] if entrances else None)
    if not ent:
        return GuidanceResult(ok=False, spot=None, distance=None, path_points=[], message="未配置入口")

    start = (int(ent["r"]), int(ent["c"]))
    free_spots = [s for s in state.spots if s.status == "FREE"]
    if not free_spots:
        return GuidanceResult(ok=False, spot=None, distance=None, path_points=[], message="当前无可用车位")

    def key(s: Spot) -> tuple[int, int, str, str]:
        dist = manhattan(start, (s.r, s.c))
        zone_pref = 0 if (prefer_zone and s.zone == prefer_zone) else 1
        return (zone_pref, dist, s.zone, s.id)

    best = sorted(free_spots, key=key)[0]
    dist = manhattan(start, (best.r, best.c))
    points = build_path_points(start, (best.r, best.c))
    return GuidanceResult(ok=True, spot=best, distance=dist, path_points=points, message=None)

