from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, field_validator

JsonDecimal = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


class ProductSummary(BaseModel):
    product_id: int
    product_code: str
    name: str | None
    unit: str
    observed_days: int
    date_min: date
    date_max: date
    result_status: Literal["available", "fallback", "unavailable"]
    warnings: list[str]


class ProductList(BaseModel):
    dataset_id: int
    run_id: int
    products: list[ProductSummary]


class DemandDay(BaseModel):
    date: date
    observed_qty: JsonDecimal
    recovered_qty: JsonDecimal | None
    stockout_hours: int | None
    is_censored: bool | None
    method: str | None


class ProductDemand(BaseModel):
    dataset_id: int
    run_id: int
    product_id: int
    unit: str
    days: list[DemandDay]


class StockoutCounts(BaseModel):
    known_count: int
    stockout_count: int
    unknown_count: int
    stockout_rate: float | None


class HourStockouts(StockoutCounts):
    hour: int


class WeekdayStockouts(StockoutCounts):
    weekday: int


class ProductStockouts(BaseModel):
    dataset_id: int
    run_id: int
    product_id: int
    timezone: str
    by_hour: list[HourStockouts]
    by_weekday: list[WeekdayStockouts]


class CostInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    c_d: Decimal = Field(gt=0, allow_inf_nan=False, json_schema_extra={"exclusiveMinimum": 0})
    c_t: Decimal = Field(gt=0, allow_inf_nan=False, json_schema_extra={"exclusiveMinimum": 0})

    @field_validator("c_d", "c_t", mode="before", json_schema_input_type=int | float)
    @classmethod
    def numeric_cost(cls, value):
        if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
            raise ValueError("Costs must be JSON numbers")
        return value


class Costs(BaseModel):
    c_d: JsonDecimal
    c_t: JsonDecimal


class ProductCosts(BaseModel):
    product_id: int
    unit: str
    costs: Costs | None
    updated_at: datetime | None


class Quantile(BaseModel):
    level: float
    value: JsonDecimal


class Assumptions(BaseModel):
    carryover_stock: Literal["not_applied"]
    pack_rounding: Literal["not_applied"]
    delivery: Literal["before_opening"]


class ProductRecommendation(BaseModel):
    dataset_id: int
    run_id: int
    product_id: int
    unit: str
    target_date: date
    costs: Costs | None
    alpha: float | None
    recommended_qty: JsonDecimal | None
    quantiles: list[Quantile]
    method: str | None
    result_status: Literal["available", "fallback", "unavailable"]
    warnings: list[str]
    assumptions: Assumptions


class StoreRecommendationItem(BaseModel):
    product_id: int
    product_code: str
    name: str | None
    unit: str
    costs: Costs | None
    alpha: float | None
    recommended_qty: JsonDecimal | None
    method: str | None
    result_status: Literal["available", "fallback", "unavailable"]
    warnings: list[str]


class StoreRecommendations(BaseModel):
    dataset_id: int
    run_id: int
    target_date: date
    assumptions: Assumptions
    items: list[StoreRecommendationItem]
