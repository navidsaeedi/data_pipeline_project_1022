from app.core.config import get_settings
from app.providers.gemini_provider import GeminiLLMProvider
from app.providers.llm_base import LLMProvider
from app.providers.mock_provider import MockLLMProvider


def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    if settings.llm_provider == "gemini" and settings.gemini_api_key:
        return GeminiLLMProvider()
    return MockLLMProvider()
