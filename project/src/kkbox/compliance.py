"""Comprobación de cumplimiento del modelo entrenado -> reports/compliance.json.

Mira las variables que de verdad usa el modelo guardado (no lo que dice el código):
ninguna puede ser un identificador ni un atributo sensible declarado.
"""

from __future__ import annotations

import argparse
import json

from .service import load_model
from .settings import path, settings


def check() -> dict:
    cfg = settings()
    model = load_model()
    used = list(model.named_steps["prep"].feature_names_in_)
    forbidden = set(cfg["sensitive_features"]) | {cfg["id_column"], cfg["target"]["column"]}
    hits = sorted(forbidden & set(used))
    return {"features_used": used, "forbidden": sorted(forbidden),
            "sensitive_features_in_model": len(hits), "violations": hits}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/compliance.json")
    a = ap.parse_args()
    res = check()
    path(a.out).write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"variables prohibidas en el modelo: {res['sensitive_features_in_model']}")


if __name__ == "__main__":
    main()
