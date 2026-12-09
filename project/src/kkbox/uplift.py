"""Qué acción para qué cliente: modelado de uplift con un experimento SIMULADO.

La pregunta ya no es "¿quién se va a ir?" sino "¿a quién le cambia la decisión
lo que hagamos?". Hay cuatro tipos de cliente:

    seguros        se quedan hagas lo que hagas      -> no gastar
    perdidos       se van hagas lo que hagas         -> no gastar
    persuadibles   se quedan si actúas               -> actuar
    perros dormidos se van PORQUE les contactas      -> no tocar

La probabilidad de baja no distingue a un persuadible de un perdido: los dos
tienen probabilidad alta. Para medir el efecto de una acción hace falta un
experimento con asignación ALEATORIA: si el equipo elige a quién llamar, llamará
a los que cree que se van, y el efecto de la llamada se mezcla con la selección.

Este dataset no tiene ninguna acción registrada, así que este módulo SIMULA un
experimento con una "verdad" conocida y comprueba si el método la recupera. Los
efectos simulados son supuestos didácticos, no conocimiento sobre clientes reales.
"""

from __future__ import annotations

import argparse
import json
import math
from statistics import NormalDist

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.pipeline import Pipeline

from .data import clean, load_raw
from .features import preprocessor, split_xy
from .ltv import ltv
from .settings import path, settings
from .train import train

ARMS = ["none", "retention_offer", "priority_service", "care_call"]
SEGMENTS = ["seguro", "perdido", "persuadible", "perro_dormido"]


# ---------------------------------------------------------------- verdad simulada

def simulated_truth(df: pd.DataFrame, p: np.ndarray) -> tuple[pd.DataFrame, np.ndarray]:
    """Efecto VERDADERO (simulado) de cada acción sobre la probabilidad mensual de baja.

    Devuelve una tabla con un efecto por acción (negativo = reduce la baja) y el
    tipo de cliente. Reglas didácticas que dependen de variables observables, para
    que un modelo pueda aprenderlas a partir del experimento.
    """
    n = len(df)
    eff = pd.DataFrame(0.0, index=df.index, columns=ARMS)
    seg = np.full(n, "persuadible", dtype=object)
    long_contract = df["Contract"].isin(["One year", "Two year"]).to_numpy()
    tenure = df["tenure"].to_numpy()

    sure = p < 0.08
    lost = (p >= 0.55) & (tenure <= 3)
    sleeping = ~sure & ~lost & long_contract & (tenure >= 24)
    persuadable = ~sure & ~lost & ~sleeping

    seg[sure], seg[lost], seg[sleeping] = "seguro", "perdido", "perro_dormido"
    # perros dormidos: el contacto activo les empuja a irse; la prioridad es pasiva
    eff.loc[sleeping, "retention_offer"] = 0.04
    eff.loc[sleeping, "care_call"] = 0.03
    # persuadibles: efectos heterogéneos según su situación
    no_support = (df["TechSupport"] == "No").to_numpy()
    family_or_senior = ((df["SeniorCitizen"] == 1) | (df["Dependents"] == "Yes")).to_numpy()
    eff.loc[persuadable, "retention_offer"] = -0.35 * p[persuadable]
    eff.loc[persuadable, "priority_service"] = -np.where(no_support, 0.20, 0.03)[persuadable] \
        * p[persuadable]
    eff.loc[persuadable, "care_call"] = -np.where(family_or_senior, 0.25, 0.08)[persuadable] \
        * p[persuadable]
    return eff, seg


def simulate_experiment(x: pd.DataFrame, p: np.ndarray, eff: pd.DataFrame,
                        seed: int, waves: int, control_share: float) -> pd.DataFrame:
    """Asignación aleatoria de acciones y resultado simulado, en varias campañas."""
    rng = np.random.default_rng(seed)
    rest = (1 - control_share) / (len(ARMS) - 1)
    probs = [control_share] + [rest] * (len(ARMS) - 1)
    rows = []
    for w in range(waves):
        arm = rng.choice(ARMS, size=len(x), p=probs)
        delta = eff.to_numpy()[np.arange(len(x)), [ARMS.index(a) for a in arm]]
        y = rng.random(len(x)) < np.clip(p + delta, 0, 1)
        rows.append(pd.DataFrame({"customer": np.arange(len(x)), "wave": w,
                                  "arm": arm, "kkbox": y.astype(int)}))
    return pd.concat(rows, ignore_index=True)


# ---------------------------------------------------------------- estimación (T-learner)

def t_learner(x: pd.DataFrame, exp: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Un modelo de baja por acción; efecto = baja con acción - baja sin acción.

    Con validación cruzada por cliente (2 particiones): el efecto de un cliente se
    estima con modelos que no le han visto.
    """
    rng = np.random.default_rng(seed)
    fold = rng.integers(0, 2, len(x))
    mu = pd.DataFrame(index=x.index, columns=ARMS, dtype=float)
    for f in (0, 1):
        train_ids = np.where(fold != f)[0]
        pred_ids = np.where(fold == f)[0]
        for arm in ARMS:
            e = exp[(exp["arm"] == arm) & exp["customer"].isin(train_ids)]
            xa = x.iloc[e["customer"].to_numpy()]
            model = Pipeline([("prep", preprocessor(x)),
                              ("m", HistGradientBoostingClassifier(
                                  max_depth=3, learning_rate=0.05, max_iter=200,
                                  random_state=seed))])
            model.fit(xa, e["kkbox"].to_numpy())
            mu.iloc[pred_ids, ARMS.index(arm)] = model.predict_proba(x.iloc[pred_ids])[:, 1]
    tau = mu.sub(mu["none"], axis=0)
    return tau


def segment_learner(df: pd.DataFrame, p: np.ndarray, exp: pd.DataFrame,
                    prior_strength: float = 200.0) -> pd.DataFrame:
    """Efecto por segmento de negocio, con contracción hacia cero.

    Segmentos = cuartil de riesgo × tipo de contrato × soporte técnico × antigüedad ≥ 24.
    En cada segmento: efecto = tasa de baja con la acción - tasa sin acción, multiplicado
    por n / (n + k) para encoger los segmentos con pocos datos. Con experimentos
    pequeños, pocos parámetros estables suelen ganar a un modelo por cliente.
    """
    risk_q = pd.qcut(p, 4, labels=False, duplicates="drop")
    cell = (pd.Series(risk_q, index=df.index).astype(str) + "|" + df["Contract"] + "|"
            + (df["TechSupport"] == "No").astype(str) + "|"
            + (df["tenure"] >= 24).astype(str)).to_numpy()
    e = exp.assign(cell=cell[exp["customer"].to_numpy()])
    rates = e.groupby(["cell", "arm"])["kkbox"].agg(["mean", "count"]).unstack("arm")
    tau = pd.DataFrame(0.0, index=df.index, columns=ARMS)
    for arm in ARMS[1:]:
        diff = rates[("mean", arm)] - rates[("mean", "none")]
        n = 1 / (1 / rates[("count", arm)] + 1 / rates[("count", "none")])
        shrunk = (diff * n / (n + prior_strength)).fillna(0.0)
        tau[arm] = shrunk.reindex(cell).to_numpy()
    return tau


# ---------------------------------------------------------------- decisión

def choose_actions(tau: pd.DataFrame, value: np.ndarray, budget: float | None = None,
                   margin_eur: float = 0.0) -> np.ndarray:
    """Acción que maximiza el valor esperado de cada cliente, con presupuesto opcional.

    beneficio(acción) = -efecto · LTV - coste. Si ninguna acción supera `margin_eur`,
    "none". El margen protege de la "maldición del ganador": con efectos estimados
    con ruido, las acciones que parecen mejores lo parecen en parte por el ruido.
    Con presupuesto, se penaliza el coste con un multiplicador λ (relajación de
    Lagrange) que se ajusta por bisección hasta gastar como mucho el presupuesto:
    así unos clientes "compensan" a otros dentro de la misma cartera.
    """
    costs = np.array([settings()["treatments"][a]["cost_eur"] for a in ARMS])
    gain = -tau.to_numpy() * value[:, None]

    def pick(lam: float) -> np.ndarray:
        net = gain - (1 + lam) * costs[None, :]
        net[:, 1:] -= margin_eur          # la columna 0 es "none"
        return np.argmax(net, axis=1)

    choice = pick(0.0)
    if budget is not None and costs[choice].sum() > budget:
        lo, hi = 0.0, 1000.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if costs[pick(mid)].sum() > budget else (lo, mid)
        choice = pick(hi)
    return np.array(ARMS, dtype=object)[choice]


def policy_value(actions: np.ndarray, eff: pd.DataFrame, value: np.ndarray) -> float:
    """Valor esperado REAL (con los efectos verdaderos simulados) de una asignación."""
    costs = {a: settings()["treatments"][a]["cost_eur"] for a in ARMS}
    idx = [ARMS.index(a) for a in actions]
    true_eff = eff.to_numpy()[np.arange(len(actions)), idx]
    return float((-true_eff * value - np.array([costs[a] for a in actions])).sum())


def ips_value(actions: np.ndarray, exp: pd.DataFrame, value: np.ndarray,
              control_share: float) -> float:
    """Valor de una política estimado SOLO con los datos del experimento (IPS).

    Cada fila del experimento cuenta si la acción que recibió coincide con la que
    la política habría elegido, ponderada por 1 / probabilidad de haberla recibido.
    Es posible porque la asignación fue aleatoria con probabilidades conocidas.
    Se devuelve en euros por campaña, relativo a no hacer nada.
    """
    costs = {a: settings()["treatments"][a]["cost_eur"] for a in ARMS}
    rest = (1 - control_share) / (len(ARMS) - 1)
    prob = {a: (control_share if a == "none" else rest) for a in ARMS}
    cust = exp["customer"].to_numpy()
    arm = exp["arm"].to_numpy()
    reward = -exp["kkbox"].to_numpy() * value[cust] - np.array([costs[a] for a in arm])
    w_pol = (arm == actions[cust]) / np.array([prob[a] for a in arm])
    w_none = (arm == "none") / prob["none"]
    waves = exp["wave"].nunique()
    return float(((w_pol - w_none) * reward).sum() / waves)


def choose_margin(tau: pd.DataFrame, value: np.ndarray, exp: pd.DataFrame,
                  control_share: float, margins: tuple[float, ...] = (0, 1, 2, 5, 10, 20)
                  ) -> tuple[float, dict[str, float]]:
    """Elige el margen de seguridad que más valor da según el experimento (no la verdad)."""
    est = {str(m): ips_value(choose_actions(tau, value, margin_eur=m), exp, value, control_share)
           for m in margins}
    best = max(margins, key=lambda m: est[str(m)])
    return best, {k: round(v, 2) for k, v in est.items()}


# ---------------------------------------------------------------- diseño del experimento

def sample_size_per_arm(base_rate: float, uplift: float, alpha: float, power: float) -> int:
    """Clientes por grupo para detectar una reducción `uplift` de la tasa de baja.

    Prueba de dos proporciones, bilateral:
        n = (z_{1-α/2} + z_{1-β})² · (p1(1-p1) + p2(1-p2)) / (p1 - p2)²
    """
    z = NormalDist().inv_cdf
    p1, p2 = base_rate, base_rate - uplift
    n = (z(1 - alpha / 2) + z(power)) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / uplift**2
    return math.ceil(n)


# ---------------------------------------------------------------- ejecución completa

def run(df: pd.DataFrame) -> dict:
    cfg = settings()
    model, _ = train(df)
    x, y = split_xy(df)
    p = model.predict_proba(x)[:, 1]
    value = ltv(df["MonthlyCharges"].to_numpy(dtype=float), p)
    eff, seg = simulated_truth(df, p)
    sim = cfg["simulation"]
    exp = simulate_experiment(x, p, eff, sim["seed"], sim["waves"],
                              cfg["experiment"]["control_share"])
    share = cfg["experiment"]["control_share"]
    learners = {"t_learner": t_learner(x, exp, sim["seed"]),
                "segmentos": segment_learner(df, p, exp)}
    # Se elige aprendiz y margen con el propio experimento (IPS), nunca con la verdad.
    selection = {}
    for name, t in learners.items():
        m, est = choose_margin(t, value, exp, share)
        selection[name] = {"margin_eur": m, "ips_value_eur": est[str(m)], "by_margin": est}
    learner = max(selection, key=lambda k: selection[k]["ips_value_eur"])
    tau, margin = learners[learner], selection[learner]["margin_eur"]
    ips_by_margin = selection[learner]["by_margin"]
    uplift_actions = choose_actions(tau, value, margin_eur=margin)
    oracle_actions = choose_actions(eff, value)
    n_treated = int((uplift_actions != "none").sum())
    churn_top = np.full(len(x), "none", dtype=object)
    churn_top[np.argsort(-p)[:n_treated]] = "retention_offer"
    policies = {
        "nadie": np.full(len(x), "none", dtype=object),
        "oferta_a_todos": np.full(len(x), "retention_offer", dtype=object),
        "oferta_a_los_de_mas_riesgo": churn_top,
        "uplift_estimado": uplift_actions,
        "oraculo": oracle_actions,
    }
    values = {k: round(policy_value(v, eff, value), 2) for k, v in policies.items()}

    sleeping = seg == "perro_dormido"
    contacted = {k: int(((v == "retention_offer") | (v == "care_call"))[sleeping].sum())
                 for k, v in policies.items()}
    extra = uplift_actions != "none"
    senior = (df["SeniorCitizen"] == 1).to_numpy()
    rate_senior, rate_other = float(extra[senior].mean()), float(extra[~senior].mean())

    e = cfg["experiment"]
    n_arm = sample_size_per_arm(float(y.mean()), e["min_detectable_uplift"],
                                e["alpha"], e["power"])
    return {
        "warning": ("Experimento SIMULADO con efectos supuestos: enseña el método, "
                    "no describe clientes reales."),
        "customers": int(len(x)),
        "segments_true": {s: int((seg == s).sum()) for s in SEGMENTS},
        "ltv_eur": {"mean": round(float(value.mean()), 2),
                    "p10": round(float(np.percentile(value, 10)), 2),
                    "p90": round(float(np.percentile(value, 90)), 2)},
        "experiment_rows": int(len(exp)),
        "policy_value_eur": values,
        "uplift_vs_churn_targeting_eur": round(values["uplift_estimado"]
                                               - values["oferta_a_los_de_mas_riesgo"], 2),
        "uplift_share_of_oracle": round(values["uplift_estimado"] / values["oraculo"], 3),
        "learner_selected": learner,
        "learner_selection_ips": {k: {"margin_eur": v["margin_eur"],
                                      "ips_value_eur": v["ips_value_eur"]}
                                  for k, v in selection.items()},
        "true_value_by_learner_eur": {
            k: round(policy_value(choose_actions(t, value, margin_eur=selection[k]["margin_eur"]),
                                  eff, value), 2) for k, t in learners.items()},
        "safety_margin_eur": margin,
        "ips_value_by_margin_eur": ips_by_margin,
        "actions_uplift": {a: int((uplift_actions == a).sum()) for a in ARMS},
        "sleeping_dogs_contacted": contacted,
        "fairness": {"extra_action_rate_senior": round(rate_senior, 4),
                     "extra_action_rate_non_senior": round(rate_other, 4),
                     "nobody_below_standard_service": True},
        "experiment_design": {"base_churn_rate": round(float(y.mean()), 4),
                              "min_detectable_uplift": e["min_detectable_uplift"],
                              "alpha": e["alpha"], "power": e["power"],
                              "customers_per_arm": n_arm,
                              "arms": len(ARMS), "total_customers": n_arm * len(ARMS)},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/uplift.json")
    a = ap.parse_args()
    df, _ = clean(load_raw())
    res = run(df)
    path(a.out).write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("segments_true", "policy_value_eur",
                                          "sleeping_dogs_contacted", "experiment_design")},
                     indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
