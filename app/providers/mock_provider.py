import hashlib
from typing import Any


class MockLLMProvider:
    """Deterministic enrichment for offline demos and CI."""

    def classify(self, text: str, title_hint: str = "") -> dict[str, Any]:
        digest = hashlib.md5(text.encode()).hexdigest()
        categories = ["policy", "markets", "security", "technology", "other"]
        primary = categories[int(digest[:2], 16) % len(categories)]
        title = title_hint or text[:80].split(".")[0].strip() or "Untitled item"
        return {
            "title": title[:200],
            "summary": text[:300] if len(text) > 300 else text,
            "primary_category": primary,
            "secondary_category": f"{primary}-sub",
            "tags": [primary, "automated", "demo"],
            "confidence": 0.85,
        }
