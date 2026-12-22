from pathlib import Path

import joblib
from fastapi import HTTPException
from sqlalchemy import select

from app.models import Model, Prediction
from app.machine_learning.feature_engineering import recursive

def latest_model(db, kind):
    model = db.scalar(select(Model).where(Model.model_type == kind, Model.status == "ready")
                      .order_by(Model.id.desc()))
    if not model:
        raise HTTPException(409, f"Train the {kind} model first")
    return model

def run_prediction(db, kind, options, save=True):
    entry = latest_model(db, kind)
    folder = Path(entry.file_path)
    if not (folder / "model.joblib").is_file():
        raise HTTPException(409, "Model artifact is missing. Retrain the model.")
    model = joblib.load(folder / "model.joblib")
    if kind == "regression":
        rows = recursive(model["estimator"], model["history"], options["days"])
        total = sum(item["predicted"] for item in rows)
        result = {"rows": rows, "total": total, "average": round(total / len(rows), 2), "version": entry.version}
    else:
        features = model["features"]
        if options.get("product_id"):
            features = features.loc[features.index == options["product_id"]]
        if features.empty:
            raise HTTPException(404, "Product is absent from this model's dataset")
        estimator = model["estimator"]
        rows = [{"product_id": int(index), "product_name": model["names"][index],
                 "prediction": str(label), "probability": round(float(scores.max()), 4),
                 "probabilities": dict(zip(estimator.classes_.tolist(), scores.tolist()))}
                for index, label, scores in zip(features.index, estimator.predict(features),
                                                estimator.predict_proba(features))]
        result = {"rows": rows, "version": entry.version}
    if save:
        db.add(Prediction(model_id=entry.id, prediction_type=kind, input_data=options, prediction_result=result))
        db.commit()
    return result
