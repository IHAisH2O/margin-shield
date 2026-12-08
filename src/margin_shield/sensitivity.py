"""Sensitivity & Stress-Test Engine (Module 3).

Vectorised scenario matrices (NumPy / pandas). Each scenario tweaks
one or more drivers — freight, FX, return rate — and recomputes the
full landed-cost stack, giving break-even price and CM2 bands.
"""
from __future__ import annotations

from copy import deepcopy

import numpy as np
import pandas as pd

from .ingestion import SupplierQuote
from .landed_cost import calculate_landed_cost, load_fees

# Default downside scenarios, as described in the concept.
# "fx_-5%" = USD down 5% against the quote currency, so the
# FX-converted goods cost rises ~5% (fx_rate_to_usd x 1.05).
DEFAULT_SCENARIOS: dict[str, dict] = {
    "base": {},
    "freight_+25%": {"freight_rate_per_kg_usd": 1.25},
    "fx_-5%": {"fx_rate_to_usd": 1.05},
    "return_+3pp": {"return_rate_pct": 3.0},  # additive percentage points
    "combined_downside": {
        "freight_rate_per_kg_usd": 1.25,
        "fx_rate_to_usd": 1.05,
        "return_rate_pct": 3.0,
    },
}


def apply_scenario(quote: SupplierQuote, tweaks: dict) -> SupplierQuote:
    """Return a copy of ``quote`` with scenario tweaks applied.

    ``freight_rate_per_kg_usd`` / ``fx_rate_to_usd`` tweaks are
    multipliers; ``return_rate_pct`` is additive percentage points.
    """
    q = quote.model_copy(deep=True)
    if "freight_rate_per_kg_usd" in tweaks:
        q.freight_rate_per_kg_usd *= tweaks["freight_rate_per_kg_usd"]
    if "fx_rate_to_usd" in tweaks:
        q.fx_rate_to_usd *= tweaks["fx_rate_to_usd"]
    if "return_rate_pct" in tweaks:
        q.return_rate_pct += tweaks["return_rate_pct"]
    return q


def stress_test(quote: SupplierQuote,
                scenarios: dict[str, dict] | None = None,
                fees: dict | None = None) -> pd.DataFrame:
    """Run every scenario and return a DataFrame, one row per scenario."""
    scenarios = scenarios if scenarios is not None else DEFAULT_SCENARIOS
    fees = fees or load_fees()
    rows = []
    for name, tweaks in scenarios.items():
        result = calculate_landed_cost(apply_scenario(quote, tweaks), fees)
        rows.append({
            "scenario": name,
            "landed_cost_per_unit_usd": result.landed_cost_per_unit_usd,
            "cm2_per_unit_usd": result.cm2_per_unit_usd,
            "margin_pct": result.margin_pct,
            "break_even_price_usd": result.break_even_price_usd,
            "margin_breach": result.margin_breach,
        })
    df = pd.DataFrame(rows).set_index("scenario")
    return df


def cm2_band(df: pd.DataFrame) -> dict:
    """CM2 band across scenarios — worst, best, and spread."""
    cm2 = df["cm2_per_unit_usd"].to_numpy(dtype=float)
    return {
        "cm2_min_usd": float(np.min(cm2)),
        "cm2_max_usd": float(np.max(cm2)),
        "cm2_mean_usd": float(np.mean(cm2)),
        "cm2_spread_usd": float(np.max(cm2) - np.min(cm2)),
        "worst_scenario": str(df["cm2_per_unit_usd"].idxmin()),
        "best_scenario": str(df["cm2_per_unit_usd"].idxmax()),
    }
