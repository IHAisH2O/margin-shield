import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from margin_shield.ingestion import load_quote_json
from margin_shield.landed_cost import load_fees
from margin_shield.sensitivity import cm2_band, stress_test

ROOT = Path(__file__).resolve().parents[1]
FEES = load_fees(ROOT / "config" / "fees.yaml")
QUOTE = load_quote_json(ROOT / "examples" / "example_quote.json")


def test_stress_test_has_all_scenarios():
    df = stress_test(QUOTE, fees=FEES)
    assert set(df.index) == {"base", "freight_+25%", "fx_-5%", "return_+3pp",
                             "combined_downside"}


def test_freight_spike_hurts_margin():
    df = stress_test(QUOTE, fees=FEES)
    assert df.loc["freight_+25%", "margin_pct"] < df.loc["base", "margin_pct"]
    assert df.loc["freight_+25%", "landed_cost_per_unit_usd"] > df.loc["base", "landed_cost_per_unit_usd"]


def test_combined_downside_is_worst():
    df = stress_test(QUOTE, fees=FEES)
    assert df.loc["combined_downside", "cm2_per_unit_usd"] == df["cm2_per_unit_usd"].min()


def test_cm2_band():
    df = stress_test(QUOTE, fees=FEES)
    band = cm2_band(df)
    assert band["cm2_min_usd"] <= band["cm2_mean_usd"] <= band["cm2_max_usd"]
    assert band["worst_scenario"] == "combined_downside"
    assert band["cm2_spread_usd"] > 0
