import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from app.machine_learning.evaluation import classification
from app.machine_learning.feature_engineering import LABELS, classification_windows, product_features

def combine(windows):
    return pd.concat([window[1] for window in windows]), pd.concat([window[2] for window in windows])

def label(y, thresholds):
    return np.asarray(LABELS)[np.digitize(y.to_numpy(), thresholds, right=True)]

def train(data, trees, progress):
    windows = classification_windows(data)
    if len(windows) < 5:
        raise ValueError("Classification needs at least five complete 30-day target windows after the first 30 days")
    split = int(len(windows) * 0.8)
    x_train, y_train = combine(windows[:split])
    x_test, y_test = combine(windows[split:])
    thresholds = np.quantile(y_train, [1 / 3, 2 / 3])
    targets, heldout = label(y_train, thresholds), label(y_test, thresholds)
    if len(set(targets)) != 3:
        raise ValueError("Training quantity distribution does not support three distinct classes")
    progress(30)
    model = Pipeline([("impute", SimpleImputer(strategy="median")),
                      ("forest", RandomForestClassifier(n_estimators=trees, random_state=42, min_samples_leaf=3,
                                                       class_weight="balanced_subsample"))])
    model.fit(x_train, targets)
    comparator = Pipeline([("impute", SimpleImputer(strategy="median")),
                           ("tree", DecisionTreeClassifier(random_state=42, max_depth=8, min_samples_leaf=4))])
    comparator.fit(x_train, targets)
    progress(70)
    metrics = {"test": classification(heldout, model.predict(x_test)),
               "baseline": classification(heldout, comparator.predict(x_test)),
               "feature_importance": dict(zip(x_train.columns, model["forest"].feature_importances_.tolist())),
               "train_samples": len(x_train), "test_samples": len(x_test), "thresholds": thresholds.tolist(),
               "test_start": windows[split][0].date().isoformat()}
    latest = data.sort_values("date").drop_duplicates("product_id", keep="last").set_index("product_id")
    features = product_features(data, data.date.max() + pd.Timedelta(days=1))
    all_x, all_y = combine(windows)
    model.fit(all_x, label(all_y, thresholds))
    return {"estimator": model, "features": features, "names": latest.product_name.to_dict()}, metrics
