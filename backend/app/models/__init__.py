from sqlalchemy import JSON, Date, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import mapped_column as col, relationship

from app.config import now
from app.database import Base

class User(Base):
    __tablename__ = "users"
    id = col(Integer, primary_key=True)
    username = col(String(80), unique=True, nullable=False)
    email = col(String(160), unique=True, nullable=False)
    password_hash = col(String(255), nullable=False)
    role = col(String(20), nullable=False)
    token_version = col(Integer, default=0, nullable=False)
    created_at = col(DateTime, default=now, nullable=False)

class Category(Base):
    __tablename__ = "categories"
    id = col(Integer, primary_key=True)
    name = col(String(100), unique=True, nullable=False)
    description = col(String(300), default="", nullable=False)

class Product(Base):
    __tablename__ = "products"
    id = col(Integer, primary_key=True)
    sku = col(String(50), unique=True, nullable=False)
    name = col(String(150), index=True, nullable=False)
    category_id = col(ForeignKey("categories.id"), index=True, nullable=False)
    category = relationship(Category)
    cost_price = col(Integer, nullable=False)
    selling_price = col(Integer, nullable=False)
    stock_quantity = col(Integer, default=0, nullable=False)
    minimum_stock = col(Integer, default=5, nullable=False)
    image_url = col(String(500), default="", nullable=False)
    status = col(String(20), default="active", nullable=False)
    created_at = col(DateTime, default=now, nullable=False)
    updated_at = col(DateTime, default=now, onupdate=now, nullable=False)

class Sale(Base):
    __tablename__ = "sales"
    id = col(Integer, primary_key=True)
    transaction_code = col(String(50), unique=True, nullable=False)
    transaction_date = col(Date, index=True, nullable=False)
    total_amount = col(Integer, nullable=False)
    total_cost = col(Integer, nullable=False)
    total_profit = col(Integer, nullable=False)
    items = relationship("SaleItem", cascade="all, delete-orphan")

class SaleItem(Base):
    __tablename__ = "sale_items"
    id = col(Integer, primary_key=True)
    sale_id = col(ForeignKey("sales.id"), index=True, nullable=False)
    product_id = col(ForeignKey("products.id"), index=True, nullable=False)
    product = relationship(Product)
    quantity = col(Integer, nullable=False)
    unit_price = col(Integer, nullable=False)
    unit_cost = col(Integer, nullable=False)
    discount = col(Integer, nullable=False)
    subtotal = col(Integer, nullable=False)

class Movement(Base):
    __tablename__ = "inventory_movements"
    id = col(Integer, primary_key=True)
    product_id = col(ForeignKey("products.id"), index=True, nullable=False)
    movement_type = col(String(15), nullable=False)
    quantity = col(Integer, nullable=False)
    note = col(String(300), nullable=False)
    created_at = col(DateTime, default=now, index=True, nullable=False)

class Conversation(Base):
    __tablename__ = "conversations"
    id = col(Integer, primary_key=True)
    user_id = col(ForeignKey("users.id"), index=True, nullable=False)
    title = col(String(150), nullable=False)
    created_at = col(DateTime, default=now, nullable=False)
    updated_at = col(DateTime, default=now, onupdate=now, nullable=False)
    messages = relationship("Message", cascade="all, delete-orphan", order_by="Message.id")

class Message(Base):
    __tablename__ = "messages"
    id = col(Integer, primary_key=True)
    conversation_id = col(ForeignKey("conversations.id"), index=True, nullable=False)
    role = col(String(20), nullable=False)
    content = col(Text, nullable=False)
    tool_name = col(String(500))
    tool_result = col(JSON)
    created_at = col(DateTime, default=now, nullable=False)

class Model(Base):
    __tablename__ = "ml_models"
    id = col(Integer, primary_key=True)
    model_name = col(String(100), nullable=False)
    model_type = col(String(30), index=True, nullable=False)
    version = col(String(50), unique=True, nullable=False)
    file_path = col(String(500), nullable=False)
    metrics = col(JSON, nullable=False)
    trained_at = col(DateTime, default=now, nullable=False)
    status = col(String(20), default="ready", nullable=False)

class TrainingJob(Base):
    __tablename__ = "training_jobs"
    id = col(Integer, primary_key=True)
    model_type = col(String(30), nullable=False)
    status = col(String(20), nullable=False)
    progress = col(Integer, nullable=False)
    error_message = col(Text)
    started_at = col(DateTime, default=now, nullable=False)
    completed_at = col(DateTime)

class Prediction(Base):
    __tablename__ = "prediction_history"
    id = col(Integer, primary_key=True)
    model_id = col(ForeignKey("ml_models.id"), index=True, nullable=False)
    prediction_type = col(String(30), nullable=False)
    input_data = col(JSON, nullable=False)
    prediction_result = col(JSON, nullable=False)
    created_at = col(DateTime, default=now, nullable=False)

Index("ix_conversation_owner_updated", Conversation.user_id, Conversation.updated_at)
