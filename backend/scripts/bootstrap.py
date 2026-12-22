import argparse
import secrets

from alembic import command
from alembic.config import Config
from sqlalchemy import select

from app.config import ROOT, setting
from app.database import Session
from app.middleware.auth import hasher
from app.models import Category, User
from app.services.datasets import CATEGORIES, generate
from app.machine_learning import data_pipeline as pipeline
from app.services import training

def main():
    parser = argparse.ArgumentParser(description="Migrate, seed and optionally train SAM'S AI.")
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--train", action="store_true")
    args = parser.parse_args()
    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")
    with Session() as db:
        for username in ("admin", "manager"):
            if not db.scalar(select(User).where(User.username == username)):
                supplied = setting(f"INITIAL_{username.upper()}_PASSWORD")
                password = supplied or secrets.token_urlsafe(16)
                db.add(User(username=username, email=f"{username}@sams.local",
                            password_hash=hasher.hash(password), role=username))
                if not supplied:
                    print(f"Local {username} password (shown once): {password}")
        for name in CATEGORIES:
            if not db.scalar(select(Category).where(Category.name == name)):
                db.add(Category(name=name, description=f"Retail products in {name}"))
        db.commit()
        if args.synthetic and not pipeline.SOURCE.exists():
            stats = generate(db)
            print(f"Synthetic sales lines: {stats['valid_rows']}, calendar days: {stats['days']}")
        if args.train:
            pipeline.run()
            for kind in ("regression", "classification"):
                job, raw = training.queue(db, kind)
                training.run(job.id, kind, 80, raw)
                db.refresh(job)
                if job.status != "completed":
                    raise RuntimeError(job.error_message)
                print(f"{kind.title()} training completed")

if __name__ == "__main__":
    main()
