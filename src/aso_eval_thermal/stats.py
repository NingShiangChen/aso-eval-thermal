"""Agreement statistics shared by the validation tests and backend comparisons.

A *panel* of statistics is reported, not a single number: RMSE, MAE, bias,
R-squared, and Bland-Altman limits of agreement. Centralising them here
ensures every comparison uses the same definitions.

Depends only on numpy so it runs anywhere the backends install.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np


@dataclass(frozen=True)
class AgreementStats:
    """Panel of agreement statistics between reference and comparison arrays."""

    n: int
    rmse: float                 # root-mean-square error
    mae: float                  # mean absolute error
    bias: float                 # mean signed difference (comparison - reference)
    r_squared: float            # coefficient of determination
    # Bland-Altman: mean difference and 95% limits of agreement.
    ba_mean_diff: float
    ba_loa_lower: float         # mean_diff - 1.96 * sd_diff
    ba_loa_upper: float         # mean_diff + 1.96 * sd_diff
    max_abs_diff: float         # largest single |difference| (pipeline exactness)

    def as_dict(self) -> dict[str, float]:
        return asdict(self)


def agreement(reference: np.ndarray, comparison: np.ndarray) -> AgreementStats:
    """Compute the agreement panel for two equal-length numeric arrays.

    Parameters
    ----------
    reference:
        Ground-truth-side values (e.g. direct backend call, or measured Tmrt
        derived from a globe thermometer).
    comparison:
        The values under test (e.g. agent-pipeline output, or the other adapter).
    """
    ref = np.asarray(reference, dtype=float).ravel()
    cmp = np.asarray(comparison, dtype=float).ravel()
    if ref.shape != cmp.shape:
        raise ValueError(
            f"Array shape mismatch: reference {ref.shape} vs comparison {cmp.shape}."
        )
    if ref.size == 0:
        raise ValueError("Cannot compute agreement over empty arrays.")

    diff = cmp - ref
    rmse = float(np.sqrt(np.mean(diff**2)))
    mae = float(np.mean(np.abs(diff)))
    bias = float(np.mean(diff))
    max_abs = float(np.max(np.abs(diff)))

    # R-squared of comparison vs reference (1 - SS_res / SS_tot).
    ss_res = float(np.sum(diff**2))
    ss_tot = float(np.sum((ref - np.mean(ref)) ** 2))
    r_squared = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")

    mean_diff = bias
    sd_diff = float(np.std(diff, ddof=1)) if diff.size > 1 else 0.0
    loa_lower = mean_diff - 1.96 * sd_diff
    loa_upper = mean_diff + 1.96 * sd_diff

    return AgreementStats(
        n=int(ref.size),
        rmse=rmse,
        mae=mae,
        bias=bias,
        r_squared=r_squared,
        ba_mean_diff=mean_diff,
        ba_loa_lower=loa_lower,
        ba_loa_upper=loa_upper,
        max_abs_diff=max_abs,
    )
