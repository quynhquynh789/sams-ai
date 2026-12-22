import csv
import io

import numpy as np
import pandas as pd

COLUMNS = ["line_id", "date", "product_id", "product_name", "category", "quantity", "unit_price",
           "unit_cost", "discount", "revenue", "stock_before"]
NUMERIC = ["product_id", "quantity", "unit_price", "unit_cost", "discount", "revenue", "stock_before"]
MAX_BYTES = 12 * 1024 * 1024

def clean(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("CSV exceeds 12 MiB")
    try:
        header = next(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    except (UnicodeError, StopIteration, csv.Error) as exc:
        raise ValueError("Provide a non-empty UTF-8 CSV") from exc
    if len(header) != len(COLUMNS) or set(header) != set(COLUMNS):
        raise ValueError("Required columns: " + ", ".join(COLUMNS))
    try:
        data = pd.read_csv(io.BytesIO(raw), dtype=str, index_col=False, on_bad_lines="error")
    except (ValueError, UnicodeError) as exc:
        raise ValueError("CSV could not be parsed") from exc
    data = data[COLUMNS]
    for field in ["line_id", "product_name", "category"]:
        data[field] = data[field].str.strip().replace("", None)
    missing = {key: int(value) for key, value in data.isna().sum().items()}
    duplicates = int(data.duplicated().sum())
    usable = data.dropna().drop_duplicates().copy()
    if usable["line_id"].duplicated().any():
        raise ValueError("Conflicting rows share a line_id")
    usable["date"] = pd.to_datetime(usable["date"], format="%Y-%m-%d", errors="coerce")
    for field in NUMERIC:
        usable[field] = pd.to_numeric(usable[field], errors="coerce")
    numbers = usable[NUMERIC]
    valid = (np.isfinite(numbers).all(axis=1) & (numbers >= 0).all(axis=1) & (numbers <= 2_147_483_647).all(axis=1)
             & (numbers % 1 == 0).all(axis=1) & usable["date"].notna()
             & (usable["product_id"] > 0) & (usable["quantity"] > 0)
             & (usable["stock_before"] >= usable["quantity"])
             & (usable["quantity"] * usable["unit_price"] - usable["discount"] == usable["revenue"]))
    bad = int((~valid).sum())
    usable = usable.loc[valid].sort_values(["date", "line_id"]).copy()
    if usable.empty:
        raise ValueError("CSV contains no valid records")
    usable[NUMERIC] = usable[NUMERIC].astype("int64")
    valid_dates = usable["date"]
    span = (valid_dates.max() - valid_dates.min()).days + 1
    if span > 3650:
        raise ValueError("Dataset span must be at most ten years")
    return usable, {"rows": len(data), "valid_rows": len(usable), "missing_values": missing, "duplicates": duplicates,
                    "invalid_rows": bad, "removed_rows": len(data) - len(usable), "days": span,
                    "products": int(usable.product_id.nunique()), "categories": int(usable.category.nunique()),
                    "first_date": valid_dates.min().date().isoformat(), "last_date": valid_dates.max().date().isoformat(),
                    "total_revenue": int(usable.revenue.sum())}
