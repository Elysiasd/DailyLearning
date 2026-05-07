from __future__ import annotations

import json
from pathlib import Path
from typing import Any


SEED_PATH = Path(__file__).resolve().parents[1] / "data" / "learning_seed.json"


def load_learning_seed(path: Path | None = None) -> dict[str, Any]:
    seed_path = path or SEED_PATH
    return json.loads(seed_path.read_text(encoding="utf-8"))
