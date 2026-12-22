# Data pipeline

```mermaid
flowchart LR
    Source[CSV synthetic or upload] --> Schema[UTF-8, headers and validation]
    Schema --> Clean[Drop missing and exact duplicates]
    Clean --> Dates[Numeric and date validation]
    Dates --> Raw[Fingerprint and cleaned snapshot]
    Raw --> Daily[Daily totals and lag features]
    Raw --> Window[Product windows and future targets]
    Daily --> Split[Chronological split]
    Window --> Split --> Train[Fit, evaluate, version and infer]
```

The CSV header must match `preprocessing.COLUMNS` and each `line_id` must be unique. Records use ISO dates and whole numbers for sales values, discounted revenue and stock before each sale. Rows with missing values or inconsistent arithmetic are removed and counted. The pipeline rejects files that reuse a line ID for different records. Preprocessing records a SHA-256 fingerprint and saves a cleaned CSV. Training captures a dataset snapshot when the job is queued and records its fingerprint in the metrics.

The generator produces 100 products in 10 categories and covers the 730 days through the current local date. Seed 42 controls random variation. Demand rises on weekends, during selected months and on fixed holidays. The same run date, seed and empty database reproduce the data. New sales do not alter the saved CSV snapshot. Uploading a CSV does not create sales transactions.
