"""Run the margin-shield example: landed cost + stress test + tear sheet.

Usage (from the repo root, with the venv active):
    python examples/run_example.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from margin_shield.ingestion import load_quote_json, load_quotes_csv
from margin_shield.landed_cost import calculate_landed_cost, load_fees
from margin_shield.reporting import margin_alerts, tear_sheet
from margin_shield.sensitivity import cm2_band, stress_test

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    fees = load_fees(ROOT / "config" / "fees.yaml")
    quote = load_quote_json(ROOT / "examples" / "example_quote.json")
    result = calculate_landed_cost(quote, fees)

    print(f"SKU: {result.sku}  (HS {result.hs_code})")
    print(f"Goods:      ${result.goods_usd:.2f}")
    print(f"Freight:    ${result.freight_per_unit_usd:.2f} / unit "
          f"(chargeable {result.chargeable_weight_kg_per_carton:.2f} kg/carton)")
    print(f"Duty:       ${result.duty_per_unit_usd:.2f}")
    print(f"Insurance:  ${result.insurance_per_unit_usd:.2f}")
    print(f"Fulfilment: ${result.fulfillment_per_unit_usd:.2f}")
    print(f"Landed cost: ${result.landed_cost_per_unit_usd:.2f} / unit")
    print(f"CM2:        ${result.cm2_per_unit_usd:.2f}  ({result.margin_pct:.1f}% margin, "
          f"target {result.target_margin_pct:.1f}%)")
    print(f"Break-even: ${result.break_even_price_usd:.2f}")
    print(f"Margin breach: {result.margin_breach}")

    print("\n--- Stress test ---")
    df = stress_test(quote, fees=fees)
    print(df.to_string())
    print("\nCM2 band:", cm2_band(df))

    print("\n--- CSV import ---")
    for q in load_quotes_csv(ROOT / "examples" / "example_quote.csv"):
        r = calculate_landed_cost(q, fees)
        print(f"{r.sku}: landed ${r.landed_cost_per_unit_usd:.2f}, "
              f"CM2 ${r.cm2_per_unit_usd:.2f} ({r.margin_pct:.1f}%)")

    print("\n--- Alerts ---")
    print(margin_alerts([result]) or "No breaches — no alerts.")

    print("\n--- Tear sheet ---")
    print(tear_sheet(result, df))


if __name__ == "__main__":
    main()
