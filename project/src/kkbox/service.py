"""Lógica de puntuación compartida por la API y el servidor MCP."""

from __future__ import annotations

from functools import lru_cache

import joblib
import numpy as np
import pandas as pd
from sklearn.pipeline import Pipeline

from .decision import should_contact
from .schema import Customer, Prediction
from .settings import model_path, settings


@lru_cache
def load_model() -> Pipeline:
    mp = model_path()
    if not mp.exists():
        raise FileNotFoundError(f"No hay modelo en {mp}. Ejecuta: python -m kkbox.train")
    return joblib.load(mp)


def score(customer: Customer) -> Prediction:
    model = load_model()
    row = pd.DataFrame([customer.model_dump()])
    p = float(model.predict_proba(row)[:, 1][0])
    d = settings()["decision"]
    value = np.array([customer.MonthlyCharges * d["value_months"]])
    contact = bool(should_contact(np.array([p]), value)[0])
    saving = p * d["retention_success_rate"] * value[0] - d["contact_cost_eur"]
    return Prediction(churn_probability=round(p, 4), contact=contact,
                      expected_saving_eur=round(float(saving), 2),
                      model_version=model_path().stem)
