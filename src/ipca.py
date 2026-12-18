"""Fatores de atualização monetária pelo IPCA (BCB SGS 433)."""
import os

import numpy as np
import pandas as pd
import requests

from config import TARGET_DATE, DATA_DIR

# Série SGS 433 salva localmente (formato: dd/mm/aaaa;valor, sem cabeçalho).
DEFAULT_IPCA_CSV = os.path.join(DATA_DIR, "ipca_sgs433.csv")


def fetch_ipca_factors(target_ym: str = TARGET_DATE) -> dict:
    """
    Puxa a variação mensal do IPCA (BCB SGS 433) desde dez/2014, constrói
    o número-índice encadeado (dez/2014 = 1.0) e retorna os 3 fatores exatos.
    """
    url = (
        "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados"
        "?formato=json&dataInicial=01/12/2014&dataFinal=31/12/2026"
    )
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    df = pd.DataFrame(resp.json())
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
    df["valor"] = df["valor"].astype(float)
    df["ym"] = df["data"].dt.to_period("M").astype(str)
    df = df.sort_values("data").reset_index(drop=True)

    df["fator_mensal"] = 1.0 + df["valor"] / 100.0
    idx = np.ones(len(df), dtype=float)
    for i in range(1, len(df)):
        idx[i] = idx[i - 1] * df.loc[i, "fator_mensal"]
    df["indice"] = idx

    if target_ym not in df["ym"].values:
        ultimo_disponivel = df["ym"].iloc[-1]
        print(
            f"[AVISO] Mês {target_ym} ainda não disponível na API BCB. "
            f"Usando último mês disponível: {ultimo_disponivel}"
        )
        target_ym = ultimo_disponivel

    idx_target = df.loc[df["ym"] == target_ym, "indice"].iloc[0]
    idx_dez2014 = df.loc[df["ym"] == "2014-12", "indice"].iloc[0]
    idx_mean2021 = df.loc[df["ym"].str.startswith("2021-"), "indice"].mean()
    idx_jan2022 = df.loc[df["ym"] == "2022-01", "indice"].iloc[0]

    return {
        "data_base_efetiva": target_ym,
        "fator_dez2014": idx_target / idx_dez2014,
        "fator_media2021": idx_target / idx_mean2021,
        "fator_jan2022": idx_target / idx_jan2022,
    }


def fetch_ipca_factors_from_csv(path: str = DEFAULT_IPCA_CSV, target_ym: str = TARGET_DATE) -> dict:
    """Mesma lógica de fetch_ipca_factors, lendo a série SGS 433 baixada do BCB (data;valor)."""
    df = pd.read_csv(path, sep=";", header=None, names=["data", "valor"])
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
    df["ym"] = df["data"].dt.to_period("M").astype(str)
    df = df.sort_values("data").reset_index(drop=True)
    idx = np.ones(len(df), dtype=float)
    for i in range(1, len(df)):
        idx[i] = idx[i - 1] * (1.0 + df.loc[i, "valor"] / 100.0)
    df["indice"] = idx
    idx_target = df.loc[df["ym"] == target_ym, "indice"].iloc[0]
    return {
        "data_base_efetiva": target_ym,
        "fator_dez2014": idx_target / df.loc[df["ym"] == "2014-12", "indice"].iloc[0],
        "fator_media2021": idx_target / df.loc[df["ym"].str.startswith("2021-"), "indice"].mean(),
        "fator_jan2022": idx_target / df.loc[df["ym"] == "2022-01", "indice"].iloc[0],
    }


def get_ipca_factors(target_ym: str = TARGET_DATE, offline: bool = False, csv_path: str = None) -> dict:
    """Tenta a API do BCB; se falhar (ou com offline=True), lê a série SGS 433 do CSV local."""
    csv_path = csv_path or DEFAULT_IPCA_CSV
    if not offline:
        try:
            return fetch_ipca_factors(target_ym)
        except Exception as exc:
            print(f"[AVISO] API do BCB indisponível ({type(exc).__name__}). Lendo {csv_path} (série SGS 433).")
    return fetch_ipca_factors_from_csv(csv_path, target_ym)
