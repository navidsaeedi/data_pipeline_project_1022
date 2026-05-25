# Automated Data Pipeline — Portfolio Demo

End-to-end data processing pipeline: **scrape → ingest → classify → store** with zero manual steps. Built for portfolio demonstration of FastAPI, SQLModel, web scraping, and AI enrichment.

## Problem solved

Manual copy-paste across fragmented external channels (text feeds, social platforms, structured sources) caused stale reporting and no single BI source of truth. This system automates aggregation, validation, AI tagging, and storage in a query-ready relational schema.

## Stack

- **Python 3.11+**
- **FastAPI** — async ingestion gateway
- **SQLModel** — normalized schema with audit lineage
- **Scrapers** — fixture (offline), RSS, Telegram (Telethon), Reddit (PRAW)
- **AI** — mock LLM (default) or Gemini API

## Architecture

```mermaid
flowchart LR
  subgraph extract [Extraction]
    RSS[RssScraper]
    Mock[FixtureScraper]
    TG[TelegramScraper]
    RD[RedditScraper]
  end
  subgraph api [FastAPI]
    Ingest[POST_ingest]
    Run[POST_pipeline_run]
    Query[GET_records]
  end
  subgraph store [SQLModel]
    Log[IngestionLog]
    Proc[ProcessedRecord]
    Tags[RecordTag]
    Audit[AuditEvent]
  end
  RSS --> Ingest
  Mock --> Ingest
  TG --> Ingest
  RD --> Ingest
  Ingest --> Log --> Proc
  Proc --> Query
```

## Data sources

| Source | Always runs? | Credentials |
|--------|--------------|-------------|
| Fixture (offline) | Yes | None |
| RSS | Yes (if configured) | None |
| Telegram | When active + creds | `TELEGRAM_API_ID`, `TELEGRAM_API_HASH` |
| Reddit | When active + creds | `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USER_AGENT` |

## Quickstart

```bash
cd ~/Desktop/pipeline_project
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# Run pipeline once (fixture + RSS; sync enrichment)
python -m pipelines.run_once

# Start API
uvicorn app.main:app --reload
```

### API examples

```bash
# Full scrape + ingest + async enrichment
curl -X POST http://127.0.0.1:8000/api/v1/pipeline/run

# Manual ingest
curl -X POST http://127.0.0.1:8000/api/v1/ingest \
  -H "Content-Type: application/json" \
  -d '{"source_key":"demo_fixture","external_id":"manual-1","raw_text":"Sample text"}'

# BI query
curl "http://127.0.0.1:8000/api/v1/records?category=technology&limit=10"
```

OpenAPI docs: http://127.0.0.1:8000/docs

## Database tables

- `DataSource` — registered channels (fixture, rss, telegram, reddit)
- `IngestionLog` — raw receipts + status
- `ProcessedRecord` — BI-ready enriched rows
- `RecordTag` — AI/rule tags
- `AuditEvent` — lineage trail

## Adding a new source

1. Implement `async def scrape(self, source) -> list[ScrapePacket]` in `scrapers/`
2. Register in `SCRAPER_MAP` in `app/services/pipeline_runner.py`
3. Seed a `DataSource` row in `app/db/seed.py`

No changes to ingestion or enrichment core required.

## Tests

```bash
pytest -q
```

## Optional credentials

Copy `.env.example` to `.env` and set:

- `GEMINI_API_KEY` + `LLM_PROVIDER=gemini` for live AI enrichment
- Telegram / Reddit vars to enable social scrapers (set `is_active=True` on those sources)

## Cron / launchd

Run autonomously on a schedule:

```bash
*/30 * * * * cd /path/to/pipeline_project && .venv/bin/python -m pipelines.run_once
```
