import logging
import shutil
from threading import Lock
from uuid import uuid4

import joblib
from fastapi import HTTPException
from sqlalchemy import select

from app.config import DATA, now
from app.database import Session
from app.machine_learning import train_classification, train_regression
from app.machine_learning.data_pipeline import load, source_bytes
from app.machine_learning.visualization import generate
from app.models import Model, TrainingJob

logger = logging.getLogger(__name__)
training_lock = Lock()
job_lock = Lock()
trainers = {"regression": train_regression.train, "classification": train_classification.train}

def queue(db, kind):
    with job_lock:
        if db.scalar(select(TrainingJob.id).where(
                TrainingJob.model_type == kind, TrainingJob.status.in_(("queued", "running")))):
            raise HTTPException(409, f"{kind.title()} training is already queued or running")
        raw = source_bytes()
        job = TrainingJob(model_type=kind, status="queued", progress=0)
        db.add(job)
        db.commit()
        return job, raw

def run(job_id, kind, trees, raw):
    folder = None
    with training_lock, Session() as db:
        job = db.get(TrainingJob, job_id)
        def progress(value):
            job.status = "running"
            job.progress = value
            db.commit()
        try:
            progress(5)
            data, stats = load(raw)
            version = f"{kind}-{uuid4().hex[:12]}"
            folder = DATA / "trained_models" / version
            folder.mkdir(parents=True)
            model, metrics = trainers[kind](data, trees, progress)
            metrics |= {"dataset": stats, "version": version, "trees": trees, "training_seed": 42}
            progress(85)
            joblib.dump(model, folder / "model.joblib", compress=3)
            generate(folder, kind, metrics)
            db.add(Model(model_name="Random Forest", model_type=kind, version=version,
                         file_path=str(folder), metrics=metrics))
            job.status, job.progress, job.completed_at = "completed", 100, now()
            db.commit()
        except Exception as exc:
            db.rollback()
            if folder:
                shutil.rmtree(folder, ignore_errors=True)
            logger.warning("Training job %s failed (%s)", job_id, type(exc).__name__)
            job.status, job.completed_at = "failed", now()
            job.error_message = str(exc) if isinstance(exc, ValueError) else "Training failed. Check the local dataset and artifacts."
            db.commit()
