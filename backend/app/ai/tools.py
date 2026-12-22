from app.machine_learning.data_pipeline import overview
from app.machine_learning.prediction import latest_model, run_prediction
from app.services import retail

def totals(db, key, start, end):
    result = retail.summary(db, start, end)
    return {key: result[key], "start": result["start"], "end": result["end"], "currency": "VND"}

def inventory_counts(db):
    return {mode: retail.inventory(db, mode, limit=1)["total"] for mode in ("all", "low", "out")}

def model_metrics(db, kind):
    metrics = latest_model(db, kind).metrics
    return {key: metrics[key] for key in ("version", "test", "baseline", "train_samples", "test_samples")}
