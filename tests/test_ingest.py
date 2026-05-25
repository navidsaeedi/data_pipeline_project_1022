import json

from sqlmodel import Session

from app.db.models import IngestionLog, IngestionStatus
from app.domain.schemas.ingest import IngestPayload
from app.services.ingestion import IngestionService


def test_ingest_creates_log(test_engine):
    service = IngestionService()
    service.repo.engine = test_engine

    result = service.receive(
        IngestPayload(
            source_key="test_fixture",
            external_id="fixture-001",
            raw_text="Sample article body for ingestion test.",
            metadata={"title": "Test"},
        )
    )
    assert result.status == IngestionStatus.RECEIVED.value
    assert result.ingestion_log_id is not None

    with Session(test_engine) as session:
        log = session.get(IngestionLog, result.ingestion_log_id)
        assert log is not None
        payload = json.loads(log.raw_payload)
        assert "Sample article" in payload["raw_text"]


def test_ingest_duplicate(test_engine):
    service = IngestionService()
    service.repo.engine = test_engine
    payload = IngestPayload(
        source_key="test_fixture",
        external_id="fixture-dup",
        raw_text="Duplicate test",
    )
    first = service.receive(payload)
    second = service.receive(payload)
    assert first.ingestion_log_id is not None
    assert second.status == IngestionStatus.DUPLICATE.value
