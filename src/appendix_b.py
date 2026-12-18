"""Apêndice B (limite superior de combustível e CO2) e exportação dos números do artigo."""
import json

import numpy as np

from config import CONSTANTS, PARAMS_PERT_PHYSICAL, out_path


APENDICE_B = {
    "preco_comb": 4.00,       # R$/L líquido de tributos indiretos
    "fator_co2": 2.31,        # kg CO2/L (gasolina pura, IPCC 2006)
    "csc": 1000.0,            # R$/tCO2
    "cenarios": [("Base 12 km/L, redução 5%", 12.0, 0.05),
                 ("Base 12 km/L, redução 10%", 12.0, 0.10),
                 ("Extremo: 10 km/L, redução 10%", 10.0, 0.10)],
}


def pert_mean(lo, mo, hi):
    return (lo + 4.0 * mo + hi) / 6.0


def export_extras(res: dict, factors: dict, path: str = None) -> dict:
    path = path or out_path("json", "extras.json")
    s, b = res["samples"], res["base"]
    C = CONSTANTS
    specs = dict(PARAMS_PERT_PHYSICAL)
    specs["VOT"] = res["vot_2026_pert"]
    specs["C_S"] = res["cs_2026_pert"]
    params = {k: {"pert": list(map(float, v)), "media": float(pert_mean(*v))} for k, v in specs.items()}

    # Escala individual e agregada (mesma lógica do Gráfico 8)
    vkt_fl = C["D_eq"] * s["kappa"] * (s["V_Sul"] * C["L_S"] + s["V_Norte"] * C["L_N"]) * s["phi"]
    horas = float(np.median(vkt_fl * s["eta"] * (1.0 / s["v2"] - 1.0 / s["v1"])))
    minutos = float(C["L_S"] * (1.0 / np.median(s["v2"]) - 1.0 / np.median(s["v1"])) * 60.0)

    # Apêndice B: limite superior de combustível e CO2, sobre as médias esperadas
    m = {k: params[k]["media"] for k in ("V_Sul", "V_Norte", "kappa", "phi")}
    d_fl = C["D_eq"] * m["kappa"] * (m["V_Sul"] * C["L_S"] + m["V_Norte"] * C["L_N"]) * m["phi"]
    B_med = float(np.median(b["B_total_anual"])); C_med = float(np.median(b["dC_tempo"]))
    F_med = float(np.median(b["B_feridos_anual"])); dM_med = float(np.median(b["dM"]))
    linhas = []
    for nome, kml, red in APENDICE_B["cenarios"]:
        litros = d_fl / kml * red
        comb = litros * APENDICE_B["preco_comb"]
        tco2 = litros * APENDICE_B["fator_co2"] / 1000.0
        co2 = tco2 * APENDICE_B["csc"]
        extra = comb + co2
        linhas.append({"nome": nome, "litros": litros, "tco2": tco2, "comb": comb, "co2": co2, "extra": extra,
                       "saldo": B_med + extra - C_med, "rbc": (B_med + extra) / C_med,
                       "vev": (C_med - F_med - extra) / dM_med})
    out = {"ipca": factors, "vev_df_2026": float(res["vev_df_2026"]), "cs_cheio_2026": float(res["cs_cheio_2026"]),
           "constantes": C, "params": params, "horas": horas, "anos": horas / (24 * 365.25), "minutos": minutos,
           "d_fl_medias": d_fl, "apendice_b": linhas}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, default=float)
    print(f"Números do artigo exportados em {path}")
    return out
