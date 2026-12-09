"""Ingesta y limpieza. Tareas empaquetadas: no necesitan IA."""

from __future__ import annotations

import argparse
import urllib.request
from pathlib import Path

import pandas as pd

from .settings import path, settings

EXPECTED_COLUMNS: list[str] = settings()["columns"]


def download(dest: Path | None = None) -> Path:
    cfg = settings()["dataset"]
    dest = dest or path(cfg["local_path"])
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = cfg["url"]
    if not url.startswith("https://"):
        raise ValueError("Solo se descargan datos por HTTPS")
    urllib.request.urlretrieve(url, dest)  # noqa: S310  (URL fija de la configuración, HTTPS)
    return dest


def load_raw(file: Path | None = None) -> pd.DataFrame:
    file = file or path(settings()["dataset"]["local_path"])
    return pd.read_csv(file, dtype={"customerID": str})


def check_schema(df: pd.DataFrame) -> list[str]:
    """Errores de esquema: columnas que faltan o sobran y tipos básicos."""
    errors = []
    missing = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    extra = [c for c in df.columns if c not in EXPECTED_COLUMNS]
    if missing:
        errors.append(f"faltan columnas: {missing}")
    if extra:
        errors.append(f"columnas inesperadas: {extra}")
    for col in settings().get("numeric_columns", []):
        if col in df and not pd.api.types.is_numeric_dtype(df[col]):
            errors.append(f"{col} debería ser numérica")
    target = settings()["target"]
    allowed = set(target.get("values", [target["positive"], "No"]))
    if target["column"] in df and not set(df[target["column"]].unique()) <= allowed:
        errors.append(f"la variable objetivo tiene valores fuera de {sorted(allowed)}")
    return errors


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Convierte a número las columnas que llegan como texto y rellena los huecos.

    TotalCharges viene en blanco para clientes con antigüedad 0 (aún no han pagado):
    se rellena con 0, que es su valor real, no con la media.
    """
    out = df.copy()
    log: dict[str, int] = {}
    for col in settings()["numeric_coerce"]:
        num = pd.to_numeric(out[col].astype(str).str.strip().replace("", None), errors="coerce")
        log[f"{col}_coerced_nulls"] = int(num.isna().sum())
        out[col] = num.fillna(0.0)
    return out, log


def main() -> None:
    ap = argparse.ArgumentParser(description="Descarga y comprueba el dataset")
    ap.parse_args()
    f = download()
    df = load_raw(f)
    errs = check_schema(df)
    print(f"{len(df)} filas, {df.shape[1]} columnas en {f}")
    if errs:
        raise SystemExit("Esquema no válido: " + "; ".join(errs))


if __name__ == "__main__":
    main()
