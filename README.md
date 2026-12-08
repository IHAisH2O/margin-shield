# margin-shield — Cross-Border Landed-Cost & Unit-Economics Engine

> Mid-market importers lose **5–12% of net margin to untracked cost drift**.
> Supplier quotes, freight surcharges, customs duties, FX moves and
> dimensional-weight fulfilment fees live in disconnected spreadsheets.
> By the time a SKU's unit economics turn negative, the inventory is
> already on the water.

**margin-shield** is an open-source, API-first calculation and
stress-testing engine. It ingests raw supply-chain inputs and outputs
real-time, SKU-level profitability — flagging margin erosion
**before** purchase orders are signed.

## Architecture

| Module | Function | Implementation |
|---|---|---|
| 1. Ingestion & Normalization | Parses supplier EXW/FOB quotes, carton dimensions, freight rate cards into a unified schema | Python, Pydantic strict validation, CSV/JSON importers (`src/margin_shield/ingestion.py`) |
| 2. Landed-Cost Calculator | True per-unit landed cost: tariff by HS code, volumetric weight, insurance, marketplace fulfilment tiers | Modular rule engine, versioned YAML fee schedules (`config/fees.yaml`, `src/margin_shield/landed_cost.py`) |
| 3. Sensitivity & Stress-Test Engine | Downside scenarios (+25% freight, −5% FX, +3pp returns) → break-even pricing and CM2 bands | NumPy / pandas vectorised scenario matrices (`src/margin_shield/sensitivity.py`) |
| 4. Executive Reporting Layer | Board-ready tear sheets; webhook alerts when a SKU breaches its target margin | Markdown tear sheets + alert payloads (`src/margin_shield/reporting.py`) |

## How landed cost is calculated (per unit, USD)

```
landed = goods (FX-converted)
       + freight (chargeable weight = max(actual, L×W×H / divisor))
       + duty (HS-code tariff × goods value)
       + insurance (% of goods + freight)
       + fulfilment fee (tier)

CM2       = selling price − landed cost − expected return cost
margin %  = CM2 / selling price
break-even = landed cost / (1 − return rate)
```

A SKU is flagged (`margin_breach`) when `margin % < target_margin_pct`.

## Quickstart

```bash
git clone https://github.com/IHAisH2O/margin-shield.git
cd margin-shield
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run the example (t-shirt quote → landed cost + stress test)
python examples/run_example.py

# Run the tests
pytest -q

# Start the API
uvicorn margin_shield.api:app --reload
# Docs: http://127.0.0.1:8000/docs
```

> The repo ships with a `.venv` used for local verification; delete it
> and recreate it from `requirements.txt` if you prefer a clean install.

## Example usage

```python
from margin_shield.ingestion import load_quote_json
from margin_shield.landed_cost import calculate_landed_cost, load_fees
from margin_shield.sensitivity import stress_test, cm2_band

fees = load_fees("config/fees.yaml")
quote = load_quote_json("examples/example_quote.json")
r = calculate_landed_cost(quote, fees)
print(r.landed_cost_per_unit_usd, r.cm2_per_unit_usd, r.margin_pct)
# 6.261  13.13  65.67

df = stress_test(quote, fees=fees)
print(df)
print(cm2_band(df))  # worst / best / mean CM2 across scenarios
```

Example output (`python examples/run_example.py`):

```
SKU: TSHIRT-COTTON-BLK-M  (HS 6109)
Landed cost: $6.26 / unit
CM2:        $13.13  (65.7% margin, target 20.0%)
Break-even: $6.45
Margin breach: False
```

## API endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Status + active fee-schedule version |
| POST | `/landed-cost` | `SupplierQuote` JSON → full landed-cost breakdown, CM2, margin, break-even |
| POST | `/stress-test` | `SupplierQuote` JSON → scenario matrix, CM2 band, margin-breach alerts |

```bash
curl -X POST http://127.0.0.1:8000/landed-cost \
  -H 'Content-Type: application/json' \
  --data @examples/example_quote.json
```

## Fee schedules

`config/fees.yaml` is versioned (`version: 2026-12-08-v1`). Bump the
version on any change. It holds volumetric-weight divisors (air 6000,
ocean 5000 cm³/kg), tariffs by HS code, insurance rate, freight rate
cards and fulfilment tiers. Unknown HS codes fall back to the
`default` tariff.

## Project layout

```
margin-shield/
├── src/margin_shield/   ingestion.py, landed_cost.py, sensitivity.py,
│                        reporting.py, api.py
├── config/fees.yaml
├── examples/            example_quote.json, example_quote.csv, run_example.py
├── tests/               test_ingestion.py, test_landed_cost.py, test_sensitivity.py
├── pyproject.toml  requirements.txt  README.md  LICENSE (MIT)
```

## License

MIT — see [LICENSE](LICENSE).
