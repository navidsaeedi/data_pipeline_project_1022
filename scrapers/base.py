from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Literal, Protocol


@dataclass
class ScrapePacket:
    source_key: str
    external_id: str
    content_type: Literal["text", "html", "media_metadata"] = "text"
    raw_text: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    scraped_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class BaseScraper(Protocol):
    async def scrape(self, source) -> list[ScrapePacket]: ...
