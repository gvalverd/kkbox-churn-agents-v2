"""Lectura de project.yaml y rutas del proyecto."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

PROJECT_DIR = Path(__file__).resolve().parents[2]


@lru_cache
def settings() -> dict[str, Any]:
    path = Path(os.environ.get("KKBOX_PROJECT_YAML", PROJECT_DIR / "project.yaml"))
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def path(rel: str) -> Path:
    return PROJECT_DIR / rel


def model_path() -> Path:
    return Path(os.environ.get("KKBOX_MODEL_PATH", PROJECT_DIR / "artifacts" / "model.joblib"))
