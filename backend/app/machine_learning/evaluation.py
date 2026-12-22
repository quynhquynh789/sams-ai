from math import sqrt

from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix, mean_absolute_error,
                             mean_squared_error, precision_recall_fscore_support, r2_score)

from app.machine_learning.feature_engineering import LABELS

def regression(actual, predicted):
    mse = mean_squared_error(actual, predicted)
    return {"mae": mean_absolute_error(actual, predicted), "mse": mse, "rmse": sqrt(mse),
            "r2": r2_score(actual, predicted)}

def classification(actual, predicted):
    precision, recall, f1, _ = precision_recall_fscore_support(
        actual, predicted, labels=LABELS, average="macro", zero_division=0)
    return {"accuracy": accuracy_score(actual, predicted), "precision": precision, "recall": recall,
            "f1": f1, "labels": LABELS, "confusion_matrix": confusion_matrix(actual, predicted, labels=LABELS).tolist(),
            "report": classification_report(actual, predicted, labels=LABELS, output_dict=True, zero_division=0)}
