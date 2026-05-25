from fastapi import APIRouter
from sqlmodel import Session, select

from app.db.models import DataSource
from app.db.session import engine
from app.domain.schemas.ingest import SourceOut

router = APIRouter()


@router.get("/sources", response_model=list[SourceOut])
def list_sources():
    with Session(engine) as session:
        all_sources = list(session.exec(select(DataSource)).all())
    return [
        SourceOut(
            id=s.id,
            key=s.key,
            source_type=s.source_type,
            is_active=s.is_active,
            cursor=s.cursor,
            config_json=s.config_json,
        )
        for s in all_sources
    ]
