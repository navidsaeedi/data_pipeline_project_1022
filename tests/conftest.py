import json
import sys
from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import models  # noqa: F401
from app.db.models import DataSource, SourceType


@pytest.fixture
def test_engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(
            DataSource(
                key="test_fixture",
                source_type=SourceType.FIXTURE.value,
                config_json=json.dumps(
                    {"fixture_path": "fixtures/sample_articles.json"}
                ),
                is_active=True,
            )
        )
        session.commit()
    return engine
