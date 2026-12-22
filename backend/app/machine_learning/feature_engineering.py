from collections import deque

import numpy as np
import pandas as pd

SALES_FEATURES = ["day_of_week", "month", "day_of_month", "is_weekend", "is_holiday",
                  "lag_1", "lag_7", "lag_14", "rolling_mean_7", "rolling_mean_30"]
PRODUCT_FEATURES = ["quantity_sold", "sales_frequency", "historical_revenue", "profit_margin",
                    "stock_turnover", "days_since_last_sale"]
LABELS = ["Slow Moving", "Medium Moving", "Fast Moving"]
HOLIDAYS = {(1, 1), (4, 30), (5, 1), (9, 2), (12, 25)}
WINDOW = 30

def calendar_features(day):
    return [day.weekday(), day.month, day.day, int(day.weekday() >= 5), int((day.month, day.day) in HOLIDAYS)]

def revenue_features(day, past):
    past = list(past)
    return calendar_features(day) + [past[-1], past[-7], past[-14], np.mean(past[-7:]), np.mean(past[-30:])]

def regression_rows(daily):
    values = daily.tolist()
    indexes = daily.index[30:]
    rows = [revenue_features(day, values[i - 30:i]) for i, day in enumerate(indexes, 30)]
    return pd.DataFrame(rows, index=indexes, columns=SALES_FEATURES), daily.iloc[30:]

def recursive(model, history, days):
    past = deque(history.tolist()[-30:], maxlen=30)
    forecast = []
    for offset in range(1, days + 1):
        day = history.index[-1] + pd.Timedelta(days=offset)
        features = pd.DataFrame([revenue_features(day, past)], columns=SALES_FEATURES)
        value = max(0, int(round(model.predict(features)[0])))
        past.append(value)
        forecast.append({"date": day.date().isoformat(), "predicted": value})
    return forecast

def product_features(data, cutoff):
    past = data[data.date < cutoff]
    recent = past[past.date >= cutoff - pd.Timedelta(days=WINDOW)].copy()
    recent["cost"] = recent["quantity"] * recent["unit_cost"]
    aggregates = recent.groupby("product_id").agg(
        quantity_sold=("quantity", "sum"), sales_frequency=("date", "nunique"),
        historical_revenue=("revenue", "sum"), cost=("cost", "sum"), mean_stock=("stock_before", "mean"))
    last = past.groupby("product_id")["date"].max()
    result = aggregates.reindex(last.index).fillna(0)
    result["profit_margin"] = ((result.historical_revenue - result.cost)
                               / result.historical_revenue.replace(0, np.nan)).fillna(0)
    result["stock_turnover"] = (result.quantity_sold / result.mean_stock.replace(0, np.nan)).fillna(0)
    result["days_since_last_sale"] = (cutoff - last).dt.days
    return result[PRODUCT_FEATURES]

def classification_windows(data):
    start, end = data.date.min(), data.date.max()
    output = []
    for cutoff in pd.date_range(start + pd.Timedelta(days=WINDOW), end - pd.Timedelta(days=WINDOW - 1), freq="30D"):
        features = product_features(data, cutoff)
        future = data[data.date.between(cutoff, cutoff + pd.Timedelta(days=WINDOW - 1))]
        targets = future.groupby("product_id")["quantity"].sum().reindex(features.index, fill_value=0)
        output.append((cutoff, features, targets))
    return output
