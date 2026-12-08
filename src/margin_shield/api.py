"""API-first surface (FastAPI).

Run:  uvicorn margin_shield.api:app --reload
Docs: http://127.0.0.1:8000/docs
"""
from __future__ import annotations

from fastapi import FastAPI

from .ingestion import SupplierQuote
from .landed_cost import calculate_landed_cost, load_fees
from .reporting import margin_alerts
from .sensitivity import cm2_band, stress_test

app = FastAPI(title="margin-shield",
              description="Cross-Border Landed-Cost & Unit-Economics Engine",
              version="0.1.0")
FEES = load_fees()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "fees_version": str(FEES.get("version", ""))}


@app.post("/landed-cost")
def landed_cost(quote: SupplierQuote) -> dict:
    result = calculate_landed_cost(quote, FEES)
    return result.model_dump()


@app.post("/stress-test")
def stress_test_endpoint(quote: SupplierQuote) -> dict:
    df = stress_test(quote, fees=FEES)
    return {
        "sku": quote.sku,
        "scenarios": df.reset_index().to_dict(orient="records"),
        "cm2_band": cm2_band(df),
        "alerts": margin_alerts([calculate_landed_cost(quote, FEES)]),
    }
