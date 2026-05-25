from app.db.models import IngestionStatus
from app.db.repository import PipelineRepository
from app.domain.schemas.ingest import IngestPayload, IngestResponse


class IngestionService:
    def __init__(self, repo: PipelineRepository | None = None):
        self.repo = repo or PipelineRepository()

    def receive(self, payload: IngestPayload) -> IngestResponse:
        source = self.repo.get_source_by_key(payload.source_key)
        if not source:
            return IngestResponse(
                ingestion_log_id=None,
                status="failed",
                message=f"Unknown source_key: {payload.source_key}",
            )

        log_id = self.repo.create_ingestion_log(
            source_id=source.id,
            external_id=payload.external_id,
            raw_payload=payload.raw_text,
            metadata={
                **payload.metadata,
                "content_type": payload.content_type,
            },
        )
        if log_id is None:
            return IngestResponse(
                ingestion_log_id=None,
                status=IngestionStatus.DUPLICATE.value,
                message="Duplicate external_id for source",
            )
        return IngestResponse(
            ingestion_log_id=log_id,
            status=IngestionStatus.RECEIVED.value,
            message="Ingested successfully",
        )
