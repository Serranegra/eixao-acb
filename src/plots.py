"""Gráficos (padrão ABNT, Times New Roman, vírgula decimal)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter
from scipy.stats import spearmanr

from config import CONSTANTS, out_path


def _setup_abnt_plot_style(font_size: float = 10.5) -> None:
    """Configura fonte Times New Roman, vírgula decimal e estilo limpo."""
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
        "mathtext.fontset": "stix",  # Matemática compatível com Times New Roman
        "font.size": font_size,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.formatter.use_locale": False,
    })


def _fmt_br(decimals: int = 1) -> FuncFormatter:
    """Formatador de eixos do Matplotlib com vírgula decimal."""
    return FuncFormatter(
        lambda x, _: f"{x:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    )


def _num_br(val: float, decimals: int = 2) -> str:
    """Formata número escalar com vírgula decimal."""
    return f"{val:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def plot_all(res: dict, data_base: str) -> None:
    _setup_abnt_plot_style(10.5)

    b = res["base"]
    vev_mi = res["vev_df_2026"] / 1e6

    # -------------------------------------------------------------------------
    # GRÁFICO 1: Balança Social Hoje (VP 20 anos — Benefício vs. Custo)
    # -------------------------------------------------------------------------
    vp_vidas_med = np.median(b["VP_B_vidas"]) / 1e6
    vp_feridos_med = np.median(b["VP_B_feridos"]) / 1e6
    vp_benef_med = np.median(b["VP_Beneficio"]) / 1e6
    vp_custo_med = np.median(b["VP_Custo"]) / 1e6
    vpl_med = np.median(b["VPL"]) / 1e6

    def err_p5_p95(arr_mi):
        med = np.median(arr_mi)
        return [[med - np.percentile(arr_mi, 5)], [np.percentile(arr_mi, 95) - med]]

    fig, ax = plt.subplots(figsize=(10.0, 5.4))

    ax.bar(0, vp_vidas_med, width=0.50, color="#1e8449", alpha=0.88,
           label="Benefício: Vidas Salvas (ΔM × VEV GDF)")
    ax.bar(0, vp_feridos_med, bottom=vp_vidas_med, width=0.50, color="#52be80", alpha=0.88,
           label="Benefício: Feridos Evitados (ΔS × C_S)")
    ax.errorbar(0, vp_benef_med, yerr=err_p5_p95(b["VP_Beneficio"] / 1e6),
                fmt="none", ecolor="#145a32", elinewidth=2, capsize=6)

    ax.bar(1, vp_custo_med, width=0.50, color="#c0392b", alpha=0.85,
           label="Custo Social: Tempo de Viagem (ΔC_tempo)")
    ax.errorbar(1, vp_custo_med, yerr=err_p5_p95(b["VP_Custo"] / 1e6),
                fmt="none", ecolor="#78281f", elinewidth=2, capsize=6)

    cor_vpl = "#1e8449" if vpl_med >= 0 else "#922b21"
    ax.bar(2, vpl_med, width=0.50, color=cor_vpl, alpha=0.90,
           label="Saldo Líquido (VPL = Benefício − Custo)")
    ax.errorbar(2, vpl_med, yerr=err_p5_p95(b["VPL"] / 1e6),
                fmt="none", ecolor="black", elinewidth=2, capsize=6)

    ax.axhline(0, color="black", linewidth=0.9)
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels([
        "VP Benefício Social\n(Segurança Viária)",
        "VP Custo Social\n(Tempo Perdido)",
        "VPL Social\n(Saldo Líquido Hoje)",
    ], fontweight="bold")
    ax.set_ylabel("Valor Presente em R$ milhões (20 anos, TSD = 8,5% a.a.)")
    ax.yaxis.set_major_formatter(_fmt_br(0))

    p95_b_vp = np.percentile(b["VP_Beneficio"] / 1e6, 95)
    p95_c_vp = np.percentile(b["VP_Custo"] / 1e6, 95)
    p5_vpl = np.percentile(b["VPL"] / 1e6, 5)
    ax.set_ylim(p5_vpl * 1.18, p95_c_vp * 1.15)

    ax.text(0, p95_b_vp + 14, f"R$ {_num_br(vp_benef_med, 1)} mi",
            ha="center", fontweight="bold", color="#145a32")
    ax.text(1, p95_c_vp + 14, f"R$ {_num_br(vp_custo_med, 1)} mi",
            ha="center", fontweight="bold", color="#78281f")
    offset_vpl = -28 if vpl_med < 0 else 14
    ax.text(2, p5_vpl + offset_vpl, f"R$ {_num_br(vpl_med, 1)} mi",
            ha="center", fontweight="bold", color=cor_vpl)

    ax.legend(loc="upper right", frameon=True, fontsize=9.5)
    ax.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_path("figures", "01_balanca_social_vp.png"), dpi=300, bbox_inches="tight")
    plt.close()

    # -------------------------------------------------------------------------
    # GRÁFICO 2: Histograma + ECDF de VEV* empilhados (2x1) para leitura em A4
    # -------------------------------------------------------------------------
    vev_star_mi = b["VEV"] / 1e6
    p_viavel = 100.0 * np.mean(vev_star_mi <= vev_mi)
    p99 = np.percentile(vev_star_mi, 99)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.6, 7.6), sharex=True)

    # Painel Superior: Densidade
    ax1.hist(vev_star_mi[vev_star_mi <= p99], bins=80, density=True, color="#2b5c8f", alpha=0.75)
    ax1.axvspan(0, vev_mi, color="#27ae60", alpha=0.14, label="Região economicamente viável")
    ax1.axvline(vev_mi, color="#c0392b", linestyle="--", linewidth=2,
                label=f"VEV oficial do GDF: R$ {_num_br(vev_mi, 2)} mi (P(Viável) = {_num_br(100.0 * np.mean(vev_star_mi <= vev_mi), 2)}%)")
    ax1.axvline(np.median(vev_star_mi), color="#1b4f72", linestyle="-", linewidth=2,
                label=f"Mediana VEV*: R$ {_num_br(np.median(vev_star_mi), 2)} mi")
    ax1.set_title("Distribuição de Densidade", fontweight="bold", fontsize=11)
    ax1.set_ylabel("Densidade")
    ax1.yaxis.set_major_formatter(_fmt_br(2))
    ax1.grid(alpha=0.25)

    # Painel Inferior: ECDF
    sorted_vev = np.sort(vev_star_mi)
    ecdf = np.arange(1, len(sorted_vev) + 1) / len(sorted_vev) * 100.0
    mask = sorted_vev <= p99
    ax2.plot(sorted_vev[mask], ecdf[mask], color="#2b5c8f", linewidth=2.2)
    ax2.axvspan(0, vev_mi, color="#27ae60", alpha=0.14)
    ax2.axvline(vev_mi, color="#c0392b", linestyle="--", linewidth=2)
    ax2.axhline(p_viavel, color="#c0392b", linestyle=":", linewidth=1.2)
    ax2.set_title("Probabilidade Acumulada (ECDF)", fontweight="bold", fontsize=11)
    ax2.set_xlabel("VEV* (R$ milhões por vida salva)")
    ax2.set_ylabel("Probabilidade Acumulada (%)")
    ax2.set_xlim(0, p99)
    ax2.xaxis.set_major_formatter(_fmt_br(0))
    ax2.yaxis.set_major_formatter(_fmt_br(0))
    _h1, _l1 = ax1.get_legend_handles_labels(); _h2, _l2 = ax2.get_legend_handles_labels()
    fig.legend(_h1 + _h2, _l1 + _l2, loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2,
               frameon=False, fontsize=9.5)
    ax2.grid(alpha=0.25)

    plt.tight_layout()
    plt.savefig(out_path("figures", "02_vsl_distribuicao_ecdf.png"), dpi=300, bbox_inches="tight")
    plt.close()

    
    # -------------------------------------------------------------------------
    # GRÁFICO 3: Forest Plot — Comparação de Cenários de Robustez (VEV*)
    # -------------------------------------------------------------------------
    nomes_cen = list(res["cenarios"].keys())
    y_pos = np.arange(len(nomes_cen))

    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    ax.axvspan(0, vev_mi, color="#27ae60", alpha=0.12, label="Região viável (VEV* ≤ VEV GDF)")
    ax.axvline(vev_mi, color="#c0392b", linestyle="--", linewidth=2.2,
               label=f"VEV oficial do GDF: R$ {_num_br(vev_mi, 2)} mi")

    for i, nome in enumerate(nomes_cen):
        arr = res["cenarios"][nome]["VEV"] / 1e6
        p5, p25, med, p75, p95 = np.percentile(arr, [5, 25, 50, 75, 95])
        ax.plot([p5, p95], [i, i], color="#5d6d7e", linewidth=2.2, zorder=2)
        ax.plot([p25, p75], [i, i], color="#2b5c8f", linewidth=6.5, zorder=3)
        ax.scatter([med], [i], color="white", edgecolor="#1b4f72", s=70, linewidth=2.2, zorder=4)
        ax.text(
            p95 + 0.9, i,
            f"Med: R$ {_num_br(med, 1)} mi  [P5–P95: {_num_br(p5, 1)}–{_num_br(p95, 1)}]",
            va="center", fontsize=9.5, fontweight="bold"
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels([n.replace("ψ_M", r"$\psi_M$").replace("C_S", r"$C_S$") for n in nomes_cen], fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlabel("VEV* de Equilíbrio (R$ milhões por vida salva)")
    ax.xaxis.set_major_formatter(_fmt_br(0))

    # Margem ampla à direita para não cortar o texto do Cenário Base
    max_p95 = max(np.percentile(res["cenarios"][n]["VEV"] / 1e6, 95) for n in nomes_cen)
    ax.set_xlim(0, max_p95 * 1.58)

    # Legenda no canto inferior esquerdo (área totalmente vazia, sem sobrepor texto)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False, fontsize=9)
    ax.grid(axis="x", alpha=0.25)

    plt.tight_layout()
    plt.savefig(out_path("figures", "03_robustez_cenarios_forest.png"), dpi=300, bbox_inches="tight")
    plt.close()

    # -------------------------------------------------------------------------
    # GRÁFICO 4: Sensibilidade Global (Correlação de Spearman com VEV*)
    # -------------------------------------------------------------------------
    labels_pt = {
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

    corrs = []
    for var, label in labels_pt.items():
        rho, _ = spearmanr(res["samples"][var], b["VEV"])
        corrs.append((label, rho))

    corrs.sort(key=lambda x: abs(x[1]))
    names = [c[0] for c in corrs]
    vals = [c[1] for c in corrs]
    colors = ["#c0392b" if v > 0 else "#2980b9" for v in vals]

    fig, ax = plt.subplots(figsize=(10, 5.6))
    ax.barh(names, vals, color=colors, alpha=0.85)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Correlação de Postos de Spearman (ρ)  [Vermelho = encarece VEV* | Azul = barateia VEV*]")
    ax.set_xlim(-1.0, 1.0)
    ax.xaxis.set_major_formatter(_fmt_br(2))
    ax.grid(axis="x", alpha=0.25)

    for i, v in enumerate(vals):
        ha = "left" if v >= 0 else "right"
        offset = 0.015 if v >= 0 else -0.015
        sinal = "+" if v > 0 else ""
        ax.text(v + offset, i, f"{sinal}{_num_br(v, 3)}", va="center", ha=ha, fontsize=9.5)

    plt.tight_layout()
    plt.savefig(out_path("figures", "04_sensibilidade_tornado.png"), dpi=300, bbox_inches="tight")
    plt.close()

    print("\nGráficos salvos com sucesso:")
    print("  1. 01_balanca_social_vp.png")
    print("  2. 02_vsl_distribuicao_ecdf.png")
    print("  3. 03_robustez_cenarios_forest.png")
    print("  4. 04_sensibilidade_tornado.png")


def plot_balanca_anual(res: dict, data_base: str) -> None:
    """Gráfico comparativo: Benefício Anual, Custo Anual e Saldo Líquido Anual."""
    _setup_abnt_plot_style(11.0)

    b = res["base"]
    b_vidas = np.median(b["B_vidas_anual"]) / 1e6
    b_feridos = np.median(b["B_feridos_anual"]) / 1e6
    b_total = np.median(b["B_total_anual"]) / 1e6
    c_tempo = np.median(b["dC_tempo"]) / 1e6
    saldo = np.median(b["B_liq_anual"]) / 1e6

    def err_p5_p95(arr_mi):
        med = np.median(arr_mi)
        return [[med - np.percentile(arr_mi, 5)], [np.percentile(arr_mi, 95) - med]]

    fig, ax = plt.subplots(figsize=(9.8, 5.4))

    # Barra 1: Benefício Anual (Vidas + Feridos)
    ax.bar(0, b_vidas, width=0.48, color="#1e8449", alpha=0.88,
           label="Vidas salvas (valoradas pelo VEV do GDF)")
    ax.bar(0, b_feridos, bottom=b_vidas, width=0.48, color="#52be80", alpha=0.88,
           label="Feridos evitados (custos hospitalares e materiais)")
    ax.errorbar(0, b_total, yerr=err_p5_p95(b["B_total_anual"] / 1e6),
                fmt="none", ecolor="#145a32", elinewidth=2, capsize=6)

    # Barra 2: Custo Anual (Tempo Perdido)
    ax.bar(1, c_tempo, width=0.48, color="#c0392b", alpha=0.85,
           label="Tempo perdido no trânsito (motoristas e passageiros)")
    ax.errorbar(1, c_tempo, yerr=err_p5_p95(b["dC_tempo"] / 1e6),
                fmt="none", ecolor="#78281f", elinewidth=2, capsize=6)

    # Barra 3: Saldo Líquido Anual (Benefício - Custo)
    cor_saldo = "#1e8449" if saldo >= 0 else "#922b21"
    ax.bar(2, saldo, width=0.48, color=cor_saldo, alpha=0.90,
           label="Saldo líquido anual (Benefício − Custo)")
    ax.errorbar(2, saldo, yerr=err_p5_p95(b["B_liq_anual"] / 1e6),
                fmt="none", ecolor="black", elinewidth=2, capsize=6)

    ax.axhline(0, color="black", linewidth=0.9)

    p95_b = np.percentile(b["B_total_anual"] / 1e6, 95)
    p95_c = np.percentile(b["dC_tempo"] / 1e6, 95)
    p5_s = np.percentile(b["B_liq_anual"] / 1e6, 5)
    p95_s = np.percentile(b["B_liq_anual"] / 1e6, 95)

    y_top = max(p95_b, p95_c, p95_s)
    y_bot = min(0.0, p5_s)
    amplitude = y_top - y_bot
    margem = amplitude * 0.04

    ax.text(0, p95_b + margem, f"R$ {_num_br(b_total, 1)} mi / ano",
            ha="center", va="bottom", fontsize=11, fontweight="bold", color="#145a32")
    ax.text(1, p95_c + margem, f"R$ {_num_br(c_tempo, 1)} mi / ano",
            ha="center", va="bottom", fontsize=11, fontweight="bold", color="#78281f")

    if saldo < 0:
        ax.text(2, p5_s - margem, f"R$ {_num_br(saldo, 1)} mi / ano",
                ha="center", va="top", fontsize=11, fontweight="bold", color=cor_saldo)
    else:
        ax.text(2, p95_s + margem, f"R$ {_num_br(saldo, 1)} mi / ano",
                ha="center", va="bottom", fontsize=11, fontweight="bold", color=cor_saldo)

    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels([
        "Benefício Social Anual\n(Segurança Viária)",
        "Custo Social Anual\n(Tempo de Viagem)",
        "Saldo Líquido Anual\n(Benefício − Custo)",
    ], fontweight="bold", fontsize=10.5)
    ax.set_ylabel("R$ milhões por ano (preços constantes de 2026)")
    ax.yaxis.set_major_formatter(_fmt_br(0))
    ax.set_ylim(y_bot - amplitude * 0.16, y_top + amplitude * 0.18)

    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.21), ncol=2, frameon=False, fontsize=9)
    ax.grid(axis="y", alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_path("figures", "00_balanca_anual_simples.png"), dpi=300, bbox_inches="tight")
    plt.close()
    print("  0. 00_balanca_anual_simples.png")

def plot_storytelling_extras(res: dict, data_base: str) -> None:
    """Gera gráficos complementares (05 a 08)."""
    _setup_abnt_plot_style(10.5)

    s = res["samples"]
    b = res["base"]
    vev_mi = res["vev_df_2026"] / 1e6

    # -------------------------------------------------------------------------
    # GRÁFICO 5: Fronteira de Viabilidade 2D (VOT × Óbitos Base M1)
    # -------------------------------------------------------------------------
    vkt_dia_med = np.median(
        s["kappa"] * (s["V_Sul"] * CONSTANTS["L_S"] + s["V_Norte"] * CONSTANTS["L_N"])
    )
    eta_med = np.median(s["eta"])
    v1_med = np.median(s["v1"])
    v2_med = np.median(s["v2"])
    gamma_med = np.median(s["gamma"])
    gamma_s_med = np.median(s["gamma_S"])
    s1_med = np.median(s["S1_tot"])
    cs_med = np.median(s["C_S"])

    horas_ano_sem_phi = CONSTANTS["D_eq"] * vkt_dia_med * eta_med * (1.0 / v2_med - 1.0 / v1_med)
    fn_m = 1.0 - (v2_med / v1_med) ** gamma_med
    fn_s = 1.0 - (v2_med / v1_med) ** gamma_s_med
    b_feridos_sem_phi = s1_med * fn_s * cs_med

    vot_grid = np.linspace(15.0, 75.0, 300)
    m1_grid = np.linspace(2.0, 18.0, 300)
    VOT_G, M1_G = np.meshgrid(vot_grid, m1_grid)

    VEV_G = (horas_ano_sem_phi * VOT_G - b_feridos_sem_phi) / (M1_G * fn_m) / 1e6
    m1_equilibrio = (horas_ano_sem_phi * vot_grid - b_feridos_sem_phi) / (res["vev_df_2026"] * fn_m)

    fig, ax = plt.subplots(figsize=(10, 5.6))
    cf = ax.contourf(VOT_G, M1_G, np.clip(VEV_G, 0, 35), levels=25, cmap="RdYlGn_r", alpha=0.82)
    cbar = plt.colorbar(cf, ax=ax)
    cbar.set_label("VEV* implícito (R$ milhões / vida)")
    cbar.formatter = _fmt_br(0)
    cbar.update_ticks()

    ax.plot(vot_grid, m1_equilibrio, color="black", linestyle="--", linewidth=2.4,
            label=f"Fronteira de viabilidade (VEV* = R$ {_num_br(vev_mi, 2)} mi)")

    idx_sub = np.linspace(0, len(s["VOT"]) - 1, 4000, dtype=int)
    ax.scatter(s["VOT"][idx_sub], s["M1_tot"][idx_sub], s=4, color="#1b4f72", alpha=0.18,
               label="Realidade do Eixão (nuvem Monte Carlo)")
    ax.scatter([np.median(s["VOT"])], [np.median(s["M1_tot"])], color="white",
               edgecolor="black", s=90, linewidth=2, zorder=5, label="Mediana do Eixão")

    ax.set_xlim(15, 75)
    ax.set_ylim(2, 18)
    ax.set_xlabel("Valor do Tempo — VOT (R$/hora)")
    ax.set_ylabel("Óbitos anuais na linha de base a 80 km/h (M₁)")
    ax.xaxis.set_major_formatter(_fmt_br(0))
    ax.yaxis.set_major_formatter(_fmt_br(0))
    ax.legend(loc="lower right", frameon=True, fontsize=9)
    plt.tight_layout()
    plt.savefig(out_path("figures", "05_fronteira_viabilidade_2d.png"), dpi=300, bbox_inches="tight")
    plt.close()

    # -------------------------------------------------------------------------
    # GRÁFICO 6: Nuvem Monte Carlo no Plano Custo × Benefício (Reta de 45°)
    # -------------------------------------------------------------------------
    custo_mi = b["dC_tempo"] / 1e6
    benef_mi = b["B_total_anual"] / 1e6
    lim_max = max(np.percentile(custo_mi, 99.5), np.percentile(benef_mi, 99.5)) * 1.08

    fig, ax = plt.subplots(figsize=(8.8, 5.8))
    x_line = np.linspace(0, lim_max, 200)
    ax.fill_between(x_line, x_line, lim_max, color="#27ae60", alpha=0.10,
                    label="Região economicamente viável (Benefício > Custo)")
    ax.plot(x_line, x_line, color="#1e8449", linestyle="--", linewidth=2,
            label="Linha de equilíbrio (RBC = 1,0)")

    hb = ax.hexbin(custo_mi, benef_mi, gridsize=45, cmap="Blues", mincnt=1, linewidths=0.2)
    cbar = plt.colorbar(hb, ax=ax)
    cbar.set_label("Densidade de simulações (N = 100.000)")

    ax.scatter([np.median(custo_mi)], [np.median(benef_mi)], color="#c0392b",
               edgecolor="white", s=95, linewidth=1.8, zorder=5,
               label=f"Mediana (Custo: R$ {_num_br(np.median(custo_mi), 1)} mi | Benefício: R$ {_num_br(np.median(benef_mi), 1)} mi)")

    ax.set_xlim(0, lim_max)
    ax.set_ylim(0, lim_max)
    ax.set_xlabel("Custo Social Anual — Tempo Perdido (R$ milhões/ano)")
    ax.set_ylabel("Benefício Social Anual — Segurança Viária (R$ milhões/ano)")
    ax.xaxis.set_major_formatter(_fmt_br(0))
    ax.yaxis.set_major_formatter(_fmt_br(0))
    ax.legend(loc="upper left", frameon=True, fontsize=9)
    ax.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_path("figures", "06_nuvem_custo_beneficio.png"), dpi=300, bbox_inches="tight")
    plt.close()

    # -------------------------------------------------------------------------
    # GRÁFICO 7: Curva de VEV* em Função da Velocidade Alvo (v2)
    # -------------------------------------------------------------------------
    v2_vals = np.linspace(66.0, 45.0, 45)
    vev_med_curve, vev_p5_curve, vev_p95_curve = [], [], []

    vkt_ano_fl = CONSTANTS["D_eq"] * s["kappa"] * (
        s["V_Sul"] * CONSTANTS["L_S"] + s["V_Norte"] * CONSTANTS["L_N"]
    ) * s["phi"]

    for v2_test in v2_vals:
        dC_t = vkt_ano_fl * s["eta"] * (1.0 / v2_test - 1.0 / s["v1"]) * s["VOT"]
        dM_t = (s["M1_tot"] * s["phi"]) * (1.0 - (v2_test / s["v1"]) ** s["gamma"])
        dS_t = (s["S1_tot"] * s["phi"]) * (1.0 - (v2_test / s["v1"]) ** s["gamma_S"])
        vev_t = (dC_t - dS_t * s["C_S"]) / dM_t / 1e6
        vev_med_curve.append(np.median(vev_t))
        vev_p5_curve.append(np.percentile(vev_t, 5))
        vev_p95_curve.append(np.percentile(vev_t, 95))

    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.fill_between(v2_vals, vev_p5_curve, vev_p95_curve, color="#2b5c8f", alpha=0.20,
                    label="Intervalo de 90% (P5–P95)")
    ax.plot(v2_vals, vev_med_curve, color="#1b4f72", linewidth=2.5, label="Mediana do VEV*")
    ax.axhline(vev_mi, color="#c0392b", linestyle="--", linewidth=2,
               label=f"VEV Oficial GDF: R$ {_num_br(vev_mi, 2)} mi")

    # Destaca o ponto de 57,5 km/h (limite 60 km/h) apenas com marcador e legenda
    v2_ref = 57.5
    vev_ref = np.interp(v2_ref, v2_vals[::-1], vev_med_curve[::-1])
    ax.scatter(
        [v2_ref], [vev_ref],
        color="#c0392b", edgecolor="white", linewidth=1.6, s=95, zorder=5,
        label=f"Limite 60 km/h (v₂ = 57,5 km/h → VEV* = R$ {_num_br(vev_ref, 2)} mi)"
    )

    ax.invert_xaxis()
    ax.set_xlabel("Velocidade média operacional alvo — v₂ (km/h)  [redução mais severa →]")
    ax.set_ylabel("VEV* de Equilíbrio (R$ milhões / vida salva)")
    ax.xaxis.set_major_formatter(_fmt_br(0))
    ax.yaxis.set_major_formatter(_fmt_br(0))
    ax.legend(loc="upper left", frameon=True, fontsize=9.5)
    ax.grid(alpha=0.25)
    plt.tight_layout()
    plt.savefig(out_path("figures", "07_curva_vsl_velocidade.png"), dpi=300, bbox_inches="tight")
    plt.close()

    # -------------------------------------------------------------------------
    # GRÁFICO 8: O Paradoxo da Agregação (Micro vs. Macro)
    # -------------------------------------------------------------------------
    dt_viagem_min = CONSTANTS["L_S"] * (1.0 / np.median(s["v2"]) - 1.0 / np.median(s["v1"])) * 60.0
    custo_viagem_rs = (dt_viagem_min / 60.0) * np.median(s["VOT"])
    horas_totais_ano = np.median(vkt_ano_fl * s["eta"] * (1.0 / s["v2"] - 1.0 / s["v1"]))
    anos_vida_transito = horas_totais_ano / (24.0 * 365.25)
    vidas_salvas_ano = np.median(b["dM"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 4.8))

    ax1.axis("off")
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0, 1)
    ax1.add_patch(plt.Rectangle((0.04, 0.08), 0.92, 0.84, facecolor="#f4f6f7",
                                edgecolor="#aab7b8", linewidth=1.5))
    ax1.text(0.50, 0.82, f"ESCALA INDIVIDUAL (1 VIAGEM DE {_num_br(CONSTANTS['L_S'], 1)} KM)",
             ha="center", fontsize=11, fontweight="bold", color="#2c3e50")
    ax1.text(0.50, 0.56, f"+{_num_br(dt_viagem_min, 1)} min",
             ha="center", fontsize=34, fontweight="bold", color="#2b5c8f")
    ax1.text(0.50, 0.40, f"≈ R$ {_num_br(custo_viagem_rs, 2)} por passageiro",
             ha="center", fontsize=14, fontweight="bold", color="#566573")
    ax1.text(0.50, 0.20, "Na percepção de um motorista isolado,\no atraso parece irrelevante.",
             ha="center", fontsize=10.5, color="#566573", style="italic")

    ax2.axis("off")
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.add_patch(plt.Rectangle((0.04, 0.08), 0.92, 0.84, facecolor="#fdedec",
                                edgecolor="#e6b0aa", linewidth=1.5))
    ax2.text(0.50, 0.82, "ESCALA DA CIDADE (1 ANO NO EIXÃO)",
             ha="center", fontsize=11, fontweight="bold", color="#78281f")
    ax2.text(0.50, 0.56, f"{_num_br(anos_vida_transito, 0)} anos",
             ha="center", fontsize=34, fontweight="bold", color="#c0392b")
    ax2.text(0.50, 0.40, f"({_num_br(horas_totais_ano / 1e3, 0)} mil horas-passageiro perdidas/ano)",
             ha="center", fontsize=12.5, fontweight="bold", color="#78281f")
    ax2.text(0.50, 0.20,
             f"Equivalente a {_num_br(anos_vida_transito, 0)} anos inteiros (24h/dia) gastos no trânsito\n"
             f"todos os anos para salvar {_num_br(vidas_salvas_ano, 2)} vidas/ano.",
             ha="center", fontsize=10.5, color="#641e16", style="italic")

    plt.tight_layout()
    plt.savefig(out_path("figures", "08_paradoxo_agregacao.png"), dpi=300, bbox_inches="tight")
    plt.close()

    print("  5. 05_fronteira_viabilidade_2d.png")
    print("  6. 06_nuvem_custo_beneficio.png")
    print("  7. 07_curva_vsl_velocidade.png")
    print("  8. 08_paradoxo_agregacao.png")
