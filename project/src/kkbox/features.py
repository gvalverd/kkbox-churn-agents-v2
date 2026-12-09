"""Matriz de variables. Regla de cumplimiento: ni identificadores ni atributos sensibles."""

from __future__ import annotations

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .settings import settings


def split_xy(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    cfg = settings()
    tgt = cfg["target"]
    y = (df[tgt["column"]] == tgt["positive"]).astype(int)
    drop = [cfg["id_column"], tgt["column"], *cfg["sensitive_features"]]
    x = df.drop(columns=[c for c in drop if c in df.columns])
    return x, y


def feature_columns(x: pd.DataFrame) -> tuple[list[str], list[str]]:
    numeric = [c for c in x.columns if pd.api.types.is_numeric_dtype(x[c])]
    categorical = [c for c in x.columns if c not in numeric]
    return numeric, categorical


def preprocessor(x: pd.DataFrame) -> ColumnTransformer:
    numeric, categorical = feature_columns(x)
    return ColumnTransformer(
        [
            ("num", StandardScaler(), numeric),
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
        ]
    )
