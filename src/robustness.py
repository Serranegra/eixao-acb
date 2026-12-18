"""Robustez às hipóteses de dependência entre parâmetros (Tabelas 5 e 6)."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import (N_SIM, SEED, MONETARY_RAW, CORRELACOES_SPEARMAN, CORRELACOES_EXPLORATORIAS,
                    RHO_V1V2_GRID, RHO_EXTREMO)
from model import run_simulation
from tables import export_abnt_latex, _escape_latex_text
from plots import _setup_abnt_plot_style, _fmt_br, _num_br


def _linha_indicadores(res: dict, cenario: str) -> dict:
    vev = res["vev_df_2026"]
    r = res["cenarios"][cenario]
    vsl = r["VEV"] / 1e6
    return {
        "VEV* Mediana (R$ mi)": np.median(vsl),
        "VEV* P5 (R$ mi)": np.percentile(vsl, 5),
        "VEV* P95 (R$ mi)": np.percentile(vsl, 95),
        "VPL Mediano 20a (R$ mi)": np.median(r["VPL"] / 1e6),
        "RBC Mediana": np.median(r["RBC"]),
        "P(VEV* <= VEV_DF) (%)": 100.0 * np.mean(r["VEV"] <= vev),
    }


def robustez_rho_v1v2(factors: dict, outdir: str) -> pd.DataFrame:
    """Tabela (cenários Base, A e B) e figura para ρ_S(v1, v2) em RHO_V1V2_GRID."""
    rows, base_rows = [], []
    for rho in RHO_V1V2_GRID:
        res = run_simulation(factors, n_sim=N_SIM, seed=SEED,
                             corr_spearman={("v1", "v2"): rho})
        dv = res["samples"]["dv"]
        for cen in res["cenarios"]:
            rows.append({"ρ(v1, v2)": rho, "Cenário": cen, **_linha_indicadores(res, cen)})
        base_rows.append({"rho": rho, "dv_p5": np.percentile(dv, 5),
                          "dv_p95": np.percentile(dv, 95),
                          "vpl_p5": np.percentile(res["base"]["VPL"] / 1e6, 5),
                          "vpl_p95": np.percentile(res["base"]["VPL"] / 1e6, 95)})
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(outdir, "robustez_rho_v1v2.csv"),
              index=False, decimal=",", sep=";", encoding="utf-8-sig")

    df_tex = df.copy()
    df_tex.insert(0, "ρ(v₁, v₂) / Cenário",
                  df_tex["ρ(v1, v2)"].map(lambda x: _num_br(x, 2)) + " — " + df_tex["Cenário"])
    df_tex = df_tex.drop(columns=["ρ(v1, v2)", "Cenário"])
    export_abnt_latex(
        df=df_tex,
        filepath=os.path.join(outdir, "tabela_robustez_rho_v1v2.tex"),
        caption="Robustez dos resultados à correlação entre as velocidades $v_1$ e $v_2$",
        label="tab:robustez_rho_v1v2",
        source="Elaboração própria com base nos resultados da simulação de Monte Carlo",
        note=(r"Correlação de postos de Spearman imposta por cópula gaussiana, com marginais "
              r"Beta-PERT inalteradas e os mesmos números aleatórios em todas as linhas. "
              r"$\rho = 0$ reproduz a amostragem independente; o modelo base adota $\rho = 0,7$."),
        col_align="lrrrrrr",
        default_decimals=2,
    )
    print("\n" + "=" * 90)
    print("ROBUSTEZ — CORRELAÇÃO ENTRE v1 E v2")
    print("=" * 90)
    print(df.to_string(index=False, float_format=lambda x: f"{x:,.2f}"))
    print("\nRedução Δv (P5–P95) e VPL base (P5–P95) por ρ:")
    for r in base_rows:
        print(f"  ρ = {r['rho']:.2f}: Δv {r['dv_p5']:.1f}–{r['dv_p95']:.1f} km/h | "
              f"VPL {r['vpl_p5']:.1f} a {r['vpl_p95']:.1f} R$ mi")

    # Figura: VEV* (mediana e P5–P95) por ρ, nos três cenários
    _setup_abnt_plot_style(10.5)
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    cores = ["#1b4f72", "#7d3c98", "#b9770e", "#117a65"]
    vev_mi = MONETARY_RAW["VEV_DF_jan2022"] * factors["fator_jan2022"] / 1e6
    for cor, cen in zip(cores, df["Cenário"].unique()):
        d = df[df["Cenário"] == cen]
        x = d["ρ(v1, v2)"].values
        ax.fill_between(x, d["VEV* P5 (R$ mi)"], d["VEV* P95 (R$ mi)"], color=cor, alpha=0.13)
        ax.plot(x, d["VEV* Mediana (R$ mi)"], color=cor, linewidth=2.2, marker="o",
                label=f"{cen} (mediana e P5–P95)")
    ax.axhline(vev_mi, color="#c0392b", linestyle="--", linewidth=2,
               label=f"VEV Oficial GDF: R$ {_num_br(vev_mi, 2)} mi")
    ax.axvline(CORRELACOES_SPEARMAN[("v1", "v2")], color="grey", linestyle=":",
               linewidth=1.3, label="Valor adotado (ρ = 0,7)")
    ax.set_xlabel("Correlação de Spearman entre v₁ e v₂")
    ax.set_ylabel("VEV* de Equilíbrio (R$ milhões / vida salva)")
    ax.xaxis.set_major_formatter(_fmt_br(2))
    ax.yaxis.set_major_formatter(_fmt_br(0))
    ax.set_xticks(RHO_V1V2_GRID)
    ax.set_ylim(0, None)
    ax.legend(loc="lower left", frameon=True, fontsize=8.5)
    ax.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(os.path.join(outdir, "09_robustez_rho_v1v2.png"), dpi=300, bbox_inches="tight")
    plt.close()
    return df


def robustez_independencia(factors: dict, outdir: str) -> pd.DataFrame:
    """
    Testa as correlações exploratórias (que NÃO entram no modelo base), uma a uma,
    todas juntas e todas em |ρ| = RHO_EXTREMO, sempre com v1–v2 no valor adotado.
    """
    configs = {"Modelo base (apenas v1–v2)": {}}
    for nome, c in CORRELACOES_EXPLORATORIAS.items():
        configs[f"+ {nome}"] = c
    todas = {k: v for c in CORRELACOES_EXPLORATORIAS.values() for k, v in c.items()}
    configs["+ todas as exploratórias"] = todas
    configs[f"+ todas extremas (|ρ| = {_num_br(RHO_EXTREMO, 2)})"] = {
        k: np.sign(v) * RHO_EXTREMO for k, v in todas.items()}

    rows = []
    for nome, extra in configs.items():
        corr = {**CORRELACOES_SPEARMAN, **extra}
        res = run_simulation(factors, n_sim=N_SIM, seed=SEED, corr_spearman=corr)
        base = _linha_indicadores(res, "Cenário Base")
        pA = _linha_indicadores(res, "Cenário A (ψ_M = 1,0)")
        pB = _linha_indicadores(res, "Cenário B (C_S cheio PDTMS)")
        rows.append({
            "Configuração": nome,
            **base,
            "P(viável) Cen. A (%)": pA["P(VEV* <= VEV_DF) (%)"],
            "P(viável) Cen. B (%)": pB["P(VEV* <= VEV_DF) (%)"],
        })
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(outdir, "robustez_independencia.csv"),
              index=False, decimal=",", sep=";", encoding="utf-8-sig")
    descr = "; ".join(
        f"{n}: " + ", ".join(f"{_num_br(v, 2)}" for v in c.values())
        for n, c in CORRELACOES_EXPLORATORIAS.items()
    )
    export_abnt_latex(
        df=df,
        filepath=os.path.join(outdir, "tabela_robustez_independencia.tex"),
        caption="Robustez dos resultados à hipótese de independência dos demais parâmetros",
        label="tab:robustez_independencia",
        source="Elaboração própria com base nos resultados da simulação de Monte Carlo",
        note=(r"Todas as linhas mantêm $\rho(v_1, v_2) = 0,7$ e as marginais Beta-PERT. "
              r"Correlações de Spearman testadas: " + _escape_latex_text(descr) +
              r". A última linha eleva todas a $|\rho| = 0,95$, preservando os sinais."),
        col_align="lrrrrrrrr",
        default_decimals=2,
    )
    print("\n" + "=" * 90)
    print("ROBUSTEZ — HIPÓTESE DE INDEPENDÊNCIA DOS DEMAIS PARÂMETROS (correlações exploratórias)")
    print("=" * 90)
    print(df.to_string(index=False, float_format=lambda x: f"{x:,.2f}"))
    return df

def export_tabela5_unificada_csv(factors: dict, outdir: str) -> pd.DataFrame:
    """Gera a Tabela 5 unificada (Painel A + Painel B) em CSV, incluindo P5–P95 do VPL."""
    def _row(painel: str, espec: str, res: dict) -> dict:
        vev = res["vev_df_2026"]
        b = res["base"]
        vsl_mi = b["VEV"] / 1e6
        vpl_mi = b["VPL"] / 1e6
        return {
            "Painel": painel,
            "Especificação de Dependência": espec,
            "VEV* Mediana (R$ mi)": np.median(vsl_mi),
            "VEV* P5 (R$ mi)": np.percentile(vsl_mi, 5),
            "VEV* P95 (R$ mi)": np.percentile(vsl_mi, 95),
            "VPL Mediano 20a (R$ mi)": np.median(vpl_mi),
            "VPL P5 (R$ mi)": np.percentile(vpl_mi, 5),
            "VPL P95 (R$ mi)": np.percentile(vpl_mi, 95),
            "RBC Mediana": np.median(b["RBC"]),
            "P(Viável) Base (%)": 100.0 * np.mean(b["VEV"] <= vev),
            "P(Viável) Cen. A (%)": 100.0 * np.mean(res["cenarios"]["Cenário A (ψ_M = 1,0)"]["VEV"] <= vev),
            "P(Viável) Cen. B (%)": 100.0 * np.mean(res["cenarios"]["Cenário B (C_S cheio PDTMS)"]["VEV"] <= vev),
            "P(Viável) Cen. C (%)": 100.0 * np.mean(res["cenarios"]["Cenário C (VOT todas as faixas)"]["VEV"] <= vev),
        }

    rows = []

    # Painel A — Correlação entre velocidades (v1, v2)
    painel_a = "Painel A — Correlação entre velocidades (v1, v2)"
    for rho in RHO_V1V2_GRID:
        res = run_simulation(factors, n_sim=N_SIM, seed=SEED, corr_spearman={("v1", "v2"): rho})
        sufixo = " (independente)" if rho == 0.0 else (" (modelo base)" if rho == CORRELACOES_SPEARMAN[("v1", "v2")] else "")
        rows.append(_row(painel_a, f"ρ(v1, v2) = {_num_br(rho, 2)}{sufixo}", res))

    # Painel B — Correlações exploratórias (mantendo ρ(v1, v2) no valor base)
    painel_b = f"Painel B — Correlações exploratórias (com ρ(v1, v2) = {_num_br(CORRELACOES_SPEARMAN[('v1', 'v2')], 2)})"
    todas = {k: v for c in CORRELACOES_EXPLORATORIAS.values() for k, v in c.items()}
    configs_b = [(f"+ {nome}", c) for nome, c in CORRELACOES_EXPLORATORIAS.items()]
    configs_b.append(("+ Todas as exploratórias simultâneas", todas))
    configs_b.append((
        f"+ Todas extremas (|ρ| = {_num_br(RHO_EXTREMO, 2)})",
        {k: np.sign(v) * RHO_EXTREMO for k, v in todas.items()},
    ))

    for espec, extra in configs_b:
        res = run_simulation(factors, n_sim=N_SIM, seed=SEED, corr_spearman={**CORRELACOES_SPEARMAN, **extra})
        rows.append(_row(painel_b, espec, res))

    df = pd.DataFrame(rows)
    path = os.path.join(outdir, "tabela5_robustez_correlacao_unificada.csv")
    df.to_csv(path, index=False, decimal=",", sep=";", encoding="utf-8-sig")
    print(f"Tabela 5 unificada salva em: {path}")
    return df
