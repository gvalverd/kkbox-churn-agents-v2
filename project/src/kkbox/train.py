"""Entrenar y comparar modelos con validación cruzada; medir y guardar.

Validación:
  - Validación cruzada estratificada (5 particiones) en entrenamiento para elegir modelo.
  - Conjunto de test apartado desde el principio, usado una sola vez al final.
  - Modelo trivial (DummyClassifier) como referencia: hay que superarlo con margen.
  - Calibración por deciles: si dice 30 %, que se vaya ~30 %.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline

from .data import clean, load_raw
from .decision import customer_value, evaluate_policy
from .features import preprocessor, split_xy
from .settings import model_path, path, settings

CANDIDATES = {
    "dummy": DummyClassifier(strategy="prior"),
    "logistic": LogisticRegression(max_iter=2000, C=0.5),
    "hist_gb": HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05,
                                              max_iter=300, random_state=0),
}


def calibration_by_decile(y: np.ndarray, p: np.ndarray) -> tuple[list[dict], float]:
    bins = pd.qcut(p, 10, labels=False, duplicates="drop")
    rows = []
    for b in sorted(set(bins)):
        m = bins == b
        rows.append({"decile": int(b), "predicted": round(float(p[m].mean()), 4),
                     "observed": round(float(y[m].mean()), 4), "n": int(m.sum())})
    gap = max(abs(r["predicted"] - r["observed"]) for r in rows)
    return rows, round(float(gap), 4)


def train(df: pd.DataFrame) -> tuple[Pipeline, dict]:
    cfg = settings()["split"]
    x, y = split_xy(df)
    x_tr, x_te, y_tr, y_te = train_test_split(
        x, y, test_size=cfg["test_size"], stratify=y, random_state=cfg["random_state"])
    cv = StratifiedKFold(cfg["cv_folds"], shuffle=True, random_state=cfg["random_state"])
    results = {}
    for name, est in CANDIDATES.items():
        pipe = Pipeline([("prep", preprocessor(x_tr)), ("model", clone(est))])
        scores = cross_val_score(pipe, x_tr, y_tr, cv=cv, scoring="roc_auc")
        results[name] = {"cv_roc_auc_mean": round(float(scores.mean()), 4),
                         "cv_roc_auc_std": round(float(scores.std()), 4)}
    best_name = max((n for n in results if n != "dummy"),
                    key=lambda n: results[n]["cv_roc_auc_mean"])
    best = Pipeline([("prep", preprocessor(x_tr)), ("model", clone(CANDIDATES[best_name]))])
    best.fit(x_tr, y_tr)
    p = best.predict_proba(x_te)[:, 1]
    yv = y_te.to_numpy()
    table, gap = calibration_by_decile(yv, p)
    value = customer_value(df.loc[x_te.index])
    metrics = {
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "rows_train": int(len(x_tr)), "rows_test": int(len(x_te)),
        "features": list(x.columns),
        "candidates": results,
        "best": {"name": best_name, **results[best_name],
                 "test_roc_auc": round(float(roc_auc_score(yv, p)), 4),
                 "test_pr_auc": round(float(average_precision_score(yv, p)), 4),
                 "test_brier": round(float(brier_score_loss(yv, p)), 4)},
        "lift_over_dummy_roc_auc": round(results[best_name]["cv_roc_auc_mean"]
                                         - results["dummy"]["cv_roc_auc_mean"], 4),
        "calibration_by_decile": table,
        "calibration_max_gap": gap,
        "decision": evaluate_policy(p, yv, value),
    }
    return best, metrics


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/metrics.json")
    a = ap.parse_args()
    df, _ = clean(load_raw())
    model, metrics = train(df)
    mp = model_path()
    mp.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, mp)
    out = path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    b, saving = metrics["best"], metrics["decision"]["saving_vs_best_naive"]
    print(f"mejor: {b['name']} | CV ROC-AUC {b['cv_roc_auc_mean']} ± {b['cv_roc_auc_std']} | "
          f"test ROC-AUC {b['test_roc_auc']} | ahorro {saving} €")


if __name__ == "__main__":
    main()
