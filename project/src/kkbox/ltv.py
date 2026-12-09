"""Valor del cliente (LTV) a partir de la probabilidad mensual de baja.

Por qué así y no con una curva de supervivencia: el dataset es una foto de los
clientes activos al empezar un mes; quienes se fueron antes no aparecen. Si
leyéramos la antigüedad como supervivencia, solo veríamos a los que sobrevivieron
y el LTV saldría inflado. En cambio, la etiqueta Churn sí mide la baja en un mes,
así que el modelo estima la probabilidad mensual de baja p de cada cliente.

Con retención mensual r = 1 - p constante, descuento mensual d, margen m y
horizonte de H meses:

    LTV = cuota · m · Σ_{t=1..H} (r / (1 + d))^t
"""

from __future__ import annotations

import numpy as np

from .settings import settings


def ltv(monthly_fee: np.ndarray, p_churn_month: np.ndarray) -> np.ndarray:
    v = settings()["value"]
    q = (1 - np.clip(p_churn_month, 0, 1)) / (1 + v["monthly_discount_rate"])
    h = v["horizon_months"]
    # suma geométrica q + q^2 + ... + q^h (q < 1 siempre que d > 0)
    annuity = q * (1 - q**h) / (1 - q)
    return monthly_fee * v["margin"] * annuity
