from parking_web.models import ParkingState, Spot
from parking_web.services.guidance import recommend_spot


def _state_with_spots(spots, entrances=None):
    return ParkingState(
        meta={
            "schema_version": 1,
            "grid": {"rows": 2, "cols": 2},
            "entrances": entrances or [{"id": "E1", "r": 0, "c": 0}],
        },
        spots=spots,
        vehicles={},
        events=[],
        history={},
    )


def test_recommend_nearest_manhattan():
    spots = [
        Spot(id="A-01", zone="A", r=0, c=1, status="FREE"),
        Spot(id="A-02", zone="A", r=1, c=1, status="FREE"),
    ]
    st = _state_with_spots(spots)
    res = recommend_spot(st, entrance_id="E1", prefer_zone=None)
    assert res.ok
    assert res.spot and res.spot.id == "A-01"


def test_recommend_prefer_zone():
    spots = [
        Spot(id="A-01", zone="A", r=0, c=1, status="FREE"),
        Spot(id="B-01", zone="B", r=1, c=0, status="FREE"),
    ]
    st = _state_with_spots(spots)
    res = recommend_spot(st, entrance_id="E1", prefer_zone="B")
    assert res.ok
    assert res.spot and res.spot.id == "B-01"
