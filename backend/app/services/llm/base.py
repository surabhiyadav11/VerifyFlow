from abc import ABC, abstractmethod
from typing import Any


class LLMProvider(ABC):
    @abstractmethod
    def extract_fields(self, redacted_ocr_text: str, prompt: str) -> dict[str, Any]:
        raise NotImplementedError

