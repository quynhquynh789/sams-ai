import csv
import io
from collections import defaultdict
from datetime import timedelta
from uuid import uuid4

from fastapi import HTTPException, Response
from sqlalchemy import BigInteger, cast, func, inspect, select, update

from app.config import today
from app.models import Category, Movement, Product, Sale, SaleItem

def row(entity, exclude=()):
    return {
        attr.key: getattr(entity, attr.key)
        for attr in inspect(entity).mapper.column_attrs if attr.key not in exclude
    }

def find(db, model, item_id):
    entity = db.get(model, item_id)
    if entity is None:
        raise HTTPException(404, "Record not found")
    return entity

def product_row(product):
    return row(product) | {"category": product.category.name}

def paginate(db, statement, page=1, limit=20, render=row):
    total = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
    rows = db.scalars(statement.offset((page - 1) * limit).limit(limit))
    return {"items": [render(record) for record in rows], "total": total, "page": page, "limit": limit}

def adjust(db, product_id, quantity, note, stamp=None):
    find(db, Product, product_id)
    change = db.execute(update(Product).where(
        Product.id == product_id, Product.stock_quantity + quantity >= 0
    ).values(stock_quantity=Product.stock_quantity + quantity))
    if change.rowcount != 1:
        raise HTTPException(409, "Insufficient stock")
    movement = Movement(product_id=product_id, movement_type="in" if quantity > 0 else "out",
                        quantity=abs(quantity), note=note)
    if stamp is not None:
        movement.created_at = stamp
    db.add(movement)
    return movement

def create_sale(db, payload):
    sale = Sale(transaction_code=f"TX-{uuid4().hex.upper()}", transaction_date=payload.transaction_date or today(),
                total_amount=0, total_cost=0, total_profit=0)
    if sale.transaction_date > today():
        raise HTTPException(422, "Transaction date cannot be in the future")
    db.add(sale)
    for item in sorted(payload.items, key=lambda line: line.product_id):
        product = find(db, Product, item.product_id)
        if product.status != "active":
            raise HTTPException(409, "Product is inactive")
        amount = product.selling_price * item.quantity - item.discount
        if amount < 0:
            raise HTTPException(422, "Discount exceeds line amount")
        adjust(db, product.id, -item.quantity, sale.transaction_code)
        sale.items.append(SaleItem(product_id=product.id, quantity=item.quantity, unit_price=product.selling_price,
                                   unit_cost=product.cost_price, discount=item.discount, subtotal=amount))
        sale.total_amount += amount
        sale.total_cost += product.cost_price * item.quantity
        if sale.total_amount > 2_147_483_647 or sale.total_cost > 2_147_483_647:
            raise HTTPException(422, "Transaction amount exceeds the supported limit")
    sale.total_profit = sale.total_amount - sale.total_cost
    db.commit()
    return sale

def sale_row(sale):
    return row(sale) | {"items": [row(item) | {"product_name": item.product.name} for item in sale.items]}

def sales_statement(start=None, end=None, category_id=None, q=""):
    if start and end and start > end:
        raise HTTPException(422, "Start must be on or before end")
    query = select(Sale).order_by(Sale.transaction_date.desc(), Sale.id.desc())
    if start:
        query = query.where(Sale.transaction_date >= start)
    if end:
        query = query.where(Sale.transaction_date <= end)
    if category_id:
        query = query.where(Sale.items.any(SaleItem.product.has(Product.category_id == category_id)))
    if q:
        query = query.where(Sale.transaction_code.contains(q, autoescape=True))
    return query

def bounds(start, end):
    end = end or today()
    start = start or end - timedelta(days=29)
    if start > end or (end - start).days > 3650:
        raise HTTPException(422, "Choose a valid date range of up to ten years")
    return start, end

def summary(db, start=None, end=None):
    start, end = bounds(start, end)
    period = end - start + timedelta(days=1)
    def totals(first, last):
        return db.execute(select(
            func.coalesce(func.sum(cast(Sale.total_amount, BigInteger)), 0),
            func.coalesce(func.sum(cast(Sale.total_profit, BigInteger)), 0), func.count(Sale.id)
        ).where(Sale.transaction_date.between(first, last))).one()
    revenue, profit, orders = totals(start, end)
    previous, _, _ = totals(start - period, start - timedelta(days=1))
    products = db.scalar(select(func.count()).select_from(Product).where(Product.status == "active"))
    low = db.scalar(select(func.count()).select_from(Product).where(
        Product.status == "active", Product.stock_quantity <= Product.minimum_stock))
    return {"revenue": revenue, "profit": profit, "orders": orders, "products": products,
            "average_order_value": round(revenue / orders, 2) if orders else 0, "low_stock": low,
            "previous_revenue": previous, "growth": round((revenue / previous - 1) * 100, 2) if previous else None,
            "start": start.isoformat(), "end": end.isoformat()}

def series(db, start=None, end=None, group="daily"):
    start, end = bounds(start, end)
    amounts = db.execute(select(Sale.transaction_date, func.sum(cast(Sale.total_amount, BigInteger)),
                               func.sum(cast(Sale.total_profit, BigInteger)))
                         .where(Sale.transaction_date.between(start, end)).group_by(Sale.transaction_date))
    by_day = {day: (revenue, profit) for day, revenue, profit in amounts}
    result = defaultdict(lambda: {"revenue": 0, "profit": 0})
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        label = day.isoformat()
        if group == "weekly":
            label = (day - timedelta(days=day.weekday())).isoformat()
        if group == "monthly":
            label = day.strftime("%Y-%m")
        revenue, profit = by_day.get(day, (0, 0))
        result[label]["revenue"] += revenue
        result[label]["profit"] += profit
    return [{"date": label, **values} for label, values in result.items()]

def rankings(db, start=None, end=None, category=False, limit=10, slow=False):
    start, end = bounds(start, end)
    revenue = func.sum(SaleItem.subtotal)
    quantity = func.sum(SaleItem.quantity)
    profit = func.sum(SaleItem.subtotal - SaleItem.unit_cost * SaleItem.quantity)
    entity = Category if category else Product
    stmt = select(entity.name, quantity, revenue, profit).select_from(SaleItem).join(Sale).join(Product)
    if category:
        stmt = stmt.join(Category)
    stmt = stmt.where(Sale.transaction_date.between(start, end)).group_by(entity.id, entity.name)
    stmt = stmt.order_by(quantity.asc() if slow else revenue.desc(), entity.id).limit(limit)
    return [{"name": name, "quantity": units, "revenue": sales, "profit": gain}
            for name, units, sales, gain in db.execute(stmt)]

def inventory(db, mode="all", page=1, limit=20):
    stmt = select(Product).where(Product.status == "active").order_by(Product.stock_quantity, Product.id)
    if mode in {"low", "restock"}:
        stmt = stmt.where(Product.stock_quantity <= Product.minimum_stock)
    if mode == "out":
        stmt = stmt.where(Product.stock_quantity == 0)
    def render(product):
        record = product_row(product)
        if mode == "restock":
            record["recommended_quantity"] = max(1, product.minimum_stock * 2 - product.stock_quantity)
        return record
    return paginate(db, stmt, page, limit, render)

def csv_response(filename, rows, columns):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for record in rows:
        writer.writerow({key: "'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@"))
                         else value for key, value in record.items()})
    return Response(buffer.getvalue(), media_type="text/csv", headers={
        "Content-Disposition": f'attachment; filename="{filename}"'
    })
