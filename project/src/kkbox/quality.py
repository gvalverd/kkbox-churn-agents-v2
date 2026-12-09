"""Informe de calidad de datos (JSON) para el validador metric_threshold."""

from __future__ import annotations

import argparse
import json

from .data import check_schema, clean, load_raw
from .settings import path, settings


def report() -> dict:
    cfg = settings()
    raw = load_raw()
    df, log = clean(raw)
    target = cfg["target"]
    return {
        "rows": int(len(raw)),
        "expected_rows": cfg["dataset"]["expected_rows"],
        "schema_errors": check_schema(raw),
        "duplicated_ids": int(raw[cfg["id_column"]].duplicated().sum()),
        "max_null_rate_after_cleaning": float(df.isna().mean().max()),
        "target_positive_rate": round(
            float((raw[target["column"]] == target["positive"]).mean()), 4),
        **log,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/data_quality.json")
    a = ap.parse_args()
    res = report()
    out = path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
