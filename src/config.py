"""Parâmetros, constantes e caminhos da análise (ACB do Eixão, DF-002)."""
import os

# Caminhos: a raiz do repositório é a pasta acima de src/.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
OUT_DIR = os.path.join(ROOT, "results")


def out_path(subdir: str, filename: str) -> str:
    """Caminho de saída em results/<subdir>/<filename>, criando a pasta se preciso."""
    folder = os.path.join(OUT_DIR, subdir)
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, filename)


# =============================================================================
# 1. CONFIGURAÇÃO E PARÂMETROS MESTRE
# =============================================================================
N_SIM = 100_000
SEED = 42
PERT_LAMBDA = 4.0
TARGET_DATE = "2026-10"  # Data-base alvo (out/2026)

CONSTANTS = {
    "L_S": 6.6,             # km (Eixão Sul; Chini, 2019)
    "L_N": 7.2,             # km (Eixão Norte; Chini, 2019)
    "D_eq": 300.0,          # dias úteis equivalentes/ano
    "C_M": 0.0,             # R$/óbito (alocado integralmente no VEV*)
    "TSD": 0.085,           # Taxa Social de Desconto (8,5% a.a.)
    "HORIZON": 20,          # anos
}

MONETARY_RAW = {
    "VOT_2021":       (37.26, 38.605, 50.72),           # Data-base: média 2021; faixas >= 5 SM (Ferrari et al., 2019)
    "VOT_2021_todas": (20.68, 38.605, 50.72),           # Cenário C: todas as faixas de renda
    "C_S_dez2014":    (30_359.33, 44_500.64, 65_712.60),# Data-base: dez/2014
    "VEV_DF_jan2022": 5_680_000.0,                      # Data-base: jan/2022
    "C_S_cheio_2021": 267_562.67,                       # Data-base: média ano 2021 (robustez)
}

PARAMS_PERT_PHYSICAL = {
    "V_Sul":   (70_000.0, 75_000.0, 85_000.0),
    "V_Norte": (60_000.0, 65_000.0, 78_000.0),
    "kappa":   (0.80, 0.90, 1.00),
    "phi":     (0.6165, 2.0 / 3.0, 0.7973),
    "eta":     (1.15, 1.19, 1.30),
    "v1":      (67.0, 73.5, 75.7),
    "v2":      (54.0, 57.5, 61.0),
    "M1_tot":  (3.60, 5.00, 7.12),   # IC 95% Poisson exato: 36 óbitos em 7 anos (2017–19 e 2022–25)
    "S1_tot":  (61.0, 75.0, 99.0),
    "gamma":   (3.0, 3.8, 4.6),
    "gamma_S": (1.4, 2.2, 2.8),
}


# -----------------------------------------------------------------------------
# 1.1. DEPENDÊNCIA ENTRE PARÂMETROS (correlação de postos de Spearman, ρ_S)
# -----------------------------------------------------------------------------
# Pares não listados são independentes. Valores são ρ_S entre os parâmetros
# (invariante às marginais); a cópula gaussiana converte para a correlação
# de Pearson das normais latentes via r = 2·sin(π·ρ_S/6).
CORRELACOES_SPEARMAN = {
    # Modelo adotado: apenas v1 e v2 são dependentes. Ambas descrevem a velocidade
    # média em fluxo livre no MESMO trecho, com os MESMOS condutores e a MESMA
    # fiscalização (28 radares); v2 é, na prática, v1 menos a resposta ao novo
    # limite. Valor central 0,7 por julgamento (dependência forte, sem tornar a
    # redução Δv = v1 − v2 determinística). Robustez: RHO_V1V2_GRID.
    ("v1", "v2"): 0.70,
}

# Robustez da correlação v1–v2 (tabela e figura em robustez_correlacao/).
RHO_V1V2_GRID = [0.0, 0.5, 0.7, 0.95]

# Correlações exploratórias: NÃO entram no modelo base (os demais parâmetros são
# independentes). São testadas separadamente para mostrar que a hipótese de
# independência não altera a conclusão. Sinais pela lógica física de cada par.
CORRELACOES_EXPLORATORIAS = {
    "Volumes Sul–Norte": {("V_Sul", "V_Norte"): 0.50},
    "Óbitos–feridos base (M1–S1)": {("M1_tot", "S1_tot"): 0.50},
    "Elasticidades (γ–γ_S)": {("gamma", "gamma_S"): 0.60},
    "Fluxo livre–volumes (φ)": {("phi", "V_Sul"): -0.30, ("phi", "V_Norte"): -0.30},
}
RHO_EXTREMO = 0.95  # |ρ| usado no teste "todas as correlações extremas"
