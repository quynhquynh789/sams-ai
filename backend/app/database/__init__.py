from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import ROOT, setting

class Base(DeclarativeBase):
    pass

url = setting("DATABASE_URL", "sqlite:///" + (ROOT / "sams_ai.db").as_posix())
engine = create_engine(url, pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)

if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, record):
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")

def session():
    with Session() as db:
        yield db
