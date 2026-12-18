"""Motor da simulação: cenário base e cenários de robustez A, B e C."""
import numpy as np
from scipy.stats import beta as beta_dist

from config import CONSTANTS, MONETARY_RAW, PARAMS_PERT_PHYSICAL, N_SIM, SEED
from sampling import sample_pert_copula, _pert_alpha_beta


def run_simulation(factors: dict, n_sim: int = N_SIM, seed: int = SEED,
                   corr_spearman: dict = None) -> dict:
    """Executa o cenário base e os cenários de robustez A e B."""
    rng = np.random.default_rng(seed)

    # 3.1. Atualiza parâmetros monetários para preços constantes da data-base
    f_2014 = factors["fator_dez2014"]
    f_2021 = factors["fator_media2021"]
    f_2022 = factors["fator_jan2022"]

    vot_2026_pert = tuple(x * f_2021 for x in MONETARY_RAW["VOT_2021"])
    cs_2026_pert = tuple(x * f_2014 for x in MONETARY_RAW["C_S_dez2014"])
    vev_df_2026 = MONETARY_RAW["VEV_DF_jan2022"] * f_2022
    cs_cheio_2026 = MONETARY_RAW["C_S_cheio_2021"] * f_2021

    # 3.2. Amostra variáveis estocásticas
    specs = dict(PARAMS_PERT_PHYSICAL)
    specs["VOT"] = vot_2026_pert
    specs["C_S"] = cs_2026_pert
    samples = sample_pert_copula(rng, specs, corr_spearman, n_sim)
    samples["dv"] = samples["v1"] - samples["v2"]  # redução de velocidade (derivada)

    # 3.3. Equações estruturais (Cenário Base)
    vkt_dia = samples["kappa"] * (
        samples["V_Sul"] * CONSTANTS["L_S"] + samples["V_Norte"] * CONSTANTS["L_N"]
    )
    vkt_ano_fl = CONSTANTS["D_eq"] * vkt_dia * samples["phi"]

    dC_tempo = (
        vkt_ano_fl
        * samples["eta"]
        * (1.0 / samples["v2"] - 1.0 / samples["v1"])
        * samples["VOT"]
    )

    fator_nilsson_M = 1.0 - (samples["v2"] / samples["v1"]) ** samples["gamma"]
    fator_nilsson_S = 1.0 - (samples["v2"] / samples["v1"]) ** samples["gamma_S"]

    dM_base = (samples["M1_tot"] * samples["phi"]) * fator_nilsson_M
    dS_base = (samples["S1_tot"] * samples["phi"]) * fator_nilsson_S

    # Benefícios anuais decompostos (valorados ao VEV oficial do GDF)
    b_vidas_anual = dM_base * vev_df_2026
    b_feridos_anual = dS_base * samples["C_S"]
    b_total_anual = b_vidas_anual + b_feridos_anual
    b_liq_anual = b_total_anual - dC_tempo
    rbc_base = b_total_anual / dC_tempo

    vsl_base = (dC_tempo - b_feridos_anual) / dM_base

    # Fator de anuidade (20 anos, TSD = 8,5% a.a.)
    r = CONSTANTS["TSD"]
    T = CONSTANTS["HORIZON"]
    annuity = (1.0 - (1.0 + r) ** (-T)) / r

    vp_custo_base = dC_tempo * annuity
    vp_b_vidas_base = b_vidas_anual * annuity
    vp_b_feridos_base = b_feridos_anual * annuity
    vp_beneficio_base = b_total_anual * annuity
    vpl_base = b_liq_anual * annuity

    # 3.4. Cenários de Robustez
    # Cenário A: psi_M = 1,0 (100% dos óbitos em fluxo livre)
    dM_A = samples["M1_tot"] * fator_nilsson_M
    b_total_A = dM_A * vev_df_2026 + b_feridos_anual
    vsl_A = (dC_tempo - b_feridos_anual) / dM_A
    vpl_A = (b_total_A - dC_tempo) * annuity
    rbc_A = b_total_A / dC_tempo

    # Cenário C: VOT com todas as faixas de renda (mesmos quantis do VOT base)
    lo_b, mo_b, hi_b = vot_2026_pert
    a_b, b_b = _pert_alpha_beta(lo_b, mo_b, hi_b)
    u_vot = beta_dist.cdf((samples["VOT"] - lo_b) / (hi_b - lo_b), a_b, b_b)
    lo_c, mo_c, hi_c = tuple(x * f_2021 for x in MONETARY_RAW["VOT_2021_todas"])
    a_c, b_c = _pert_alpha_beta(lo_c, mo_c, hi_c)
    vot_C = lo_c + (hi_c - lo_c) * beta_dist.ppf(u_vot, a_c, b_c)
    dC_C = dC_tempo * vot_C / samples["VOT"]
    vsl_C = (dC_C - b_feridos_anual) / dM_base
    vpl_C = (b_total_anual - dC_C) * annuity
    rbc_C = b_total_anual / dC_C

    # Cenário B: C_S cheio do PDTMS-DF (267.562,67 atualizado de 2021 para 2026)
    b_total_B = b_vidas_anual + dS_base * cs_cheio_2026
    vsl_B = (dC_tempo - dS_base * cs_cheio_2026) / dM_base
    vpl_B = (b_total_B - dC_tempo) * annuity
    rbc_B = b_total_B / dC_tempo

    return {
        "vev_df_2026": vev_df_2026,
        "vot_2026_pert": vot_2026_pert,
        "cs_2026_pert": cs_2026_pert,
        "cs_cheio_2026": cs_cheio_2026,
        "annuity_factor": annuity,
        "samples": samples,
        "base": {
            "VEV": vsl_base,
            "dM": dM_base,
            "dS": dS_base,
            "dC_tempo": dC_tempo,
            "B_vidas_anual": b_vidas_anual,
            "B_feridos_anual": b_feridos_anual,
            "B_total_anual": b_total_anual,
            "B_liq_anual": b_liq_anual,
            "VP_Custo": vp_custo_base,
            "VP_B_vidas": vp_b_vidas_base,
            "VP_B_feridos": vp_b_feridos_base,
            "VP_Beneficio": vp_beneficio_base,
            "VPL": vpl_base,
            "RBC": rbc_base,
        },
        "cenarios": {
            "Cenário Base": {"VEV": vsl_base, "VPL": vpl_base, "RBC": rbc_base},
            "Cenário A (ψ_M = 1,0)": {"VEV": vsl_A, "VPL": vpl_A, "RBC": rbc_A},
            "Cenário B (C_S cheio PDTMS)": {"VEV": vsl_B, "VPL": vpl_B, "RBC": rbc_B},
            "Cenário C (VOT todas as faixas)": {"VEV": vsl_C, "VPL": vpl_C, "RBC": rbc_C},
        },
    }
