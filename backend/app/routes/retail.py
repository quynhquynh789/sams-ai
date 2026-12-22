from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select

from app.database import session
from app.machine_learning.prediction import run_prediction
from app.middleware.auth import admin, current_user, hasher, token_for, verify
from app.models import Category, Movement, Product, Sale, User
from app.schemas.retail import Adjustment, CategoryInput, Login, NewProduct, NewSale, Password, ProductInput
from app.services import retail as service
from fastapi import HTTPException

auth = APIRouter(prefix="/auth", tags=["Authentication"])
router = APIRouter(dependencies=[Depends(current_user)], tags=["Retail"])

@auth.post("/login")
def login(payload: Login, db=Depends(session)):
    user = db.scalar(select(User).where(User.username == payload.username))
    if not user or not verify(user.password_hash, payload.password):
        raise HTTPException(401, "Invalid credentials")
    return {"access_token": token_for(user), "token_type": "bearer"}

@auth.get("/me")
def profile(user=Depends(current_user)):
    return service.row(user, ("password_hash", "token_version"))

@auth.post("/logout")
def logout(user=Depends(current_user), db=Depends(session)):
    user.token_version += 1
    db.commit()
    return {"logged_out": True}

@auth.post("/change-password")
def change_password(payload: Password, user=Depends(current_user), db=Depends(session)):
    if not verify(user.password_hash, payload.current_password):
        raise HTTPException(403, "Current password is incorrect")
    user.password_hash = hasher.hash(payload.new_password)
    user.token_version += 1
    db.commit()
    return {"access_token": token_for(user), "token_type": "bearer"}

@router.get("/categories")
def categories(db=Depends(session)):
    return [service.row(item) for item in db.scalars(select(Category).order_by(Category.name))]

@router.post("/categories", dependencies=[Depends(admin)], status_code=201)
def new_category(payload: CategoryInput, db=Depends(session)):
    item = Category(**payload.model_dump())
    db.add(item)
    db.commit()
    return service.row(item)

@router.put("/categories/{item_id}", dependencies=[Depends(admin)])
def edit_category(item_id: int, payload: CategoryInput, db=Depends(session)):
    item = service.find(db, Category, item_id)
    item.name, item.description = payload.name, payload.description
    db.commit()
    return service.row(item)

@router.delete("/categories/{item_id}", dependencies=[Depends(admin)])
def delete_category(item_id: int, db=Depends(session)):
    db.delete(service.find(db, Category, item_id))
    db.commit()
    return {"deleted": True}

@router.get("/products")
def products(q: str = "", category_id: int | None = None, status: Literal["active", "inactive"] | None = None,
             page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100), db=Depends(session)):
    stmt = select(Product).order_by(Product.name, Product.id)
    if q:
        stmt = stmt.where(Product.name.contains(q, autoescape=True) | Product.sku.contains(q, autoescape=True))
    if category_id:
        stmt = stmt.where(Product.category_id == category_id)
    if status:
        stmt = stmt.where(Product.status == status)
    return service.paginate(db, stmt, page, limit, service.product_row)

@router.get("/products/{item_id}")
def product(item_id: int, db=Depends(session)):
    return service.product_row(service.find(db, Product, item_id))

@router.post("/products", status_code=201)
def new_product(payload: NewProduct, db=Depends(session)):
    service.find(db, Category, payload.category_id)
    item = Product(**payload.model_dump(exclude={"stock_quantity"}), stock_quantity=0)
    db.add(item)
    db.flush()
    if payload.stock_quantity:
        service.adjust(db, item.id, payload.stock_quantity, "Opening stock")
    db.commit()
    return service.product_row(item)

@router.put("/products/{item_id}")
def edit_product(item_id: int, payload: ProductInput, db=Depends(session)):
    service.find(db, Category, payload.category_id)
    item = service.find(db, Product, item_id)
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.expire(item, ["category"])
    return service.product_row(item)

@router.delete("/products/{item_id}", dependencies=[Depends(admin)])
def archive_product(item_id: int, db=Depends(session)):
    item = service.find(db, Product, item_id)
    item.status = "inactive"
    db.commit()
    return {"archived": True}

@router.get("/sales")
def sales(start: date | None = None, end: date | None = None, category_id: int | None = None, q: str = "",
          page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100), db=Depends(session)):
    return service.paginate(db, service.sales_statement(start, end, category_id, q), page, limit)

@router.get("/sales/export")
def export_sales(start: date | None = None, end: date | None = None, category_id: int | None = None,
                 q: str = "", db=Depends(session)):
    columns = ("transaction_code", "transaction_date", "total_amount", "total_cost", "total_profit")
    return service.csv_response("sales.csv", (service.row(item) for item in db.scalars(
        service.sales_statement(start, end, category_id, q))), columns)

@router.get("/sales/{item_id}")
def sale(item_id: int, db=Depends(session)):
    return service.sale_row(service.find(db, Sale, item_id))

@router.post("/sales", status_code=201)
def new_sale(payload: NewSale, db=Depends(session)):
    return service.sale_row(service.create_sale(db, payload))

def inventory_route(mode):
    def endpoint(page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100), db=Depends(session)):
        return service.inventory(db, mode, page, limit)
    return endpoint

for path, mode in [("", "all"), ("/low-stock", "low"), ("/out-of-stock", "out"), ("/recommendations", "restock")]:
    router.add_api_route("/inventory" + path, inventory_route(mode), methods=["GET"], name="inventory_" + mode)

def adjustment_route(sign):
    def endpoint(payload: Adjustment, db=Depends(session)):
        record = service.adjust(db, payload.product_id, sign * payload.quantity, payload.note)
        db.commit()
        return service.row(record)
    return endpoint

router.add_api_route("/inventory/stock-in", adjustment_route(1), methods=["POST"], name="stock_in")
router.add_api_route("/inventory/stock-out", adjustment_route(-1), methods=["POST"], name="stock_out")

@router.get("/inventory/movements")
def movements(product_id: int | None = None, page: int = Query(1, ge=1),
              limit: int = Query(20, ge=1, le=100), db=Depends(session)):
    stmt = select(Movement).order_by(Movement.id.desc())
    if product_id:
        stmt = stmt.where(Movement.product_id == product_id)
    return service.paginate(db, stmt, page, limit)

@router.get("/dashboard/summary")
@router.get("/analytics/comparison")
@router.get("/analytics/growth")
def summary(start: date | None = None, end: date | None = None, db=Depends(session)):
    return service.summary(db, start, end)

@router.get("/dashboard/revenue-chart")
@router.get("/analytics/revenue")
@router.get("/analytics/profit")
def chart(start: date | None = None, end: date | None = None,
          group: Literal["daily", "weekly", "monthly"] = "daily", db=Depends(session)):
    return service.series(db, start, end, group)

@router.get("/dashboard/category-sales")
@router.get("/analytics/categories")
def category_sales(start: date | None = None, end: date | None = None, db=Depends(session)):
    return service.rankings(db, start, end, category=True, limit=100)

@router.get("/dashboard/top-products")
@router.get("/analytics/top-products")
def top_products(start: date | None = None, end: date | None = None, db=Depends(session)):
    return service.rankings(db, start, end)

@router.get("/dashboard/recent-transactions")
def recent(start: date | None = None, end: date | None = None, db=Depends(session)):
    return [service.row(item) for item in db.scalars(service.sales_statement(start, end).limit(6))]

@router.get("/dashboard/recommendations")
def recommendations(db=Depends(session)):
    stock = service.inventory(db, "restock", limit=100)["items"]
    if not stock:
        return {"items": [], "version": None}
    try:
        result = run_prediction(db, "classification", {}, save=False)
    except HTTPException as exc:
        if exc.status_code != 409:
            raise
        return {"items": stock[:4], "version": None}
    movement = {item["product_id"]: item for item in result["rows"]}
    priority = {"Fast Moving": 0, "Medium Moving": 1, "Slow Moving": 2}
    for item in stock:
        estimate = movement.get(item["id"])
        if estimate and estimate["product_name"] == item["name"]:
            item["prediction"] = estimate["prediction"]
            item["probability"] = estimate["probability"]
    stock.sort(key=lambda item: (priority.get(item.get("prediction"), 3), -item["recommended_quantity"]))
    return {"items": stock[:4], "version": result["version"]}
