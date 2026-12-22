import os
import tempfile
from pathlib import Path

import pytest

sandbox = tempfile.TemporaryDirectory(prefix="sams-tests-")
root = Path(sandbox.name)
os.environ["DATABASE_URL"] = "sqlite:///" + (root / "test.db").as_posix()
os.environ["MPLCONFIGDIR"] = str(root / "matplotlib")
os.environ["GEMINI_API_KEY"] = ""
os.environ["GEMINI_MODEL"] = ""
os.environ["ALLOW_GEMINI_BUSINESS_DATA"] = "false"

from fastapi.testclient import TestClient
from app import config
config.DATA = root / "data"

from app.database import Base, Session, engine
from app.main import app
from app.middleware.auth import hasher
from app.models import User

@pytest.fixture(scope="session")
def client():
    Base.metadata.create_all(engine)
    with Session() as db:
        for role in ("admin", "manager"):
            db.add(User(username=role, email=f"{role}@test.local", role=role, password_hash=hasher.hash("test-retail-123")))
        db.commit()
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()

@pytest.fixture
def login(client):
    def authenticate(role="admin", password="test-retail-123"):
        response = client.post("/api/v1/auth/login", json={"username": role, "password": password})
        assert response.status_code == 200, response.text
        return {"Authorization": "Bearer " + response.json()["data"]["access_token"]}
    return authenticate
