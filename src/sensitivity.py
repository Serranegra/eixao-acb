"""Sensibilidade global (Spearman, PRCC) e valores de equilíbrio dos parâmetros."""
import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, rankdata

from config import CONSTANTS, out_path


def _prcc(X_ranks: np.ndarray, y_ranks: np.ndarray) -> np.ndarray:
    """Coeficiente de correlação parcial de postos (PRCC) de cada coluna com y."""
    n, k = X_ranks.shape
    out = np.empty(k)
    for j in range(k):
        others = np.column_stack([np.ones(n), np.delete(X_ranks, j, axis=1)])
        bx, *_ = np.linalg.lstsq(others, X_ranks[:, j], rcond=None)
        by, *_ = np.linalg.lstsq(others, y_ranks, rcond=None)
        rx = X_ranks[:, j] - others @ bx
        ry = y_ranks - others @ by
        out[j] = np.corrcoef(rx, ry)[0, 1]
    return out


SENS_LABELS = {
    "V_Sul": "Volume Eixão Sul (V_Sul)",
    "V_Norte": "Volume Eixão Norte (V_Norte)",
    "kappa": "Cobertura longitudinal (κ)",
    "eta": "Taxa de ocupação (η)",
    "v1": "Velocidade base 80 km/h (v₁)",
    "v2": "Velocidade nova 60 km/h (v₂)",
    "M1_tot": "Óbitos base (M₁)",
    "S1_tot": "Feridos base (S₁)",
    "gamma": "Elasticidade óbitos (γ)",
    "gamma_S": "Elasticidade feridos (γ_S)",
    "VOT": "Valor do Tempo (VOT)",
    "C_S": "Custo tangível ferido (C_S)",
}


def compute_sensitivity_table(res: dict) -> pd.DataFrame:
    """Gera a tabela de sensibilidade (Spearman ρ e contribuição para a variância ρ²)."""
    rows = []
    vsl = res["base"]["VEV"]
    for var, label in SENS_LABELS.items():
        rho, _ = spearmanr(res["samples"][var], vsl)
        rows.append({
            "Parâmetro": label,
            "Spearman (ρ)": rho,
            "ρ²": rho ** 2,
            "Efeito no VEV*": "Encarece (+)" if rho > 0 else "Barateia (−)",
        })

    df_sens = pd.DataFrame(rows)
    df_sens["Contrib. Variância (%)"] = 100.0 * df_sens["ρ²"] / df_sens["ρ²"].sum()
    df_sens = (
        df_sens.sort_values("ρ²", ascending=False)
        .reset_index(drop=True)
    )

    print("\n" + "=" * 90)
    print("ANÁLISE DE SENSIBILIDADE — CORRELAÇÃO DE SPEARMAN COM VEV*")
    print("=" * 90)
    print(df_sens.to_string(index=False, float_format=lambda x: f"{x:,.3f}"))
    print(f"\nSoma de ρ² = {df_sens['ρ²'].sum():.4f}")

    # Diagnóstico (apenas console): como v1 e v2 são correlacionados, o ρ bruto de
    # cada um mistura o efeito do outro. O PRCC isola o efeito próprio.
    names = list(SENS_LABELS.keys())
    X_ranks = np.column_stack([rankdata(res["samples"][v]) for v in names])
    prcc = _prcc(X_ranks, rankdata(vsl))
    rho_dv, _ = spearmanr(res["samples"]["dv"], vsl)
    print("\n[Diagnóstico] PRCC (efeito próprio, controlando os demais):")
    for j, v in enumerate(names):
        print(f"  {SENS_LABELS[v]:<36s} PRCC = {prcc[j]:+.3f}")
    print(f"  Spearman da redução Δv = v1 − v2 com VEV*: {rho_dv:+.3f}")

    df_sens.to_csv(out_path("tables", "acb_eixao_sensibilidade.csv"), index=False, decimal=",", sep=";")
    return df_sens


def export_equilibrio(res: dict, path_csv: str = None, path_json: str = None) -> pd.DataFrame:
    """Valor de equilíbrio de cada parâmetro (VEV* = VEV_DF), com os demais fixos nas medianas simuladas."""
    from scipy.optimize import brentq
    path_csv = path_csv or out_path("tables", "acb_eixao_equilibrio.csv")
    path_json = path_json or out_path("json", "equilibrio.json")
    s = res["samples"]; C = CONSTANTS; vev = res["vev_df_2026"] / 1e6
    med = {k: float(np.median(v)) for k, v in s.items()}

    def vev_star(**o):
        p = {**med, **o}
        vkt = C["D_eq"] * p["kappa"] * (p["V_Sul"] * C["L_S"] + p["V_Norte"] * C["L_N"]) * p["phi"]
        dC = vkt * p["eta"] * (1.0 / p["v2"] - 1.0 / p["v1"]) * p["VOT"]
        dM = p["M1_tot"] * p["phi"] * (1.0 - (p["v2"] / p["v1"]) ** p["gamma"])
        dS = p["S1_tot"] * p["phi"] * (1.0 - (p["v2"] / p["v1"]) ** p["gamma_S"])
        return (dC - dS * p["C_S"]) / dM / 1e6

    linhas = []
    specs = [("M1_tot", "Óbitos de base (M1,tot)", med["M1_tot"], 200.0),
             ("VOT", "Valor do Tempo (VOT)", 0.01, med["VOT"]),
             ("kappa", "Cobertura longitudinal (κ)", 1e-4, med["kappa"]),
             ("eta", "Taxa de ocupação (η)", 1e-4, med["eta"]),
             ("C_S", "Custo por ferido (CS)", med["C_S"], 1e9),
             ("gamma", "Elasticidade de óbitos (γM)", med["gamma"], 500.0),
             ("v2", "Velocidade com limite de 60 km/h (v2)", med["v2"], med["v1"] - 1e-6)]
    for k, nome, lo, hi in specs:
        f = lambda z: vev_star(**{k: z}) - vev
        if f(lo) * f(hi) < 0:
            x = brentq(f, lo, hi); var = 100.0 * (x / med[k] - 1.0); limite = None
        else:
            x = None; var = None; limite = vev_star(**{k: hi})
        linhas.append({"chave": k, "Parâmetro": nome, "Valor central (mediana)": med[k],
                       "Valor de equilíbrio": x, "Variação (%)": var, "VEV* no limite (R$ mi)": limite})
    df = pd.DataFrame(linhas)
    df.to_csv(path_csv, sep=";", decimal=",", index=False, encoding="utf-8-sig")
    with open(path_json, "w") as f:
        json.dump({"vev_medianas": vev_star(), "vev_df": vev, "linhas": linhas}, f, ensure_ascii=False, indent=1)
    print("\nPONTO DE EQUILÍBRIO (demais parâmetros nas medianas; VEV* =", round(vev_star(), 2), ")")
    print(df.to_string(index=False))
    return df
