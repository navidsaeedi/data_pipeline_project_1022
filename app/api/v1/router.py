from fastapi import APIRouter

from app.api.v1 import health, ingest, pipeline, records, sources

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router, tags=["health"])
api_router.include_router(ingest.router, tags=["ingest"])
api_router.include_router(records.router, tags=["records"])
api_router.include_router(sources.router, tags=["sources"])
api_router.include_router(pipeline.router, tags=["pipeline"])
