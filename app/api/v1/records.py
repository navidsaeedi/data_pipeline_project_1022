import json
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query

from app.db.repository import PipelineRepository
from app.domain.schemas.ingest import RecordDetail, RecordSummary

router = APIRouter()
repo = PipelineRepository()


@router.get("/records", response_model=list[RecordSummary])
def list_records(
    category: str | None = None,
    tag: str | None = None,
    source_key: str | None = None,
    since: datetime | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
):
    records = repo.list_records(
        category=category,
        tag=tag,
        source_key=source_key,
        since=since,
        limit=limit,
        offset=offset,
    )
    out: list[RecordSummary] = []
    for record in records:
        details = repo.get_record_with_details(record.id)
        tags = [t.tag for t in details["tags"]] if details else []
        source_key_val = details["source"].key if details and details.get("source") else None
        out.append(
            RecordSummary(
                id=record.id,
                title=record.title,
                summary=record.summary,
                primary_category=record.primary_category,
                secondary_category=record.secondary_category,
                confidence=record.confidence,
                processed_at=record.processed_at,
                tags=tags,
                source_key=source_key_val,
            )
        )
    return out


@router.get("/records/{record_id}", response_model=RecordDetail)
def get_record(record_id: int):
    details = repo.get_record_with_details(record_id)
    if not details:
        raise HTTPException(status_code=404, detail="Record not found")
    record = details["record"]
    log = details["ingestion_log"]
    return RecordDetail(
        record=RecordSummary(
            id=record.id,
            title=record.title,
            summary=record.summary,
            primary_category=record.primary_category,
            secondary_category=record.secondary_category,
            confidence=record.confidence,
            processed_at=record.processed_at,
            tags=[t.tag for t in details["tags"]],
            source_key=details["source"].key if details.get("source") else None,
        ),
        body_normalized=record.body_normalized,
        ingestion_log_id=record.ingestion_log_id,
        external_id=log.external_id if log else None,
        audit_trail=[
            {
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "action": a.action,
                "detail": json.loads(a.detail_json),
                "created_at": a.created_at.isoformat(),
            }
            for a in details["audit_trail"]
        ],
    )
