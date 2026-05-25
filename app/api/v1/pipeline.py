from fastapi import APIRouter, BackgroundTasks

from app.domain.schemas.ingest import PipelineRunSummary
from app.services.pipeline_runner import PipelineRunner

router = APIRouter()


@router.post("/pipeline/run", response_model=PipelineRunSummary)
async def run_pipeline(background_tasks: BackgroundTasks):
    runner = PipelineRunner()
    return await runner.run(background_tasks=background_tasks)
