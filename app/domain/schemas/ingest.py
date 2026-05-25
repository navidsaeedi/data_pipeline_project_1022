from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class IngestPayload(BaseModel):
    source_key: str
    external_id: str
    raw_text: str
    content_type: Literal["text", "html", "media_metadata"] = "text"
    metadata: dict[str, Any] = Field(default_factory=dict)


class BatchIngestPayload(BaseModel):
    items: list[IngestPayload]


class IngestResponse(BaseModel):
    ingestion_log_id: int | None
    status: str
    message: str


class BatchIngestResponse(BaseModel):
    succeeded: int
    failed: int
    duplicates: int
    results: list[IngestResponse]


class RecordSummary(BaseModel):
    id: int
    title: str
    summary: str
    primary_category: str
    secondary_category: str
    confidence: float
    processed_at: datetime
    tags: list[str] = Field(default_factory=list)
    source_key: str | None = None


class RecordDetail(BaseModel):
    record: RecordSummary
    body_normalized: str
    ingestion_log_id: int
    external_id: str | None = None
    audit_trail: list[dict[str, Any]] = Field(default_factory=list)


class SourceOut(BaseModel):
    id: int
    key: str
    source_type: str
    is_active: bool
    cursor: str
    config_json: str


class PipelineRunSummary(BaseModel):
    sources_run: int
    packets_scraped: int
    ingested: int
    duplicates: int
    errors: list[str] = Field(default_factory=list)
