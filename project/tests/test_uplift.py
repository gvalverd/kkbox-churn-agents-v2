"""HU-07: valor del cliente y acciones por cliente. Filtro: -k uplift."""

import numpy as np
import pandas as pd

from kkbox.ltv import ltv
from kkbox.uplift import (
    ARMS,
    choose_actions,
    ips_value,
    sample_size_per_arm,
    segment_learner,
    simulate_experiment,
    simulated_truth,
)


def test_uplift_ltv_decreases_with_churn_probability():
    fee = np.array([50.0, 50.0])
    low, high = ltv(fee, np.array([0.02, 0.40]))
    assert low > high > 0


def test_uplift_sample_size_matches_formula():
    # p1=0.265, p2=0.235, alpha 0.05, potencia 0.8 -> unos 3.270 por grupo
    assert 3200 <= sample_size_per_arm(0.2654, 0.03, 0.05, 0.80) <= 3350


def test_uplift_no_action_when_cost_exceeds_gain():
    tau = pd.DataFrame({"none": [0.0], "retention_offer": [-0.01],
                        "priority_service": [0.0], "care_call": [0.0]})
    assert choose_actions(tau, np.array([100.0]))[0] == "none"     # 1 € de ganancia < 10 € de coste


def test_uplift_sleeping_dog_is_never_contacted_with_true_effects(raw_df):
    from kkbox.data import clean

    df, _ = clean(raw_df)
    p = np.full(len(df), 0.3)
    eff, seg = simulated_truth(df, p)
    actions = choose_actions(eff, np.full(len(df), 500.0))
    dogs = seg == "perro_dormido"
    assert not np.isin(actions[dogs], ["retention_offer", "care_call"]).any()


def test_uplift_budget_is_respected():
    rng = np.random.default_rng(0)
    tau = pd.DataFrame(-rng.random((200, 4)) * 0.2, columns=ARMS)
    tau["none"] = 0.0
    actions = choose_actions(tau, np.full(200, 300.0), budget=300.0)
    costs = {"none": 0, "retention_offer": 10, "priority_service": 1, "care_call": 5}
    assert sum(costs[a] for a in actions) <= 300.0


def test_uplift_ips_of_doing_nothing_is_zero(raw_df):
    from kkbox.data import clean
    from kkbox.features import split_xy

    df, _ = clean(raw_df)
    x, _ = split_xy(df)
    p = np.full(len(df), 0.3)
    eff, _ = simulated_truth(df, p)
    exp = simulate_experiment(x, p, eff, seed=1, waves=1, control_share=0.25)
    none = np.full(len(df), "none", dtype=object)
    assert ips_value(none, exp, np.full(len(df), 100.0), 0.25) == 0.0


def test_uplift_segment_learner_finds_nothing_when_there_is_no_effect(raw_df):
    from kkbox.data import clean
    from kkbox.features import split_xy

    df, _ = clean(raw_df)
    x, _ = split_xy(df)
    p = np.full(len(df), 0.3)
    zero = pd.DataFrame(0.0, index=df.index, columns=ARMS)
    exp = simulate_experiment(x, p, zero, seed=2, waves=3, control_share=0.25)
    tau = segment_learner(df, p + np.linspace(0, 0.01, len(df)), exp)
    assert tau.abs().to_numpy().max() < 0.1
