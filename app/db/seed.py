import json

from sqlmodel import Session, select

from app.db.models import DataSource, SourceType
from app.db.session import engine, init_db


def seed_sources() -> None:
    init_db()
    defaults = [
        {
            "key": "demo_fixture",
            "source_type": SourceType.FIXTURE.value,
            "config_json": json.dumps({"fixture_path": "fixtures/sample_articles.json"}),
            "is_active": True,
        },
        {
            "key": "bbc_tech_rss",
            "source_type": SourceType.RSS.value,
            "config_json": json.dumps(
                {"feed_url": "https://feeds.bbci.co.uk/news/technology/rss.xml"}
            ),
            "is_active": True,
        },
        {
            "key": "demo_telegram",
            "source_type": SourceType.TELEGRAM.value,
            "config_json": json.dumps({"channel_handle": "bbcnews"}),
            "is_active": False,
        },
        {
            "key": "demo_reddit",
            "source_type": SourceType.REDDIT.value,
            "config_json": json.dumps(
                {"subreddit": "technology", "sort": "hot", "limit": 10}
            ),
            "is_active": False,
        },
    ]
    with Session(engine) as session:
        for row in defaults:
            existing = session.exec(
                select(DataSource).where(DataSource.key == row["key"])
            ).first()
            if existing:
                continue
            session.add(DataSource(**row))
        session.commit()


if __name__ == "__main__":
    seed_sources()
    print("Seed data applied.")
