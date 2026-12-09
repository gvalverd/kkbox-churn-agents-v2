"""Prueba de rendimiento local de /predict (latencia p50 y p95) -> reports/perf.json."""

from __future__ import annotations

import argparse
import json
import time

from fastapi.testclient import TestClient

from .api import app
from .settings import path

SAMPLE = {
    "SeniorCitizen": 0, "Partner": "Yes", "Dependents": "No", "tenure": 5, "PhoneService": "Yes",
    "MultipleLines": "No", "InternetService": "Fiber optic", "OnlineSecurity": "No",
    "OnlineBackup": "No", "DeviceProtection": "No", "TechSupport": "No", "StreamingTV": "Yes",
    "StreamingMovies": "Yes", "Contract": "Month-to-month", "PaperlessBilling": "Yes",
    "PaymentMethod": "Electronic check", "MonthlyCharges": 95.5, "TotalCharges": 480.0,
}


def measure(n: int = 300) -> dict:
    client = TestClient(app)
    client.post("/predict", json=SAMPLE)  # calentamiento: carga el modelo
    times = []
    for _ in range(n):
        t0 = time.perf_counter()
        r = client.post("/predict", json=SAMPLE)
        times.append((time.perf_counter() - t0) * 1000)
        r.raise_for_status()
    times.sort()
    return {"requests": n, "p50_ms": round(times[n // 2], 2),
            "p95_ms": round(times[int(n * 0.95) - 1], 2),
            "note": "Medido en proceso con TestClient; no sustituye a una prueba de carga en red."}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/perf.json")
    ap.add_argument("-n", type=int, default=300)
    a = ap.parse_args()
    res = measure(a.n)
    path(a.out).write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(res)


if __name__ == "__main__":
    main()
