from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

from app.core.config import get_settings
from app.db import models  # noqa: F401

_settings = get_settings()
_db_path = _settings.database_url.replace("sqlite:///", "")
if _db_path and not _db_path.startswith(":"):
    Path(_db_path).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(_settings.database_url, echo=_settings.debug)


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
