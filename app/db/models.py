from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from sqlmodel import Field, SQLModel, UniqueConstraint


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class IngestionStatus(str, Enum):
    RECEIVED = "received"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    DUPLICATE = "duplicate"


class SourceType(str, Enum):
    FIXTURE = "fixture"
    RSS = "rss"
    TELEGRAM = "telegram"
    REDDIT = "reddit"


class DataSource(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    key: str = Field(index=True, unique=True)
    source_type: str = Field(index=True)
    config_json: str = Field(default="{}")
    is_active: bool = Field(default=True)
    cursor: str = Field(default="")
    created_at: datetime = Field(default_factory=utc_now)


class IngestionLog(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("source_id", "external_id"),)

    id: Optional[int] = Field(default=None, primary_key=True)
    source_id: int = Field(foreign_key="datasource.id", index=True)
    external_id: str = Field(index=True)
    raw_payload: str
    content_hash: str = Field(index=True)
    status: str = Field(default=IngestionStatus.RECEIVED.value, index=True)
    error_message: Optional[str] = None
    received_at: datetime = Field(default_factory=utc_now)


class ProcessedRecord(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    ingestion_log_id: int = Field(foreign_key="ingestionlog.id", unique=True, index=True)
    title: str
    body_normalized: str
    summary: str = ""
    primary_category: str = Field(index=True)
    secondary_category: str = ""
    confidence: float = 0.0
    processed_at: datetime = Field(default_factory=utc_now)


class RecordTag(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    record_id: int = Field(foreign_key="processedrecord.id", index=True)
    tag: str = Field(index=True)
    tag_source: str = Field(default="ai")


class AuditEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    entity_type: str = Field(index=True)
    entity_id: int = Field(index=True)
    action: str
    detail_json: str = Field(default="{}")
    created_at: datetime = Field(default_factory=utc_now)
