import json
import time
from typing import Any

from google import genai
from google.genai import types

from app.core.config import get_settings


class GeminiLLMProvider:
    def __init__(self):
        settings = get_settings()
        self.client = genai.Client(api_key=settings.gemini_api_key)
        self.model = settings.gemini_model
        self.system_prompt = """
        You classify ingested text for a BI data pipeline.
        Return ONLY valid JSON with keys:
        title, summary, primary_category, secondary_category, tags (array), confidence (0-1).
        primary_category must be one of: policy, markets, security, technology, other.
        """

    def classify(self, text: str, title_hint: str = "") -> dict[str, Any]:
        prompt = f"Title hint: {title_hint}\n\nText:\n{text}"
        for attempt in range(3):
            try:
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=self.system_prompt,
                        temperature=0.2,
                        response_mime_type="application/json",
                    ),
                )
                data = json.loads(response.text or "{}")
                data.setdefault("tags", [])
                data.setdefault("confidence", 0.5)
                return data
            except Exception as exc:
                if attempt < 2 and ("503" in str(exc) or "UNAVAILABLE" in str(exc)):
                    time.sleep(2**attempt)
                    continue
                raise
        return {}
