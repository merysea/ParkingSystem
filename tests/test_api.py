from pathlib import Path

import pytest

from parking_web import create_app
from parking_web.config import Config


@pytest.fixture()
def client(tmp_path: Path):
    data_path = tmp_path / "parking_state.json"
    cfg = Config(
        data_path=data_path,
        default_rows=3,
        default_cols=3,
        poll_seconds=1,
        default_entrances=[{"id": "E1", "r": 0, "c": 0}],
    )
    app = create_app(cfg)
    app.config.update(TESTING=True)
    return app.test_client()


def test_entry_and_exit_flow(client):
    r = client.post("/api/entry", json={"plate": "粤B12345"})
    data = r.get_json()
    assert data["ok"] is True
    spot_id = data["data"]["spot"]["id"]
    assert spot_id

    r2 = client.post("/api/entry", json={"plate": "粤B12345"})
    data2 = r2.get_json()
    assert data2["ok"] is False
    assert data2["error"]["code"] == "ALREADY_IN"

    r3 = client.post("/api/exit", json={"plate": "粤B12345"})
    data3 = r3.get_json()
    assert data3["ok"] is True
    assert data3["data"]["spot_id"] == spot_id

    r4 = client.get("/api/history", query_string={"plate": "粤B12345"})
    data4 = r4.get_json()
    assert data4["ok"] is True
    assert data4["data"]["summary"]["count"] == 1
    assert len(data4["data"]["sessions"]) == 1
    assert data4["data"]["summary"]["total_minutes"] >= 1


def test_spots_endpoint(client):
    r = client.get("/api/spots")
    data = r.get_json()
    assert data["ok"] is True
    assert "spots" in data["data"]
