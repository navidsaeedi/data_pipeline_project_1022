import json
import logging

from fastapi import BackgroundTasks

from app.core.config import get_settings
from app.db.models import SourceType
from app.db.repository import PipelineRepository
from app.domain.schemas.ingest import IngestPayload, PipelineRunSummary
from app.services.enrichment import EnrichmentService
from app.services.ingestion import IngestionService
from scrapers.fixture_scraper import FixtureScraper
from scrapers.reddit_scraper import RedditScraper
from scrapers.rss_scraper import RssScraper
from scrapers.telegram_scraper import TelegramScraper

logger = logging.getLogger(__name__)

SCRAPER_MAP = {
    SourceType.FIXTURE.value: FixtureScraper(),
    SourceType.RSS.value: RssScraper(),
    SourceType.TELEGRAM.value: TelegramScraper(),
    SourceType.REDDIT.value: RedditScraper(),
}


class PipelineRunner:
    def __init__(self, repo: PipelineRepository | None = None):
        self.repo = repo or PipelineRepository()
        self.ingestion = IngestionService(self.repo)
        self.enrichment = EnrichmentService(self.repo)
        self.settings = get_settings()

    async def run(
        self, background_tasks: BackgroundTasks | None = None
    ) -> PipelineRunSummary:
        sources = self.repo.get_active_sources()
        summary = PipelineRunSummary(
            sources_run=0,
            packets_scraped=0,
            ingested=0,
            duplicates=0,
        )

        for source in sources:
            if source.source_type == SourceType.TELEGRAM.value:
                if not self.settings.has_telegram_creds:
                    summary.errors.append(
                        f"Skipped {source.key}: Telegram credentials not configured"
                    )
                    continue
            if source.source_type == SourceType.REDDIT.value:
                if not self.settings.has_reddit_creds:
                    summary.errors.append(
                        f"Skipped {source.key}: Reddit credentials not configured"
                    )
                    continue

            scraper = SCRAPER_MAP.get(source.source_type)
            if not scraper:
                summary.errors.append(
                    f"No scraper for source_type={source.source_type}"
                )
                continue

            try:
                packets = await scraper.scrape(source)
            except Exception as exc:
                summary.errors.append(f"{source.key}: scrape failed — {exc}")
                logger.exception("Scrape failed for %s", source.key)
                continue

            summary.sources_run += 1
            summary.packets_scraped += len(packets)

            new_cursor = getattr(source, "_new_cursor", None)
            if new_cursor:
                self.repo.update_source_cursor(source.id, new_cursor)

            for packet in packets:
                result = self.ingestion.receive(
                    IngestPayload(
                        source_key=packet.source_key,
                        external_id=packet.external_id,
                        raw_text=packet.raw_text,
                        content_type=packet.content_type,
                        metadata=packet.metadata,
                    )
                )
                if result.status == "duplicate":
                    summary.duplicates += 1
                    continue
                if result.ingestion_log_id:
                    summary.ingested += 1
                    if background_tasks is not None:
                        log_id = result.ingestion_log_id
                        background_tasks.add_task(
                            self._enrich_background, log_id
                        )
                    else:
                        self.enrichment.process_log(result.ingestion_log_id)

        return summary

    def _enrich_background(self, ingestion_log_id: int) -> None:
        try:
            self.enrichment.process_log(ingestion_log_id)
        except Exception:
            logger.exception("Enrichment failed for log %s", ingestion_log_id)
