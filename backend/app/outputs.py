"""Public response contracts; no credential-bearing settings objects are exposed."""

from typing import Any

from pydantic import BaseModel, ConfigDict


class ProductResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: int
    sku: str
    name: str
    category_id: int
    supplier_id: int
    current_stock: int
    minimum_stock: int
    safety_stock: int
    unit_cost: str
    selling_price: str
    supplier_lead_time_days: int
    status: str


class ProductPage(BaseModel):
    items: list[ProductResponse]
    total: int
    page: int
    page_size: int


class ForecastResponse(BaseModel):
    id: str
    product_id: int | None
    category_id: int | None
    horizon: int
    model: str
    model_comparison: list[dict[str, Any]]
    test_metrics: dict[str, float | None] | None
    train_days: int
    validation_days: int
    test_days: int
    history: list[dict[str, Any]]
    forecast: list[dict[str, Any]]
    total_demand: float
    warnings: list[str]
    limitations: list[str]


class RunResponse(BaseModel):
    id: str
    session_id: str | None
    query: str
    status: str
    mode: str
    state: dict[str, Any]
    created_at: str


class QueuedRun(BaseModel):
    id: str
    status: str


class ImportResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    valid: bool
    errors: list[dict[str, Any]]
    preview: list[dict[str, Any]]
    row_count: int
