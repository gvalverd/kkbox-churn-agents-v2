"""Datos SINTÉTICOS con el mismo esquema que el dataset real.

Los tests no dependen de descargar datos: generan clientes falsos con las mismas
columnas y categorías, entrenan un modelo pequeño y lo usan. Así la CI es rápida,
reproducible y no redistribuye datos de terceros.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from kkbox import service

CATS = {
    "gender": ["Female", "Male"], "Partner": ["Yes", "No"], "Dependents": ["Yes", "No"],
    "PhoneService": ["Yes", "No"], "MultipleLines": ["Yes", "No", "No phone service"],
    "InternetService": ["DSL", "Fiber optic", "No"],
    "OnlineSecurity": ["Yes", "No", "No internet service"],
    "OnlineBackup": ["Yes", "No", "No internet service"],
    "DeviceProtection": ["Yes", "No", "No internet service"],
    "TechSupport": ["Yes", "No", "No internet service"],
    "StreamingTV": ["Yes", "No", "No internet service"],
    "StreamingMovies": ["Yes", "No", "No internet service"],
    "Contract": ["Month-to-month", "One year", "Two year"], "PaperlessBilling": ["Yes", "No"],
    "PaymentMethod": ["Electronic check", "Mailed check", "Bank transfer (automatic)",
                      "Credit card (automatic)"],
}


def synthetic(n: int = 600, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({c: rng.choice(v, n) for c, v in CATS.items()})
    df.insert(0, "customerID", [f"{i:04d}-SYNTH" for i in range(n)])
    df["SeniorCitizen"] = rng.integers(0, 2, n)
    df["tenure"] = rng.integers(0, 72, n)
    df["MonthlyCharges"] = rng.uniform(18, 120, n).round(2)
    total = (df["tenure"] * df["MonthlyCharges"]).round(2).astype(str)
    total[df["tenure"] == 0] = " "          # igual que en los datos reales
    df["TotalCharges"] = total
    logit = -1 + 1.5 * (df["Contract"] == "Month-to-month") - 0.04 * df["tenure"]
    df["Churn"] = np.where(rng.random(n) < 1 / (1 + np.exp(-logit)), "Yes", "No")
    cols = ["customerID", "gender", "SeniorCitizen", "Partner", "Dependents", "tenure",
            "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity", "OnlineBackup",
            "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies", "Contract",
            "PaperlessBilling", "PaymentMethod", "MonthlyCharges", "TotalCharges", "Churn"]
    return df[cols]


@pytest.fixture(scope="session")
def raw_df() -> pd.DataFrame:
    return synthetic()


@pytest.fixture(scope="session")
def trained(raw_df, tmp_path_factory):
    import joblib

    from kkbox.data import clean
    from kkbox.train import train

    df, _ = clean(raw_df)
    model, metrics = train(df)
    path = tmp_path_factory.mktemp("model") / "model-test.joblib"
    joblib.dump(model, path)
    mp = pytest.MonkeyPatch()
    mp.setenv("KKBOX_MODEL_PATH", str(path))
    service.load_model.cache_clear()
    yield model, metrics
    mp.undo()
    service.load_model.cache_clear()


@pytest.fixture
def client(trained):
    from fastapi.testclient import TestClient

    from kkbox.api import app

    return TestClient(app)


@pytest.fixture
def customer() -> dict:
    from kkbox.perf import SAMPLE

    return dict(SAMPLE)
