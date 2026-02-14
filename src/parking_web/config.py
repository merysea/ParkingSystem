from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path


@dataclass(frozen=True)
class Config:
    data_path: Path
    default_rows: int = 10
    default_cols: int = 10
    poll_seconds: int = 2
    default_entrances: list[dict] = field(default_factory=lambda: [{"id": "E1", "r": 0, "c": 0}])

    @staticmethod
    def from_env() -> "Config":
        data_path = Path(os.environ.get("PARKING_DATA_PATH", "data/parking_state.json"))
        rows = int(os.environ.get("PARKING_ROWS", "10"))
        cols = int(os.environ.get("PARKING_COLS", "10"))
        poll_seconds = int(os.environ.get("PARKING_POLL_SECONDS", "2"))

        entrances_raw = os.environ.get("PARKING_ENTRANCES")
        if entrances_raw:
            entrances = json.loads(entrances_raw)
        else:
            entrances = [{"id": "E1", "r": 0, "c": 0}]

        return Config(
            data_path=data_path,
            default_rows=rows,
            default_cols=cols,
            poll_seconds=poll_seconds,
            default_entrances=entrances,
        )
