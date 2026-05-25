import json

from app.db.models import IngestionStatus
from app.db.repository import PipelineRepository
from app.providers.factory import get_llm_provider
from app.services.text_normalizer import TextNormalizer


class EnrichmentService:
    def __init__(self, repo: PipelineRepository | None = None):
        self.repo = repo or PipelineRepository()
        self.normalizer = TextNormalizer()
        self.llm = get_llm_provider()

    def process_log(self, ingestion_log_id: int) -> None:
        log = self.repo.get_ingestion_log(ingestion_log_id)
        if not log:
            return

        self.repo.update_ingestion_status(
            ingestion_log_id, IngestionStatus.PROCESSING.value
        )
        try:
            payload = json.loads(log.raw_payload)
            raw_text = payload.get("raw_text", "")
            metadata = payload.get("metadata", {})
            content_type = metadata.get("content_type", "text")
            title_hint = metadata.get("title", "")

            normalized = self.normalizer.clean(raw_text, content_type)
            result = self.llm.classify(normalized, title_hint=title_hint)

            self.repo.save_processed_record(
                ingestion_log_id=ingestion_log_id,
                title=result.get("title", title_hint or "Untitled"),
                body_normalized=normalized,
                summary=result.get("summary", ""),
                primary_category=result.get("primary_category", "other"),
                secondary_category=result.get("secondary_category", ""),
                confidence=float(result.get("confidence", 0.0)),
                tags=result.get("tags", []),
            )
            self.repo.update_ingestion_status(
                ingestion_log_id, IngestionStatus.PROCESSED.value
            )
        except Exception as exc:
            self.repo.update_ingestion_status(
                ingestion_log_id,
                IngestionStatus.FAILED.value,
                error_message=str(exc),
            )
            raise
