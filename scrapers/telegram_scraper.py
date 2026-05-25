import json

from app.core.config import get_settings
from scrapers.base import ScrapePacket


class TelegramScraper:
    async def scrape(self, source) -> list[ScrapePacket]:
        settings = get_settings()
        if not settings.has_telegram_creds:
            return []

        config = json.loads(source.config_json)
        handle = config.get("channel_handle", "")
        if not handle:
            return []

        from telethon import TelegramClient

        api_id = int(settings.telegram_api_id)
        api_hash = settings.telegram_api_hash
        from app.core.config import PROJECT_ROOT

        session_path = str(PROJECT_ROOT / "data" / "telegram_session")
        client = TelegramClient(session_path, api_id, api_hash)
        packets: list[ScrapePacket] = []
        min_id = int(source.cursor or "0")

        await client.start()
        try:
            async for message in client.iter_messages(handle, min_id=min_id, limit=50):
                if not message.text:
                    continue
                packets.append(
                    ScrapePacket(
                        source_key=source.key,
                        external_id=str(message.id),
                        content_type="text",
                        raw_text=message.text,
                        metadata={
                            "channel": handle,
                            "published_at": message.date.isoformat()
                            if message.date
                            else None,
                        },
                    )
                )
            if packets:
                source._new_cursor = str(max(int(p.external_id) for p in packets))
        finally:
            await client.disconnect()

        return packets
