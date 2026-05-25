import re

from bs4 import BeautifulSoup

_HTML_TAG = re.compile(r"<[^>]+>")
_WHITESPACE = re.compile(r"\s+")


class TextNormalizer:
    MAX_LENGTH = 8000

    def clean(self, text: str, content_type: str = "text") -> str:
        if content_type == "html":
            text = BeautifulSoup(text, "html.parser").get_text(separator=" ")
        text = _HTML_TAG.sub(" ", text)
        text = _WHITESPACE.sub(" ", text).strip()
        if len(text) > self.MAX_LENGTH:
            text = text[: self.MAX_LENGTH] + "..."
        return text
