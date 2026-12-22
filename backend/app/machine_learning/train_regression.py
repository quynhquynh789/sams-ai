from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from sklearn.pipeline import Pipeline

from app.machine_learning.data_pipeline import daily_revenue
from app.machine_learning.evaluation import regression
from app.machine_learning.feature_engineering import recursive, regression_rows

def train(data, trees, progress):
    daily = daily_revenue(data)
    if len(daily) < 100:
        raise ValueError("Regression requires at least 100 calendar days")
    x, y = regression_rows(daily)
    split = int(len(x) * 0.8)
    x_train, x_test = x.iloc[:split], x.iloc[split:]
    y_train, y_test = y.iloc[:split], y.iloc[split:]
    model = Pipeline([("forest", RandomForestRegressor(n_estimators=trees, random_state=42, min_samples_leaf=3))])
    progress(28)
    scores = cross_val_score(model, x_train, y_train, cv=TimeSeriesSplit(n_splits=4),
                             scoring="neg_mean_absolute_error")
    progress(55)
    model.fit(x_train, y_train)
    predicted = model.predict(x_test)
    history = daily.loc[:x_train.index[-1]]
    multi = recursive(model, history, min(30, len(y_test)))
    actual = [{"date": day.date().isoformat(), "actual": int(value), "predicted": int(round(estimate))}
              for (day, value), estimate in zip(y_test.items(), predicted)]
    metrics = {"test": regression(y_test, predicted), "baseline": regression(y_test, x_test.lag_7),
               "recursive_holdout": regression(y_test.iloc[:len(multi)], [item["predicted"] for item in multi]),
               "cv_mae": [-float(score) for score in scores], "train_samples": len(y_train),
               "test_samples": len(y_test), "actual_vs_predicted": actual,
               "feature_importance": dict(zip(x.columns, model["forest"].feature_importances_.tolist())),
               "training_end": x_train.index[-1].date().isoformat(),
               "test_start": x_test.index[0].date().isoformat()}
    deployed = Pipeline([("forest", RandomForestRegressor(n_estimators=trees, random_state=42, min_samples_leaf=3))])
    deployed.fit(x, y)
    metrics["forecast"] = recursive(deployed, daily, 30)
    return {"estimator": deployed, "history": daily}, metrics
