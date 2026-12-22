# Machine learning

```mermaid
flowchart LR
    Clean[Cleaned transactions] --> Dates[Daily features and product windows]
    Dates --> Holdout[Chronological holdout]
    Holdout --> Train[Fit on beginning of timeline]
    Train --> Baseline[Seasonal lag 7 or Decision Tree]
    Train --> Forest[Random Forest]
    Baseline --> Metrics
    Forest --> Metrics[Evaluate on unseen windows]
    Metrics --> Refit[Refit for serving]
    Refit --> Joblib[Save version and preprocessing]
    Joblib --> Predict[Recursive revenue and class probabilities]
```

**Revenue.** The pipeline uses a 30-day warm-up. Features include the day of week, month, day of month, weekend and fixed-holiday indicators, lags of 1, 7 and 14 days, and rolling means of 7 and 30 days. Lagged and rolling values come from days before the target. The split is chronological at 80/20, and TimeSeriesSplit cross-validation runs on the training portion. The seasonal baseline uses the same day of the previous week. One-step evaluation uses observations available before each date. The separate 30-day recursive evaluation starts with data available at the forecast origin. The serving model is refitted on all available data for recursive prediction.

**Product movement.** Each window uses 30 days of historical features and labels products by units sold in the following 30 days. The one-third and two-thirds thresholds are calculated from training targets and reused on the test set. All products in a window belong to the same partition. A scikit-learn Pipeline stores the SimpleImputer and the estimator. Stock turnover is estimated as units sold divided by average stock before sale, because the CSV records stock at the time of transactions. Macro precision, recall and F1 weight the classes equally.

**Limitations.** Results come from synthetic data. The holiday list omits lunar-calendar holidays. Impurity-based feature importance describes model behaviour and does not establish causation. Accuracy and Random Forest probabilities may not generalise to new products or changing demand. Managers should interpret predictions alongside operational information.
