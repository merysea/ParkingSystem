from __future__ import annotations

import pathlib
import sys


ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from parking_web import create_app  # noqa: E402


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)

