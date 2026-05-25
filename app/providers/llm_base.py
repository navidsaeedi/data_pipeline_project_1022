from typing import Any, Protocol


class LLMProvider(Protocol):
    def classify(self, text: str, title_hint: str = "") -> dict[str, Any]: ...
