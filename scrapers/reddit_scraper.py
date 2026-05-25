import json

import praw

from app.core.config import get_settings
from scrapers.base import ScrapePacket


class RedditScraper:
    async def scrape(self, source) -> list[ScrapePacket]:
        settings = get_settings()
        if not settings.has_reddit_creds:
            return []

        config = json.loads(source.config_json)
        subreddit_name = config.get("subreddit", "technology")
        sort = config.get("sort", "hot")
        limit = int(config.get("limit", 10))
        cursor = source.cursor or ""

        reddit = praw.Reddit(
            client_id=settings.reddit_client_id,
            client_secret=settings.reddit_client_secret,
            user_agent=settings.reddit_user_agent,
        )
        sub = reddit.subreddit(subreddit_name)
        fetcher = getattr(sub, sort, sub.hot)
        packets: list[ScrapePacket] = []
        newest_id = cursor

        for submission in fetcher(limit=limit):
            if cursor and submission.id <= cursor:
                continue
            body = submission.selftext or submission.title
            packets.append(
                ScrapePacket(
                    source_key=source.key,
                    external_id=submission.id,
                    content_type="text",
                    raw_text=body,
                    metadata={
                        "title": submission.title,
                        "subreddit": subreddit_name,
                        "url": submission.url,
                        "score": submission.score,
                    },
                )
            )
            if submission.id > newest_id:
                newest_id = submission.id

        if newest_id and newest_id != cursor:
            source._new_cursor = newest_id
        return packets
