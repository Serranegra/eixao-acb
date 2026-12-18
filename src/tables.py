"""Tabelas: resumo no console, CSV e LaTeX (padrão ABNT)."""
import numpy as np
import pandas as pd

from config import out_path


def summarize_array(arr: np.ndarray) -> dict:
    return {
        "Média": np.mean(arr),
        "Mediana": np.median(arr),
        "DP": np.std(arr, ddof=1),
        "P5": np.percentile(arr, 5),
        "P25": np.percentile(arr, 25),
        "P75": np.percentile(arr, 75),
        "P95": np.percentile(arr, 95),
    }


def _escape_latex_text(text: str) -> str:
    """Converte símbolos Unicode para sintaxe matemática/textual segura em LaTeX."""
    replacements = [
        ("—", "---"),
        ("–", "--"),
        ("≤", r"$\leq$"),
        ("≥", r"$\geq$"),
        ("Δ", r"$\Delta$"),
        ("ρ²", r"$\rho^2$"),
                ("ρ", r"$\rho$"),
        ("ψ_M", r"$\psi_M$"),
        ("κ", r"$\kappa$"),
        ("η", r"$\eta$"),
        ("γ_S", r"$\gamma_S$"),
        ("γ", r"$\gamma$"),
        ("v₁", r"$v_1$"),
        ("v₂", r"$v_2$"),
        ("M₁", r"$M_1$"),
        ("S₁", r"$S_1$"),
        ("C_S", r"$C_S$"),
        ("V_Sul", r"$V_{\text{Sul}}$"),
        ("V_Norte", r"$V_{\text{Norte}}$"),
        ("VEV*", r"$\text{VEV}^*$"),
        ("VEV_DF", r"$\text{VEV}_{\text{DF}}$"),
        ("ΔC_tempo", r"$\Delta C_{\text{tempo}}$"),
        ("ΔB", r"$\Delta B$"),
        ("ΔM", r"$\Delta M$"),
        ("ΔS", r"$\Delta S$"),
        ("φ", r"$\phi$"),
        ("ψ", r"$\psi$"),
        ("−", "$-$"),
    ]
    out = str(text).replace("R$", "\x00RS\x00")  # protege "R$" antes do modo matemático
    for old, new in replacements:
        out = out.replace(old, new)
    # "_" e "%" só são escapados FORA do modo matemático ($...$)
    parts = out.split("$")
    for i in range(0, len(parts), 2):
        parts[i] = parts[i].replace("%", r"\%").replace("_", r"\_")
    return "$".join(parts).replace("\x00RS\x00", r"R\$")


def _format_br_number(val, decimals: int = 2) -> str:
    """Formata floats no padrão brasileiro (1.234,56) e substitui NaN por travessão."""
    if pd.isna(val):
        return "---"
    if isinstance(val, (int, float, np.floating, np.integer)):
        formatted = f"{val:,.{decimals}f}"
        return formatted.replace(",", "X").replace(".", ",").replace("X", ".")
    return _escape_latex_text(str(val))


def export_abnt_latex(
    df: pd.DataFrame,
    filepath: str,
    caption: str,
    label: str,
    source: str,
    note: str = "",
    col_align: str = None,
    decimals_map: dict = None,
    default_decimals: int = 2,
    use_resizebox: bool = True,
) -> None:
    """
    Exporta um DataFrame para uma tabela LaTeX no padrão clássico ABNT/IBGE:
    - Sem linhas verticais;
    - Apenas 3 linhas horizontais (\\toprule, \\midrule, \\bottomrule);
    - Título (\\caption) acima e Fonte/Nota abaixo.
    """
    decimals_map = decimals_map or {}
    cols = list(df.columns)

    if col_align is None:
        col_align = "l" + "r" * (len(cols) - 1)

    header_tex = " & ".join(
        rf"\textbf{{{_escape_latex_text(c)}}}" for c in cols
    ) + r" \\"

    body_lines = []
    for _, row in df.iterrows():
        cells = []
        for idx, col in enumerate(cols):
            val = row[col]
            if idx == 0 and isinstance(val, str):
                cells.append(_escape_latex_text(val))
            else:
                dec = decimals_map.get(col, default_decimals)
                cells.append(_format_br_number(val, dec))
        body_lines.append("    " + " & ".join(cells) + r" \\")

    tabular_block = [
        rf"\begin{{tabular}}{{{col_align}}}",
        r"    \toprule",
        f"    {header_tex}",
        r"    \midrule",
        *body_lines,
        r"    \bottomrule",
        r"\end{tabular}",
    ]

    if use_resizebox:
        tabular_str = (
            r"\resizebox{\textwidth}{!}{%" + "\n"
            + "\n".join(tabular_block) + "\n"
            + r"}"
        )
    else:
        tabular_str = "\n".join(tabular_block)

    footer_lines = [rf"\footnotesize\textbf{{Fonte:}} {source}."]
    if note:
        footer_lines.append(rf"\par\footnotesize\textbf{{Nota:}} {note}")

    latex_content = "\n".join([
        r"\begin{table}[htbp]",
        r"\centering",
        rf"\caption{{{caption}}}",
        rf"\label{{{label}}}",
        tabular_str,
        r"\begin{minipage}{\textwidth}",
        r"\vspace{4pt}",
        *footer_lines,
        r"\end{minipage}",
        r"\end{table}",
        "",
    ])

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(latex_content)


def print_summary(factors: dict, res: dict) -> pd.DataFrame:
    vev = res["vev_df_2026"]
    b = res["base"]
    p_viavel_pct = 100.0 * np.mean(b["VEV"] < vev)

    print("=" * 90)
    print(f"FATORES IPCA (BCB SGS 433) — DATA-BASE EFETIVA: {factors['data_base_efetiva']}")
    print("=" * 90)
    print(f"  dez/2014   -> {factors['data_base_efetiva']}: {factors['fator_dez2014']:.6f}")
    print(f"  média 2021 -> {factors['data_base_efetiva']}: {factors['fator_media2021']:.6f}")
    print(f"  jan/2022   -> {factors['data_base_efetiva']}: {factors['fator_jan2022']:.6f}")
    print(f"\n  VEV_DF (2026):      R$ {vev:,.2f}")
    print(f"  C_S cheio (2026):   R$ {res['cs_cheio_2026']:,.2f}")
    print(f"  VOT PERT (2026):    {[round(x, 2) for x in res['vot_2026_pert']]} R$/h")
    print(f"  C_S PERT (2026):    {[round(x, 2) for x in res['cs_2026_pert']]} R$/vít")
    print(f"  Fator Anuidade:     {res['annuity_factor']:.4f} (20 anos, TSD = 8,5% a.a.)")

    print("\n" + "=" * 90)
    print("RESULTADOS PRINCIPAIS — CENÁRIO BASE (N = 100.000)")
    print("=" * 90)
    rows = {
        "VEV* (R$ mi/vida)": summarize_array(b["VEV"] / 1e6),
        "P(VEV* < VEV_DF) (%)": {
            "Média": p_viavel_pct,
            "Mediana": np.nan,
            "DP": np.nan,
            "P5": np.nan,
            "P25": np.nan,
            "P75": np.nan,
            "P95": np.nan,
        },
        "ΔM (vidas salvas/ano)": summarize_array(b["dM"]),
        "ΔS (feridos evitados/ano)": summarize_array(b["dS"]),
        "Custo Social Anual — ΔC_tempo (R$ mi/ano)": summarize_array(b["dC_tempo"] / 1e6),
        "Benefício Social Anual — ΔB (R$ mi/ano)": summarize_array(b["B_total_anual"] / 1e6),
        "Benefício Líquido Anual (R$ mi/ano)": summarize_array(b["B_liq_anual"] / 1e6),
        "VP Custo Social — 20 anos (R$ mi)": summarize_array(b["VP_Custo"] / 1e6),
        "VP Benefício Social — 20 anos (R$ mi)": summarize_array(b["VP_Beneficio"] / 1e6),
        "VPL — 20 anos (R$ mi)": summarize_array(b["VPL"] / 1e6),
        "Razão Benefício-Custo (RBC)": summarize_array(b["RBC"]),
    }
    df_base = pd.DataFrame(rows).T
    print(df_base.to_string(float_format=lambda x: f"{x:,.2f}"))

    print("\n" + "=" * 90)
    print("COMPARAÇÃO DE CENÁRIOS E TESTES DE ROBUSTEZ")
    print("=" * 90)
    comp_rows = {}
    for nome, d in res["cenarios"].items():
        vsl, vpl, rbc = d["VEV"], d["VPL"], d["RBC"]
        comp_rows[nome] = {
            "VEV* Med (R$ mi)": np.median(vsl) / 1e6,
            "VEV* P5 (R$ mi)": np.percentile(vsl, 5) / 1e6,
            "VEV* P95 (R$ mi)": np.percentile(vsl, 95) / 1e6,
            "P(VEV* <= VEV) (%)": 100.0 * np.mean(vsl <= vev),
            "RBC Mediana": np.median(rbc),
            "VPL Med (R$ mi)": np.median(vpl) / 1e6,
        }
    df_comp = pd.DataFrame(comp_rows).T
    print(df_comp.to_string(float_format=lambda x: f"{x:,.2f}"))
    return df_base


def export_scenarios_table(res: dict, output_path: str = None) -> pd.DataFrame:
    output_path = output_path or out_path("tables", "acb_eixao_cenarios.csv")
    vev = res["vev_df_2026"]
    rows = []

    for nome, r in res["cenarios"].items():
        vsl_mi = r["VEV"] / 1e6
        vpl_mi = r["VPL"] / 1e6
        rbc = r["RBC"]
        p_viavel = 100.0 * np.mean(r["VEV"] <= vev)

        rows.append({
            "Cenário": nome,
            "VEV* Mediana (R$ mi)": np.median(vsl_mi),
            "VEV* P5 (R$ mi)": np.percentile(vsl_mi, 5),
            "VEV* P95 (R$ mi)": np.percentile(vsl_mi, 95),
            "RBC Mediana": np.median(rbc),
            "VPL Mediano 20a (R$ mi)": np.median(vpl_mi),
            "P(VEV* <= VEV_DF) (%)": p_viavel,
        })

    df_cenarios = pd.DataFrame(rows)
    df_cenarios.to_csv(output_path, index=False, decimal=",", sep=";", encoding="utf-8-sig")
    print(df_cenarios.to_string(index=False, float_format=lambda x: f"{x:,.2f}"))
    return df_cenarios


def export_all_latex_tables(
    df_summary: pd.DataFrame,
    df_cenarios: pd.DataFrame,
    df_sens: pd.DataFrame,
    data_base: str,
) -> None:
    # 1. Tabela do Cenário Base (transforma o índice em primeira coluna)
    df_base_tex = df_summary.reset_index().rename(columns={"index": "Indicador"})
    export_abnt_latex(
        df=df_base_tex,
        filepath=out_path("latex", "tabela_resumo_base.tex"),
        caption=(
            f"Resultados da Simulação de Monte Carlo ($N = 100.000$) --- "
            f"Cenário Base (preços constantes de {data_base})"
        ),
        label="tab:resumo_base",
        source="Elaboração própria com base nos dados do DETRAN-DF, DER-DF, IPEA e BCB (SGS 433)",
        note=(
            "Valores horizontais descontados a uma Taxa Social de Desconto (TSD) de 8,5\\% a.a. "
            "por 20 anos. DP: desvio-padrão; P5 a P95: percentis da distribuição."
        ),
        col_align="lrrrrrrr",
        default_decimals=2,
        use_resizebox=True,
    )

    # 2. Tabela de Comparação de Cenários e Robustez
    export_abnt_latex(
        df=df_cenarios,
        filepath=out_path("latex", "tabela_cenarios.tex"),
        caption=(
            f"Comparação entre o Cenário Base e os Testes de Robustez "
            f"(preços constantes de {data_base})"
        ),
        label="tab:cenarios_robustez",
        source="Elaboração própria com base nos resultados da simulação de Monte Carlo",
        note=(
            r"$\text{VEV}_{\text{DF}}$ oficial atualizado pelo IPCA. "
            r"Cenário A assume $\psi_M = 1,0$ (100\% dos óbitos em fluxo livre). "
            r"Cenário B adota o custo cheio de feridos do PDTMS-DF."
        ),
        col_align="lrrrrrr",
        default_decimals=2,
        use_resizebox=True,
    )

    # 3. Tabela de Análise de Sensibilidade (Spearman)
    export_abnt_latex(
        df=df_sens,
        filepath=out_path("latex", "tabela_sensibilidade.tex"),
        caption="Análise de Sensibilidade Global --- Correlação de Postos de Spearman com $\\text{VEV}^*$",
        label="tab:sensibilidade_spearman",
        source="Elaboração própria com base nas $100.000$ iterações do Cenário Base",
        note=(
            r"$\rho$: coeficiente de correlação de postos de Spearman; "
            r"$\rho^2$: aproximação da fração de variância explicada."
        ),
        col_align="lrrlr",
        decimals_map={
            "Spearman (ρ)": 3,
            "ρ²": 3,
            "Contrib. Variância (%)": 2,
        },
        use_resizebox=False,
    )
    print("\nTabelas LaTeX (padrão ABNT) salvas com sucesso:")
    print("  1. tabela_resumo_base.tex")
    print("  2. tabela_cenarios.tex")
    print("  3. tabela_sensibilidade.tex")
