from dataclasses import dataclass
from typing import Callable, Literal

from fastapi import HTTPException
from google.genai import types
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.ai import tools
from app.machine_learning.prediction import run_prediction
from app.schemas.retail import Period
from app.services import retail

class Empty(BaseModel):
    model_config = ConfigDict(extra="forbid")

class DateRange(Period):
    model_config = ConfigDict(extra="forbid", json_schema_serialization_defaults_required=False)

class Series(DateRange):
    group: Literal["daily", "weekly", "monthly"] = "daily"

class Top(DateRange):
    limit: int = Field(default=10, ge=1, le=20)

class Limit(Empty):
    limit: int = Field(default=10, ge=1, le=20)

class Forecast(Empty):
    days: int = Field(default=7, ge=1, le=30)

class Product(Empty):
    product_id: int | None = Field(default=None, gt=0)

class ModelKind(Empty):
    kind: Literal["regression", "classification"]

@dataclass(frozen=True)
class Tool:
    description: str
    inputs: type[BaseModel]
    handler: Callable

REGISTRY = {
    "get_dashboard_summary": Tool("Read period sales KPIs, active products and current low stock.", DateRange, retail.summary),
    "get_total_revenue": Tool("Get net retail revenue in VND for a date range.", DateRange,
                              lambda db, **args: tools.totals(db, "revenue", **args)),
    "get_total_profit": Tool("Get gross retail profit in VND for a date range.", DateRange,
                             lambda db, **args: tools.totals(db, "profit", **args)),
    "get_daily_revenue": Tool("Get daily revenue and profit in VND over the period.", DateRange, retail.series),
    "get_monthly_revenue": Tool("Get monthly revenue and profit in VND over the period.", DateRange,
                                lambda db, **args: retail.series(db, group="monthly", **args)),
    "compare_revenue": Tool("Compare revenue against the preceding equal-duration period.", DateRange, retail.summary),
    
    "get_top_selling_products": Tool("Rank products by revenue in the requested period.", Top, retail.rankings),
    "get_slow_moving_products": Tool("List sold products with the fewest units sold in the period.", Top,
                                     lambda db, **args: retail.rankings(db, slow=True, **args)),
    "get_sales_by_category": Tool("Summarize units, revenue and profit by product category.", Top,
                                  lambda db, **args: retail.rankings(db, category=True, **args)),
    
    "get_inventory_summary": Tool("Count active, low-stock and out-of-stock products.", Empty, tools.inventory_counts),
    "get_low_stock_products": Tool("List active products at or below minimum stock.", Limit,
                                   lambda db, limit: retail.inventory(db, "low", limit=limit)["items"]),
    "get_out_of_stock_products": Tool("List active products with zero stock.", Limit,
                                      lambda db, limit: retail.inventory(db, "out", limit=limit)["items"]),
    "recommend_restock_products": Tool("Suggest stock-in quantities to reach twice the minimum.", Limit,
                                      lambda db, limit: retail.inventory(db, "restock", limit=limit)["items"]),
    
    "predict_future_sales": Tool("Run the trained revenue model for 1 to 30 future days.", Forecast,
                                 lambda db, **args: run_prediction(db, "regression", args, save=False)),
    "classify_product_performance": Tool("Run the product movement classifier, optionally for one product ID.", Product,
                                         lambda db, **args: run_prediction(db, "classification", args, save=False)),
    "get_model_metrics": Tool("Read held-out metrics and baseline for a trained model.", ModelKind, tools.model_metrics),
    
    "get_dataset_statistics": Tool("Read dataset validation, size, coverage and processing status.", Empty,
                                   lambda db: tools.overview()),
    "generate_revenue_chart": Tool("Get data for an interactive revenue chart.", Series, retail.series),
}

def declarations():
    result = []
    for name, tool in REGISTRY.items():
        schema = tool.inputs.model_json_schema()
        schema.pop("title", None)
        result.append(types.FunctionDeclaration(name=name, description=tool.description, parameters_json_schema=schema))
    return [types.Tool(function_declarations=result)]

def execute(db, name, arguments):
    tool = REGISTRY.get(name)
    if tool is None:
        return {"ok": False, "error": "Unknown tool"}
    try:
        params = tool.inputs.model_validate(arguments or {})
        return {"ok": True, "data": tool.handler(db, **params.model_dump())}
    except ValidationError as exc:
        return {"ok": False, "error": "Invalid tool parameters",
                "fields": [".".join(map(str, item["loc"])) for item in exc.errors()]}
    except HTTPException as exc:
        return {"ok": False, "error": str(exc.detail)}
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
