import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest
from pydantic import ValidationError

from margin_shield.ingestion import load_quote_json, load_quotes_csv, SupplierQuote

ROOT = Path(__file__).resolve().parents[1]


def _quote(**over):
    base = {
        "sku": "TEST-1", "hs_code": "6109", "supplier_price": 4.2,
        "currency": "CNY", "fx_rate_to_usd": 0.14,
        "quantity_per_carton": 100,
        "carton": {"length_cm": 60, "width_cm": 40, "height_cm": 30, "weight_kg": 12},
        "freight_mode": "ocean", "freight_rate_per_kg_usd": 0.85,
        "selling_price_usd": 19.99,
    }
    base.update(over)
    return SupplierQuote.model_validate(base)


def test_load_json_example():
    q = load_quote_json(ROOT / "examples" / "example_quote.json")
    assert q.sku == "TSHIRT-COTTON-BLK-M"
    assert q.carton.volume_cm3() == 60 * 40 * 30


def test_load_csv_example():
    quotes = load_quotes_csv(ROOT / "examples" / "example_quote.csv")
    assert len(quotes) == 2
    assert quotes[1].sku == "SUNGLASSES-UV400"


def test_invalid_freight_mode_rejected():
    with pytest.raises(ValidationError):
        _quote(freight_mode="teleport")


def test_negative_price_rejected():
    with pytest.raises(ValidationError):
        _quote(supplier_price=-1)
