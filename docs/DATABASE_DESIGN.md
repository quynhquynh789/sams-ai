# Database design

```mermaid
erDiagram
    USERS ||--o{ CONVERSATIONS : owns
    CONVERSATIONS ||--o{ MESSAGES : stores
    CATEGORIES ||--o{ PRODUCTS : groups
    SALES ||--|{ SALE_ITEMS : contains
    PRODUCTS ||--o{ SALE_ITEMS : sold_as
    PRODUCTS ||--o{ INVENTORY_MOVEMENTS : tracks
    ML_MODELS ||--o{ PREDICTION_HISTORY : used_for
    TRAINING_JOBS {
      int id PK
      string status
      int progress
    }
```

The ORM models define fields, foreign keys and indexes. Alembic creates the initial schema. SQLite is the tested default. Sales dates are stored as business dates for daily, weekly and monthly grouping.

Money is stored as whole VND amounts. A sale, its lines, the stock update and movement history are written in one transaction. Conditional stock updates prevent negative values. Archived products remain inactive to preserve their history. Each sales line stores the price and cost at the time of sale so later catalogue changes do not alter historical revenue.
