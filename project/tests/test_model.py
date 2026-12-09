"""HU-02 y HU-03: modelo y decisión. Filtros: -k pipeline."""

import numpy as np

from kkbox.decision import evaluate_policy, realised_cost, should_contact
from kkbox.features import split_xy


def test_pipeline_excludes_id_target_and_sensitive(raw_df):
    x, y = split_xy(raw_df)
    assert {"customerID", "Churn", "gender"}.isdisjoint(x.columns)
    assert set(y.unique()) <= {0, 1}


def test_pipeline_beats_dummy_on_synthetic(trained):
    _, m = trained
    assert m["best"]["cv_roc_auc_mean"] > m["candidates"]["dummy"]["cv_roc_auc_mean"] + 0.1


def test_pipeline_metrics_have_required_keys(trained):
    _, m = trained
    for key in ("candidates", "best", "calibration_by_decile", "calibration_max_gap", "decision"):
        assert key in m


def test_pipeline_decision_rule_is_cost_based():
    p = np.array([0.05, 0.9])
    value = np.array([1000.0, 1000.0])
    # 0.05*0.3*1000=15 > 10 -> contactar; 0.9*0.3*1000=270 > 10 -> contactar
    assert should_contact(p, value).tolist() == [True, True]
    cheap = np.array([20.0, 20.0])
    # 0.9*0.3*20=5.4 < 10 -> no compensa contactar a clientes de poco valor
    assert should_contact(p, cheap).tolist() == [False, False]


def test_pipeline_policy_never_worse_than_naive_when_perfect():
    y = np.array([1, 0, 1, 0])
    value = np.array([500.0, 500.0, 500.0, 500.0])
    res = evaluate_policy(y.astype(float), y, value)
    assert res["saving_vs_best_naive"] >= 0
    assert realised_cost(np.zeros(4, bool), y, value) == 1000.0


def test_pipeline_sensitivity_model_matters_more_when_contact_is_expensive():
    from kkbox.decision import sensitivity

    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 2000)
    p = np.clip(y * 0.6 + rng.random(2000) * 0.4, 0, 1)   # modelo informativo
    value = np.full(2000, 600.0)
    rows = sensitivity(p, y, value, [5, 80], [0.3])
    cheap, expensive = rows
    assert expensive["contact_rate"] < cheap["contact_rate"]
    assert expensive["saving_vs_best_naive_eur"] > cheap["saving_vs_best_naive_eur"]
