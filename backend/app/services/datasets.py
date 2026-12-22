from datetime import datetime, time, timedelta
from random import Random
from threading import Lock

import pandas as pd
from sqlalchemy import func, select

from app.config import today
from app.machine_learning.data_pipeline import save_source
from app.machine_learning.feature_engineering import HOLIDAYS
from app.machine_learning.preprocessing import COLUMNS
from app.models import Category, Movement, Product, Sale, SaleItem

CATEGORIES = {
    "Coffee": ["Espresso", "Americano", "Latte", "Cappuccino", "Cold Brew"],
    "Milk Tea": ["Classic Milk Tea", "Taro Tea", "Jasmine Tea", "Brown Sugar Tea", "Matcha Tea"],
    "Fresh Juice": ["Orange Juice", "Apple Juice", "Carrot Juice", "Watermelon Juice", "Guava Juice"],
    "Soft Drinks": ["Cola", "Ginger Ale", "Lemon Soda", "Sparkling Water", "Tonic Water"],
    "Snacks": ["Potato Chips", "Rice Crackers", "Cookies", "Almonds", "Popcorn"],
    "Instant Noodles": ["Chicken Noodles", "Beef Noodles", "Seafood Noodles", "Tom Yum Noodles", "Vegetable Noodles"],
    "Dairy Products": ["Whole Milk", "Yogurt", "Soy Milk", "Oat Milk", "Cheese"],
    "Fresh Fruit": ["Banana", "Mango", "Apple", "Dragon Fruit", "Pineapple"],
    "Household Products": ["Dish Soap", "Paper Towels", "Laundry Powder", "Trash Bags", "Hand Soap"],
    "Personal Care": ["Shampoo", "Toothpaste", "Body Wash", "Hand Cream", "Dental Floss"],
}
generate_lock = Lock()

def generate(db):
    with generate_lock:
        if db.scalar(select(func.count()).select_from(Sale)):
            raise ValueError("Synthetic generation requires a sales database with no transactions")
        rng = Random(42)
        records, products, weights = [], [], []
        first = today() - timedelta(days=729)
        for group, names in CATEGORIES.items():
            category = db.scalar(select(Category).where(Category.name == group))
            if category is None:
                category = Category(name=group, description=f"Retail products in {group}")
                db.add(category)
                db.flush()
            for edition in ("Regular", "Large"):
                for name in names:
                    number = len(products) + 1
                    price = rng.randrange(12, 95) * 1000
                    cost = int(price * rng.uniform(0.45, 0.72))
                    product = Product(sku=f"DEMO-{number:03}", name=f"{name} · {edition}", category=category,
                                      selling_price=price, cost_price=cost, stock_quantity=25, minimum_stock=8)
                    db.add(product)
                    products.append(product)
                    weights.append(rng.uniform(.14, 3.4))
        db.flush()
        for product in products:
            db.add(Movement(product_id=product.id, quantity=25, movement_type="in", note="Synthetic opening stock",
                            created_at=datetime.combine(first, time(7))))
        for offset in range(730):
            day = first + timedelta(days=offset)
            demand = 8 + 4 * (day.weekday() >= 5) + 4 * ((day.month, day.day) in HOLIDAYS)
            demand += 3 * (day.month in (6, 7, 8, 12))
            for index in range(rng.randint(demand - 2, demand + 2)):
                code = f"DEMO-{day:%Y%m%d}-{index + 1:02}"
                stamp = datetime.combine(day, time(8 + index % 12, index % 60))
                sale = Sale(transaction_code=code, transaction_date=day, total_amount=0, total_cost=0, total_profit=0)
                db.add(sale)
                for number, product in enumerate(rng.choices(products, weights=weights, k=rng.randint(1, 3)), 1):
                    qty = rng.randint(1, 4)
                    if product.stock_quantity < qty:
                        incoming = rng.randint(10, 45)
                        product.stock_quantity += incoming
                        db.add(Movement(product_id=product.id, quantity=incoming, movement_type="in",
                                        note="Synthetic restock", created_at=stamp))
                    before = product.stock_quantity
                    product.stock_quantity -= qty
                    db.add(Movement(product_id=product.id, quantity=qty, movement_type="out", note=code, created_at=stamp))
                    price = product.selling_price + rng.choice((-1000, 0, 0, 0, 1000))
                    discount = price * qty // 10 if rng.random() < 0.12 else 0
                    subtotal = price * qty - discount
                    sale.items.append(SaleItem(product_id=product.id, quantity=qty, unit_price=price,
                                               unit_cost=product.cost_price, discount=discount, subtotal=subtotal))
                    sale.total_amount += subtotal
                    sale.total_cost += product.cost_price * qty
                    records.append([f"{code}-{number}", day.isoformat(), product.id, product.name,
                                    product.category.name, qty, price, product.cost_price, discount, subtotal, before])
                sale.total_profit = sale.total_amount - sale.total_cost
            if offset % 45 == 0:
                db.flush()
        raw = pd.DataFrame(records, columns=COLUMNS).to_csv(index=False).encode("utf-8")
        from app.machine_learning.data_pipeline import load
        _, stats = load(raw)
        db.commit()
        save_source(raw)
        return stats | {"synthetic": True, "seed": 42}
