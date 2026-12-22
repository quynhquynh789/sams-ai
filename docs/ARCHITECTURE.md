# Architecture

React handles navigation and rendering. Axios attaches the JWT and unwraps API responses. TanStack Query caches reads, refreshes data after writes and polls training jobs. Zustand stores the session and theme. FastAPI checks permissions and Pydantic validates input. Sales and stock movements are committed in the same SQLAlchemy transaction.

```mermaid
flowchart LR
    User --> React
    React --> Axios --> FastAPI
    FastAPI --> JWT[JWT and roles]
    JWT --> Routes
    Routes --> Retail[Retail services] --> ORM[SQLAlchemy] --> DB[(SQLite or SQL Server)]
    Routes --> Dataset[CSV validation and preprocessing]
    Dataset --> Jobs[Background training] --> Registry[Versioned Joblib and evaluations]
    Routes --> Assistant
    Assistant --> Gemini
    Assistant --> Tools[Validated tool registry]
    Tools --> Retail
    Tools --> Registry
```

Run the MVP with one worker. Chat rate limiting and the training and synthetic-generation locks are scoped to one process. Restarting the service marks unfinished training jobs as failed so they can be retried.
