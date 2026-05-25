"""CLI entry: python -m pipelines.run_once"""

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db.seed import seed_sources
from app.db.session import init_db
from app.services.pipeline_runner import PipelineRunner


async def main() -> None:
    init_db()
    seed_sources()
    runner = PipelineRunner()
    summary = await runner.run(background_tasks=None)
    print("Pipeline run complete:")
    print(f"  sources_run={summary.sources_run}")
    print(f"  packets_scraped={summary.packets_scraped}")
    print(f"  ingested={summary.ingested}")
    print(f"  duplicates={summary.duplicates}")
    if summary.errors:
        print("  errors:")
        for err in summary.errors:
            print(f"    - {err}")


if __name__ == "__main__":
    asyncio.run(main())
