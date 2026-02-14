from __future__ import annotations

import json
import os
from pathlib import Path
import threading
from typing import Callable, TypeVar

from ..models import ParkingState, SCHEMA_VERSION, now_iso
from ..services.seed import build_default_state

T = TypeVar("T")


class JsonStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()

    def ensure_initialized(self, rows: int, cols: int, entrances: list[dict]) -> None:
        if self.path.exists():
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        state = build_default_state(rows, cols, entrances)
        self.save_state(state)

    def load_state(self) -> ParkingState:
        with self._lock:
            if not self.path.exists():
                raise FileNotFoundError(str(self.path))
            data = json.loads(self.path.read_text(encoding="utf-8"))
            state = ParkingState.from_dict(data)
            if state.meta.get("schema_version") != SCHEMA_VERSION:
                state.meta["schema_version"] = SCHEMA_VERSION
            return state

    def save_state(self, state: ParkingState) -> None:
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            state.meta["updated_at"] = now_iso()
            tmp_path = self.path.with_suffix(self.path.suffix + ".tmp")
            tmp_path.write_text(
                json.dumps(state.to_dict(), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            os.replace(tmp_path, self.path)

    def update(self, fn: Callable[[ParkingState], T]) -> T:
        with self._lock:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            state = ParkingState.from_dict(data)
            result = fn(state)
            state.meta["updated_at"] = now_iso()
            tmp_path = self.path.with_suffix(self.path.suffix + ".tmp")
            tmp_path.write_text(
                json.dumps(state.to_dict(), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            os.replace(tmp_path, self.path)
            return result

