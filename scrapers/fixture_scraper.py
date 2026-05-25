import json
from pathlib import Path

from app.core.config import PROJECT_ROOT
from scrapers.base import ScrapePacket


class FixtureScraper:
    async def scrape(self, source) -> list[ScrapePacket]:
        config = json.loads(source.config_json)
        rel_path = config.get("fixture_path", "fixtures/sample_articles.json")
        path = PROJECT_ROOT / rel_path
        if not path.exists():
            return []

        articles = json.loads(path.read_text(encoding="utf-8"))
        packets: list[ScrapePacket] = []
        for item in articles:
            body = item.get("body", "")
            title = item.get("title", "")
            packets.append(
                ScrapePacket(
                    source_key=source.key,
                    external_id=str(item.get("id", title)),
                    content_type="text",
                    raw_text=f"{title}\n\n{body}".strip(),
                    metadata={"title": title, **item.get("metadata", {})},
                )
            )
        return packets
