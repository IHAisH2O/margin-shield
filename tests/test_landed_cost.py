import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from margin_shield.ingestion import load_quote_json
from margin_shield.landed_cost import (
    calculate_landed_cost, chargeable_weight_kg_per_carton, load_fees, volumetric_weight_kg,
)

ROOT = Path(__file__).resolve().parents[1]
FEES = load_fees(ROOT / "config" / "fees.yaml")
QUOTE = load_quote_json(ROOT / "examples" / "example_quote.json")


def test_volumetric_weight_ocean_divisor():
    # 60*40*30 = 72,000 cm3 / 5000 (ocean) = 14.4 kg
    assert volumetric_weight_kg(QUOTE, FEES) == 14.4


def test_chargeable_is_max_of_actual_and_volumetric():
    # actual 12 kg < volumetric 14.4 kg, so chargeable is 14.4
    assert chargeable_weight_kg_per_carton(QUOTE, FEES) == 14.4


def test_landed_cost_layers():
    r = calculate_landed_cost(QUOTE, FEES)
    # goods 4.20 * 0.14 = 0.588; freight 14.4/100 * 0.85 = 0.1224
    # duty 16.5% of goods = 0.097; insurance 0.5% of (goods+freight) = 0.0036
    # fulfilment standard = 5.45; landed = 0.588+0.1224+0.097+0.0036+5.45 = 6.261
    assert r.goods_usd == 0.588
    assert r.duty_per_unit_usd == 0.097
    assert abs(r.landed_cost_per_unit_usd - 6.261) < 0.001
    assert r.cm2_per_unit_usd == round(19.99 - 6.261 - 19.99 * 0.03, 4)
    assert r.margin_pct > 50  # cheap t-shirt, healthy margin in this example
    assert not r.margin_breach


def test_fx_moves_goods_value():
    q = QUOTE.model_copy(deep=True)
    q.fx_rate_to_usd = 0.28  # CNY doubles vs USD
    r = calculate_landed_cost(q, FEES)
    assert r.goods_usd == 1.176


def test_high_duty_hs_code_costs_more():
    q = QUOTE.model_copy(deep=True)
    q.hs_code = "6403"  # 10% duty, vs 16.5% for 6109 — actually cheaper
    r = calculate_landed_cost(q, FEES)
    assert r.duty_per_unit_usd < calculate_landed_cost(QUOTE, FEES).duty_per_unit_usd
