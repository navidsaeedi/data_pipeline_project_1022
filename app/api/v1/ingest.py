from fastapi import APIRouter, BackgroundTasks

from app.domain.schemas.ingest import (
    BatchIngestPayload,
    BatchIngestResponse,
    IngestPayload,
    IngestResponse,
)
from app.services.enrichment import EnrichmentService
from app.services.ingestion import IngestionService

router = APIRouter()
ingestion_service = IngestionService()
enrichment_service = EnrichmentService()


@router.post("/ingest", response_model=IngestResponse)
def ingest_one(payload: IngestPayload, background_tasks: BackgroundTasks):
    result = ingestion_service.receive(payload)
    if result.ingestion_log_id:
        log_id = result.ingestion_log_id
        background_tasks.add_task(enrichment_service.process_log, log_id)
    return result


@router.post("/ingest/batch", response_model=BatchIngestResponse)
def ingest_batch(payload: BatchIngestPayload, background_tasks: BackgroundTasks):
    results: list[IngestResponse] = []
    succeeded = failed = duplicates = 0
    for item in payload.items:
        result = ingestion_service.receive(item)
        results.append(result)
        if result.status == "duplicate":
            duplicates += 1
        elif result.ingestion_log_id:
            succeeded += 1
            log_id = result.ingestion_log_id
            background_tasks.add_task(enrichment_service.process_log, log_id)
        else:
            failed += 1
    return BatchIngestResponse(
        succeeded=succeeded,
        failed=failed,
        duplicates=duplicates,
        results=results,
    )
