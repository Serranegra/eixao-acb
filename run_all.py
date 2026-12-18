"""
Análise de Custo-Benefício (ACB) — Redução de Velocidade no Eixão (DF-002: 80 -> 60 km/h)
Simulação de Monte Carlo (N = 100.000), com atualização monetária pelo IPCA (BCB SGS 433).

Uso:
    python run_all.py                    # tenta a API do BCB; se falhar, lê data/ipca_sgs433.csv
    python run_all.py --offline          # usa só data/ipca_sgs433.csv (reprodutível, sem internet)
    python run_all.py --ipca-csv caminho # usa outro CSV da série SGS 433

Modelo base: apenas v1 e v2 correlacionados (rho de Spearman = 0,7); demais parâmetros independentes,
com marginais Beta-PERT e dependência imposta por cópula gaussiana. Todas as saídas vão para results/.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from scipy.stats import spearmanr

from config import TARGET_DATE, N_SIM, SEED, CORRELACOES_SPEARMAN, OUT_DIR, out_path
from ipca import get_ipca_factors
from model import run_simulation
from tables import print_summary, export_scenarios_table, export_all_latex_tables
from sensitivity import compute_sensitivity_table, export_equilibrio
from plots import plot_all, plot_balanca_anual, plot_storytelling_extras
from robustness import robustez_rho_v1v2, robustez_independencia, export_tabela5_unificada_csv
from appendix_b import export_extras


def main(offline: bool = False, ipca_csv: str = None) -> None:
    factors = get_ipca_factors(TARGET_DATE, offline=offline, csv_path=ipca_csv)
    data_base = factors["data_base_efetiva"]

    # 1. Modelo base: v1–v2 correlacionados (rho = 0,7); demais parâmetros independentes.
    results = run_simulation(factors, n_sim=N_SIM, seed=SEED, corr_spearman=CORRELACOES_SPEARMAN)
    rho_obt, _ = spearmanr(results["samples"]["v1"], results["samples"]["v2"])
    print(f"Correlação de Spearman v1–v2 obtida na amostra: {rho_obt:.3f}")

    # 2. Tabelas, CSVs e LaTeX
    df_summary = print_summary(factors, results)
    df_sens = compute_sensitivity_table(results)
    df_cenarios = export_scenarios_table(results)
    df_summary.to_csv(out_path("tables", "acb_eixao_resumo_base.csv"), decimal=",", sep=";", encoding="utf-8-sig")
    export_all_latex_tables(df_summary, df_cenarios, df_sens, data_base)

    # 3. Gráficos
    plot_balanca_anual(results, data_base)
    plot_all(results, data_base)
    plot_storytelling_extras(results, data_base)

    # 4. Robustez às hipóteses de dependência
    rob_dir = os.path.join(OUT_DIR, "robustez_correlacao")
    os.makedirs(rob_dir, exist_ok=True)
    robustez_rho_v1v2(factors, rob_dir)
    robustez_independencia(factors, rob_dir)
    print(f"\nTabelas e figura de robustez gravadas em: {rob_dir}")

    export_tabela5_unificada_csv(factors, rob_dir)
    export_extras(results, factors)
    export_equilibrio(results)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--offline", action="store_true", help="não consulta a API do BCB; usa o CSV local")
    ap.add_argument("--ipca-csv", default=None, help="caminho do CSV da série SGS 433 (padrão: data/ipca_sgs433.csv)")
    args = ap.parse_args()
    main(offline=args.offline, ipca_csv=args.ipca_csv)
