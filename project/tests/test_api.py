"""HU-04: contrato de la API REST. Filtro: -k contract."""

import pytest


def test_contract_predict_returns_valid_prediction(client, customer):
    r = client.post("/predict", json=customer)
    assert r.status_code == 200
    body = r.json()
    assert 0 <= body["churn_probability"] <= 1
    assert isinstance(body["contact"], bool)
    assert set(body) == {"churn_probability", "contact", "expected_saving_eur", "model_version"}


def test_contract_health(client):
    assert client.get("/health").json()["status"] == "ok"


@pytest.mark.parametrize("field,value", [
    ("tenure", -1), ("tenure", 500), ("MonthlyCharges", -5),
    ("Contract", "Forever"), ("SeniorCitizen", 2),
])
def test_contract_rejects_out_of_range(client, customer, field, value):
    customer[field] = value
    assert client.post("/predict", json=customer).status_code == 422
