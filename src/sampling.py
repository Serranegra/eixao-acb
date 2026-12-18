"""Amostragem Beta-PERT com dependência por cópula gaussiana."""
import numpy as np
from scipy.stats import norm, beta as beta_dist

from config import PERT_LAMBDA


def _pert_alpha_beta(low: float, mode: float, high: float, lam: float = PERT_LAMBDA):
    a = 1.0 + lam * (mode - low) / (high - low)
    b = 1.0 + lam * (high - mode) / (high - low)
    return a, b


def build_correlation_matrix(names: list, corr_spearman: dict) -> np.ndarray:
    """Monta a matriz de correlação de Pearson das normais latentes da cópula."""
    k = len(names)
    pos = {n: i for i, n in enumerate(names)}
    R = np.eye(k)
    for (a, b), rho_s in (corr_spearman or {}).items():
        if a not in pos or b not in pos:
            raise KeyError(f"Correlação com parâmetro desconhecido: {(a, b)}")
        r = 2.0 * np.sin(np.pi * rho_s / 6.0)  # Spearman -> Pearson (normal)
        R[pos[a], pos[b]] = R[pos[b], pos[a]] = r
    eig_min = np.linalg.eigvalsh(R).min()
    if eig_min <= 1e-10:
        raise ValueError(f"Matriz de correlação não é positiva definida (λ_min = {eig_min:.4f}).")
    return R


def sample_pert_copula(rng: np.random.Generator, specs: dict, corr_spearman: dict,
                       size: int) -> dict:
    """
    Amostra conjuntamente parâmetros Beta-PERT com dependência via cópula gaussiana:
    Z ~ N(0, R), U = Φ(Z), X = a + (b − a)·F⁻¹_Beta(U). As marginais PERT são
    preservadas exatamente; com corr_spearman vazio, os parâmetros são independentes.
    """
    names = list(specs.keys())
    R = build_correlation_matrix(names, corr_spearman)
    L = np.linalg.cholesky(R)
    Z = rng.standard_normal((size, len(names))) @ L.T
    U = norm.cdf(Z)
    out = {}
    for j, name in enumerate(names):
        lo, mo, hi = specs[name]
        if hi == lo:
            out[name] = np.full(size, lo, dtype=float)
            continue
        a, b = _pert_alpha_beta(lo, mo, hi)
        out[name] = lo + (hi - lo) * beta_dist.ppf(U[:, j], a, b)
    return out
