from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator

class Login(BaseModel):
    username: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=1, max_length=256)

class Password(BaseModel):
    current_password: str = Field(max_length=256)
    new_password: str = Field(min_length=10, max_length=256)

class CategoryInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=300)

class ProductInput(BaseModel):
    sku: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=150)
    category_id: int = Field(gt=0)
    cost_price: int = Field(ge=0, le=100_000_000)
    selling_price: int = Field(ge=0, le=100_000_000)
    minimum_stock: int = Field(default=5, ge=0, le=1_000_000)
    image_url: str = Field(default="", max_length=500, pattern=r"^(https?://[^\s]+)?$")
    status: Literal["active", "inactive"] = "active"

class NewProduct(ProductInput):
    stock_quantity: int = Field(default=0, ge=0, le=1_000_000)

class SaleLine(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=1000)
    discount: int = Field(default=0, ge=0, le=100_000_000)

class NewSale(BaseModel):
    transaction_date: date | None = None
    items: list[SaleLine] = Field(min_length=1, max_length=50)

class Adjustment(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=1_000_000)
    note: str = Field(default="", max_length=300)

class Period(BaseModel):
    start: date | None = None
    end: date | None = None

    @model_validator(mode="after")
    def check_dates(self):
        if self.start and self.end and self.start > self.end:
            raise ValueError("Start must be on or before end")
        return self
