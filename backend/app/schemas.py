from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProductInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sku: str = Field(min_length=1, max_length=80, pattern=r"^\S.*$")
    name: str = Field(min_length=1, max_length=150)
    category_id: int = Field(gt=0)
    supplier_id: int = Field(gt=0)
    description: str = Field(default="", max_length=2000)
    current_stock: int = Field(default=0, ge=0, strict=True)
    minimum_stock: int = Field(default=10, ge=0, strict=True)
    safety_stock: int = Field(default=5, ge=0, strict=True)
    unit_cost: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    selling_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    supplier_lead_time_days: int = Field(default=7, ge=0, le=365, strict=True)


class SaleInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: int = Field(gt=0)
    sale_date: date
    quantity_sold: int = Field(ge=0, strict=True)
    unit_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class ForecastInput(BaseModel):
    product_id: int | None = Field(default=None, gt=0)
    category_id: int | None = Field(default=None, gt=0)
    horizon: Literal[7, 14, 30, 60, 90] = 30

    @model_validator(mode="after")
    def target(self):
        if (self.product_id is None) == (self.category_id is None):
            raise ValueError("Choose exactly one product or category")
        return self


class PlanInput(BaseModel):
    product_id: int = Field(gt=0)
    horizon: Literal[7, 14, 30, 60, 90] = 30


class ScenarioInput(PlanInput):
    demand_change: float = Field(default=20, ge=-100, le=500)
    lead_time: int | None = Field(default=None, ge=0, le=365)
    safety_stock: int | None = Field(default=None, ge=0, le=100000)


class QueryInput(BaseModel):
    query: str = Field(min_length=2, max_length=2000)
    session_id: str | None = None
    product_id: int | None = Field(default=None, gt=0)
    horizon: Literal[7, 14, 30, 60, 90] = 30


class DecisionInput(BaseModel):
    decision: Literal["approved", "rejected"]
    confirm: bool = False
