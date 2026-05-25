from sqlmodel import Session, select

from app.db.models import IngestionStatus, ProcessedRecord, RecordTag
from app.db.repository import PipelineRepository
from app.domain.schemas.ingest import IngestPayload
from app.services.enrichment import EnrichmentService
from app.services.ingestion import IngestionService


def test_enrichment_mock_creates_record_and_tags(test_engine):
    ingestion = IngestionService()
    ingestion.repo.engine = test_engine
    enrichment = EnrichmentService()
    enrichment.repo.engine = test_engine

    result = ingestion.receive(
        IngestPayload(
            source_key="test_fixture",
            external_id="fixture-enrich-001",
            raw_text="Cybersecurity firms released a new open standard for audits.",
            metadata={"title": "Security standard"},
        )
    )
    enrichment.process_log(result.ingestion_log_id)

    with Session(test_engine) as session:
        records = list(session.exec(select(ProcessedRecord)).all())
        assert len(records) == 1
        record = records[0]
        assert record.primary_category in (
            "policy",
            "markets",
            "security",
            "technology",
            "other",
        )
        tags = list(
            session.exec(select(RecordTag).where(RecordTag.record_id == record.id)).all()
        )
        assert len(tags) >= 1

    repo = PipelineRepository(test_engine)
    log = repo.get_ingestion_log(result.ingestion_log_id)
    assert log.status == IngestionStatus.PROCESSED.value
