from pathlib import Path
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.database import session
from app.machine_learning import data_pipeline as pipeline
from app.machine_learning.prediction import latest_model, run_prediction
from app.machine_learning.preprocessing import MAX_BYTES
from app.middleware.auth import admin, current_user
from app.models import Model, Prediction, TrainingJob
from app.services import datasets, retail, training

Kind = Literal["regression", "classification"]
router = APIRouter(dependencies=[Depends(current_user)], tags=["Dataset and ML"])

class TrainingInput(BaseModel):
    trees: int = Field(default=80, ge=20, le=300)

class ForecastInput(BaseModel):
    days: int = Field(default=7, ge=1, le=30)

class ClassificationInput(BaseModel):
    product_id: int | None = Field(default=None, gt=0)

@router.get("/datasets")
@router.get("/datasets/statistics")
def overview():
    return pipeline.overview()

@router.get("/datasets/preview")
def preview():
    data, stats = pipeline.load()
    return {"statistics": stats, "rows": data.head(25).assign(date=lambda frame: frame.date.dt.strftime("%Y-%m-%d"))
            .to_dict(orient="records")}

def csv_bytes(file):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(415, "Only .csv files are accepted")
    raw = file.file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, "CSV exceeds 12 MiB")
    return raw

@router.post("/datasets/upload", dependencies=[Depends(admin)])
def upload(file: UploadFile = File()):
    return pipeline.save_source(csv_bytes(file))

@router.post("/datasets/validate", dependencies=[Depends(admin)])
def validate(file: UploadFile | None = File(default=None)):
    return pipeline.load(csv_bytes(file) if file else None)[1]

@router.post("/datasets/generate", dependencies=[Depends(admin)])
def generate(db=Depends(session)):
    return datasets.generate(db)

@router.post("/datasets/pipeline", dependencies=[Depends(admin)])
def process():
    return pipeline.run()

@router.get("/datasets/download")
def download():
    pipeline.source_bytes()
    return FileResponse(pipeline.SOURCE, filename="transactions.csv", media_type="text/csv")

@router.post("/ml/train/{kind}", status_code=202, dependencies=[Depends(admin)])
def train(kind: Kind, tasks: BackgroundTasks, payload: TrainingInput | None = None, db=Depends(session)):
    job, raw = training.queue(db, kind)
    tasks.add_task(training.run, job.id, kind, (payload or TrainingInput()).trees, raw)
    return {"id": job.id, "status": job.status}

@router.get("/ml/training-jobs/{item_id}")
def status(item_id: int, db=Depends(session)):
    return retail.row(retail.find(db, TrainingJob, item_id))

@router.get("/ml/models")
def models(db=Depends(session)):
    return [retail.row(item, ("file_path",)) for item in db.scalars(select(Model).order_by(Model.id.desc()).limit(25))]

@router.get("/ml/models/{item_id}")
def model(item_id: int, db=Depends(session)):
    return retail.row(retail.find(db, Model, item_id), ("file_path",))

@router.get("/ml/metrics/{kind}")
def metrics(kind: Kind, db=Depends(session)):
    return latest_model(db, kind).metrics

@router.post("/ml/predict/sales")
def predict_sales(payload: ForecastInput, db=Depends(session)):
    return run_prediction(db, "regression", payload.model_dump())

@router.post("/ml/predict/classification")
def predict_classification(payload: ClassificationInput, db=Depends(session)):
    return run_prediction(db, "classification", payload.model_dump())

@router.get("/ml/predictions/history")
def history(db=Depends(session)):
    return [retail.row(item) for item in db.scalars(select(Prediction).order_by(Prediction.id.desc()).limit(50))]

@router.get("/ml/feature-importance")
def importance(kind: Kind = "regression", db=Depends(session)):
    return latest_model(db, kind).metrics["feature_importance"]

@router.get("/ml/charts/{name}")
def artifact(name: Literal["regression_metrics.json", "classification_metrics.json", "actual_vs_predicted.png",
                           "sales_forecast.png", "confusion_matrix.png", "feature_importance.png",
                           "classification_report.csv"], kind: Kind | None = None, db=Depends(session)):
    if kind is None:
        kind = "classification" if name in {"classification_metrics.json", "confusion_matrix.png",
                                            "classification_report.csv"} else "regression"
    path = Path(latest_model(db, kind).file_path) / name
    if not path.is_file():
        raise HTTPException(404, "Artifact not found")
    return FileResponse(path, filename=name)
