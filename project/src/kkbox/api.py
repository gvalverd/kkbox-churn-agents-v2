"""API REST de puntuación (FastAPI). Ejecutar: uvicorn kkbox.api:app --reload"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException

from .schema import Customer, Prediction
from .service import load_model, score

app = FastAPI(title="Churn: riesgo de baja y decisión de contacto", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    try:
        load_model()
    except FileNotFoundError:
        return {"status": "sin_modelo"}
    return {"status": "ok"}


@app.post("/predict", response_model=Prediction)
def predict(customer: Customer) -> Prediction:
    try:
        return score(customer)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
