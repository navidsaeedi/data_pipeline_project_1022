import hashlib
import json
from datetime import datetime

from sqlmodel import Session, select

from app.db.models import (
    AuditEvent,
    DataSource,
    IngestionLog,
    IngestionStatus,
    ProcessedRecord,
    RecordTag,
)
from app.db.session import engine


class PipelineRepository:
    def __init__(self, db_engine=engine):
        self.engine = db_engine

    def get_active_sources(self) -> list[DataSource]:
        with Session(self.engine) as session:
            return list(
                session.exec(
                    select(DataSource).where(DataSource.is_active == True)  # noqa: E712
                ).all()
            )

    def get_source_by_key(self, key: str) -> DataSource | None:
        with Session(self.engine) as session:
            return session.exec(select(DataSource).where(DataSource.key == key)).first()

    def get_source_by_id(self, source_id: int) -> DataSource | None:
        with Session(self.engine) as session:
            return session.get(DataSource, source_id)

    def update_source_cursor(self, source_id: int, cursor: str) -> None:
        with Session(self.engine) as session:
            source = session.get(DataSource, source_id)
            if source:
                source.cursor = cursor
                session.add(source)
                session.commit()

    @staticmethod
    def content_hash(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def find_existing_log(self, source_id: int, external_id: str) -> IngestionLog | None:
        with Session(self.engine) as session:
            return session.exec(
                select(IngestionLog).where(
                    IngestionLog.source_id == source_id,
                    IngestionLog.external_id == external_id,
                )
            ).first()

    def create_ingestion_log(
        self,
        source_id: int,
        external_id: str,
        raw_payload: str,
        metadata: dict | None = None,
    ) -> int | None:
        payload = {
            "raw_text": raw_payload,
            "metadata": metadata or {},
        }
        payload_str = json.dumps(payload, default=str)
        existing = self.find_existing_log(source_id, external_id)
        if existing:
            return None

        with Session(self.engine) as session:
            log = IngestionLog(
                source_id=source_id,
                external_id=external_id,
                raw_payload=payload_str,
                content_hash=self.content_hash(raw_payload),
                status=IngestionStatus.RECEIVED.value,
            )
            session.add(log)
            session.commit()
            session.refresh(log)
            log_id = log.id
            self._audit(
                session,
                "ingestion_log",
                log_id,
                "received",
                {"source_id": source_id, "external_id": external_id},
            )
            session.commit()
            return log_id

    def get_ingestion_log(self, log_id: int) -> IngestionLog | None:
        with Session(self.engine) as session:
            return session.get(IngestionLog, log_id)

    def update_ingestion_status(
        self,
        log_id: int,
        status: str,
        error_message: str | None = None,
    ) -> None:
        with Session(self.engine) as session:
            log = session.get(IngestionLog, log_id)
            if not log:
                return
            log.status = status
            log.error_message = error_message
            session.add(log)
            self._audit(session, "ingestion_log", log_id, status, {})
            session.commit()

    def save_processed_record(
        self,
        ingestion_log_id: int,
        title: str,
        body_normalized: str,
        summary: str,
        primary_category: str,
        secondary_category: str,
        confidence: float,
        tags: list[str],
    ) -> ProcessedRecord:
        with Session(self.engine) as session:
            record = ProcessedRecord(
                ingestion_log_id=ingestion_log_id,
                title=title,
                body_normalized=body_normalized,
                summary=summary,
                primary_category=primary_category,
                secondary_category=secondary_category,
                confidence=confidence,
            )
            session.add(record)
            session.commit()
            session.refresh(record)
            for tag in tags:
                session.add(
                    RecordTag(record_id=record.id, tag=tag, tag_source="ai")
                )
            self._audit(
                session,
                "processed_record",
                record.id,
                "enriched",
                {"tags": tags, "category": primary_category},
            )
            session.commit()
            return record

    def list_records(
        self,
        category: str | None = None,
        tag: str | None = None,
        source_key: str | None = None,
        since: datetime | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ProcessedRecord]:
        with Session(self.engine) as session:
            stmt = select(ProcessedRecord)
            if category:
                stmt = stmt.where(ProcessedRecord.primary_category == category)
            if since:
                stmt = stmt.where(ProcessedRecord.processed_at >= since)
            records = list(
                session.exec(
                    stmt.order_by(ProcessedRecord.processed_at.desc())
                    .offset(offset)
                    .limit(limit)
                ).all()
            )
            if tag:
                tagged_ids = {
                    t.record_id
                    for t in session.exec(
                        select(RecordTag).where(RecordTag.tag == tag)
                    ).all()
                }
                records = [r for r in records if r.id in tagged_ids]
            if source_key:
                source = session.exec(
                    select(DataSource).where(DataSource.key == source_key)
                ).first()
                if source:
                    log_ids = {
                        l.id
                        for l in session.exec(
                            select(IngestionLog).where(
                                IngestionLog.source_id == source.id
                            )
                        ).all()
                    }
                    records = [r for r in records if r.ingestion_log_id in log_ids]
            return records

    def get_record_with_details(self, record_id: int) -> dict | None:
        with Session(self.engine) as session:
            record = session.get(ProcessedRecord, record_id)
            if not record:
                return None
            tags = list(
                session.exec(
                    select(RecordTag).where(RecordTag.record_id == record_id)
                ).all()
            )
            log = session.get(IngestionLog, record.ingestion_log_id)
            source = session.get(DataSource, log.source_id) if log else None
            all_audits = list(
                session.exec(select(AuditEvent).order_by(AuditEvent.created_at)).all()
            )
            related_ids = {record.id, record.ingestion_log_id}
            related_audits = [
                a
                for a in all_audits
                if a.entity_id in related_ids
                and a.entity_type in ("ingestion_log", "processed_record")
            ]
            return {
                "record": record,
                "tags": tags,
                "ingestion_log": log,
                "source": source,
                "audit_trail": related_audits,
            }

    def _audit(
        self,
        session: Session,
        entity_type: str,
        entity_id: int,
        action: str,
        detail: dict,
    ) -> None:
        session.add(
            AuditEvent(
                entity_type=entity_type,
                entity_id=entity_id,
                action=action,
                detail_json=json.dumps(detail, default=str),
            )
        )
