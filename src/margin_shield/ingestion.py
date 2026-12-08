"""Ingestion & Normalization (Module 1).

Parses supplier EXW/FOB quotes, carton dimensions and freight rate
cards into one strict, unified schema. Pydantic validates every
field; CSV/JSON importers are thin adapters over the same model.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator


class CartonDimensions(BaseModel):
    length_cm: float = Field(gt=0)
    width_cm: float = Field(gt=0)
    height_cm: float = Field(gt=0)
    weight_kg: float = Field(gt=0, description="Actual gross weight per carton, kg")

    def volume_cm3(self) -> float:
        return self.length_cm * self.width_cm * self.height_cm


class SupplierQuote(BaseModel):
    """One SKU, as quoted by a supplier (EXW or FOB)."""

    sku: str = Field(min_length=1)
    description: str = ""
    hs_code: str = Field(min_length=4, max_length=10)
    supplier_price: float = Field(ge=0, description="Per-unit price in quote currency")
    currency: str = "USD"
    fx_rate_to_usd: float = Field(gt=0, default=1.0,
                                   description="Multiply quote currency by this to get USD")
    incoterm: str = "EXW"  # EXW or FOB
    quantity_per_carton: int = Field(gt=0)
    carton: CartonDimensions
    freight_mode: str = "air"  # air | ocean
    freight_rate_per_kg_usd: float = Field(ge=0)
    insurance_rate: float = Field(ge=0, le=1, default=0.005)
    selling_price_usd: float = Field(ge=0)
    fulfillment_tier: str = "standard"  # small | standard | oversize
    target_margin_pct: float = Field(default=20.0)
    return_rate_pct: float = Field(ge=0, le=100, default=3.0)

    @field_validator("freight_mode")
    @classmethod
    def _freight_mode(cls, v: str) -> str:
        if v.lower() not in {"air", "ocean"}:
            raise ValueError("freight_mode must be 'air' or 'ocean'")
        return v.lower()

    @field_validator("incoterm")
    @classmethod
    def _incoterm(cls, v: str) -> str:
        if v.upper() not in {"EXW", "FOB"}:
            raise ValueError("incoterm must be 'EXW' or 'FOB'")
        return v.upper()

    @field_validator("fulfillment_tier")
    @classmethod
    def _tier(cls, v: str) -> str:
        if v.lower() not in {"small", "standard", "oversize"}:
            raise ValueError("fulfillment_tier must be small, standard or oversize")
        return v.lower()


def load_quote_json(path: str | Path) -> SupplierQuote:
    """Load one quote from a JSON file (flat, or nested under ``carton``)."""
    data = json.loads(Path(path).read_text())
    return SupplierQuote.model_validate(data)


def load_quotes_json(path: str | Path) -> list[SupplierQuote]:
    """Load a JSON file holding one quote, or a list of quotes."""
    data = json.loads(Path(path).read_text())
    items = data if isinstance(data, list) else [data]
    return [SupplierQuote.model_validate(item) for item in items]


def load_quotes_csv(path: str | Path) -> list[SupplierQuote]:
    """Load quotes from CSV. Column names match SupplierQuote fields,
    with carton_* columns for the nested carton dimensions."""
    quotes: list[SupplierQuote] = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            data: dict[str, Any] = {
                "sku": row["sku"],
                "description": row.get("description", ""),
                "hs_code": str(row["hs_code"]),
                "supplier_price": float(row["supplier_price"]),
                "currency": row.get("currency") or "USD",
                "fx_rate_to_usd": float(row.get("fx_rate_to_usd") or 1.0),
                "incoterm": row.get("incoterm") or "EXW",
                "quantity_per_carton": int(row["quantity_per_carton"]),
                "carton": {
                    "length_cm": float(row["carton_length_cm"]),
                    "width_cm": float(row["carton_width_cm"]),
                    "height_cm": float(row["carton_height_cm"]),
                    "weight_kg": float(row["carton_weight_kg"]),
                },
                "freight_mode": row.get("freight_mode") or "air",
                "freight_rate_per_kg_usd": float(row["freight_rate_per_kg_usd"]),
                "insurance_rate": float(row.get("insurance_rate") or 0.005),
                "selling_price_usd": float(row["selling_price_usd"]),
                "fulfillment_tier": row.get("fulfillment_tier") or "standard",
                "target_margin_pct": float(row.get("target_margin_pct") or 20.0),
                "return_rate_pct": float(row.get("return_rate_pct") or 3.0),
            }
            quotes.append(SupplierQuote.model_validate(data))
    return quotes
