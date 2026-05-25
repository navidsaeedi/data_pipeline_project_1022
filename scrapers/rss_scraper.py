import json
from datetime import datetime

import feedparser
from tenacity import retry, stop_after_attempt, wait_exponential

from scrapers.base import ScrapePacket


class RssScraper:
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    def _fetch_feed(self, url: str):
        return feedparser.parse(url)

    async def scrape(self, source) -> list[ScrapePacket]:
        config = json.loads(source.config_json)
        feed_url = config.get("feed_url")
        if not feed_url:
            return []

        try:
            feed = self._fetch_feed(feed_url)
        except Exception:
            return []

        cursor = source.cursor or ""
        packets: list[ScrapePacket] = []
        newest_id = cursor

        for entry in feed.entries[:20]:
            entry_id = entry.get("id") or entry.get("link", "")
            if cursor and entry_id <= cursor:
                continue
            published = entry.get("published_parsed")
            published_at = (
                datetime(*published[:6]).isoformat() if published else None
            )
            title = entry.get("title", "")
            summary = entry.get("summary", entry.get("description", ""))
            packets.append(
                ScrapePacket(
                    source_key=source.key,
                    external_id=entry_id,
                    content_type="html",
                    raw_text=f"{title}\n\n{summary}",
                    metadata={
                        "title": title,
                        "link": entry.get("link"),
                        "published_at": published_at,
                    },
                )
            )
            if entry_id > newest_id:
                newest_id = entry_id

        if newest_id and newest_id != cursor:
            source._new_cursor = newest_id  # noqa: SLF001 — passed back by runner
        return packets
