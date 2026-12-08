"""Executive Reporting Layer (Module 4).

Board-ready unit-economics tear sheets (Markdown) and webhook
alert payloads when a SKU breaches its target margin.
"""
from __future__ import annotations

import pandas as pd

from .landed_cost import LandedCostResult


def tear_sheet(result: LandedCostResult, stress_df: pd.DataFrame | None = None) -> str:
    """Render a Markdown tear sheet for one SKU."""
    lines = [
        f"# Unit Economics — {result.sku} (HS {result.hs_code})",
        "",
        "| Component | USD / unit |",
        "|---|---|",
        f"| Goods (FX-converted) | {result.goods_usd:.2f} |",
        f"| Freight | {result.freight_per_unit_usd:.2f} |",
        f"| Duty | {result.duty_per_unit_usd:.2f} |",
        f"| Insurance | {result.insurance_per_unit_usd:.2f} |",
        f"| Fulfilment | {result.fulfillment_per_unit_usd:.2f} |",
        f"| **Landed cost** | **{result.landed_cost_per_unit_usd:.2f}** |",
        f"| Selling price | {result.selling_price_usd:.2f} |",
        f"| Expected return cost | {result.return_cost_per_unit_usd:.2f} |",
        f"| **CM2** | **{result.cm2_per_unit_usd:.2f}** |",
        f"| **Margin** | **{result.margin_pct:.1f}%** (target {result.target_margin_pct:.1f}%) |",
        f"| Break-even price | {result.break_even_price_usd:.2f} |",
        "",
        f"Margin breach: {'YES — below target' if result.margin_breach else 'No'}",
        f"Fees schedule: {result.fees_version}",
    ]
    if stress_df is not None and not stress_df.empty:
        lines += ["", "## Stress test", "", stress_df.to_string()]
    return "\n".join(lines)


def margin_alerts(results: list[LandedCostResult],
                  webhook_url: str | None = None) -> list[dict]:
    """Build one alert payload per breaching SKU (sending is the caller's job)."""
    alerts = []
    for r in results:
        if r.margin_breach:
            alerts.append({
                "event": "margin_breach",
                "sku": r.sku,
                "margin_pct": r.margin_pct,
                "target_margin_pct": r.target_margin_pct,
                "cm2_per_unit_usd": r.cm2_per_unit_usd,
                "landed_cost_per_unit_usd": r.landed_cost_per_unit_usd,
                "break_even_price_usd": r.break_even_price_usd,
                "webhook_url": webhook_url,
            })
    return alerts
