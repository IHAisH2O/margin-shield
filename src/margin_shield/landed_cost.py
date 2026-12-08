"""Landed-Cost Calculator (Module 2).

Layers, per unit (all USD unless noted):
  goods (FX-converted) + freight (chargeable weight) + duty (HS code)
  + insurance + fulfilment fee  = landed cost

  CM2          = selling price - landed cost - expected return cost
  margin %     = CM2 / selling price
  break-even   = landed cost / (1 - return rate)
                 (the price at which CM2 is zero, ignoring return cost
                  double-counting: returns are priced in via the divisor)

Fee schedules are versioned YAML (config/fees.yaml).
"""
from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel

from .ingestion import SupplierQuote

DEFAULT_FEES = Path(__file__).resolve().parents[2] / "config" / "fees.yaml"


def load_fees(path: str | Path = DEFAULT_FEES) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def volumetric_weight_kg(quote: SupplierQuote, fees: dict) -> float:
    """Dimensional weight of one carton, kg."""
    divisor = fees.get("volumetric_divisor_cm3_per_kg", {}).get(
        quote.freight_mode,
        fees.get("volumetric_divisor_cm3_per_kg", {}).get("default", 6000),
    )
    return quote.carton.volume_cm3() / divisor


def chargeable_weight_kg_per_carton(quote: SupplierQuote, fees: dict) -> float:
    """Freight is charged on max(actual, volumetric) weight."""
    return max(quote.carton.weight_kg, volumetric_weight_kg(quote, fees))


def duty_rate(quote: SupplierQuote, fees: dict) -> float:
    tariffs = fees.get("tariffs_by_hs_code", {})
    return float(tariffs.get(quote.hs_code, tariffs.get("default", 0.05)))


def fulfillment_fee(quote: SupplierQuote, fees: dict) -> float:
    tiers = fees.get("fulfillment_fee_usd_per_unit", {})
    return float(tiers.get(quote.fulfillment_tier, tiers.get("standard", 0.0)))


class LandedCostResult(BaseModel):
    sku: str
    hs_code: str
    goods_usd: float
    freight_per_unit_usd: float
    duty_per_unit_usd: float
    insurance_per_unit_usd: float
    fulfillment_per_unit_usd: float
    landed_cost_per_unit_usd: float
    volumetric_weight_kg_per_carton: float
    chargeable_weight_kg_per_carton: float
    selling_price_usd: float
    return_cost_per_unit_usd: float
    cm2_per_unit_usd: float
    margin_pct: float
    break_even_price_usd: float
    target_margin_pct: float
    margin_breach: bool
    fees_version: str = ""


def calculate_landed_cost(quote: SupplierQuote,
                           fees: dict | None = None) -> LandedCostResult:
    fees = fees or load_fees()
    goods = quote.supplier_price * quote.fx_rate_to_usd

    vol = volumetric_weight_kg(quote, fees)
    chargeable = chargeable_weight_kg_per_carton(quote, fees)
    freight_per_unit = (chargeable / quote.quantity_per_carton) * quote.freight_rate_per_kg_usd

    duty = goods * duty_rate(quote, fees)
    insurance = (goods + freight_per_unit) * quote.insurance_rate
    fulfilment = fulfillment_fee(quote, fees)

    landed = goods + freight_per_unit + duty + insurance + fulfilment

    # Expected cost of returns: a share of units come back and the
    # sale (and its margin) is lost; priced as selling price x rate.
    return_cost = quote.selling_price_usd * (quote.return_rate_pct / 100.0)
    cm2 = quote.selling_price_usd - landed - return_cost
    margin_pct = (cm2 / quote.selling_price_usd * 100.0) if quote.selling_price_usd else 0.0
    # Break-even selling price: landed / (1 - return rate).
    rr = quote.return_rate_pct / 100.0
    break_even = landed / (1.0 - rr) if rr < 1 else float("inf")

    return LandedCostResult(
        sku=quote.sku,
        hs_code=quote.hs_code,
        goods_usd=round(goods, 4),
        freight_per_unit_usd=round(freight_per_unit, 4),
        duty_per_unit_usd=round(duty, 4),
        insurance_per_unit_usd=round(insurance, 4),
        fulfillment_per_unit_usd=round(fulfilment, 4),
        landed_cost_per_unit_usd=round(landed, 4),
        volumetric_weight_kg_per_carton=round(vol, 4),
        chargeable_weight_kg_per_carton=round(chargeable, 4),
        selling_price_usd=quote.selling_price_usd,
        return_cost_per_unit_usd=round(return_cost, 4),
        cm2_per_unit_usd=round(cm2, 4),
        margin_pct=round(margin_pct, 2),
        break_even_price_usd=round(break_even, 4),
        target_margin_pct=quote.target_margin_pct,
        margin_breach=margin_pct < quote.target_margin_pct,
        fees_version=str(fees.get("version", "")),
    )
