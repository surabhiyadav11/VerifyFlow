from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from PIL import Image


@dataclass
class OCRWord:
    text: str
    confidence: float
    bbox: tuple[int, int, int, int]


@dataclass
class OCRResult:
    text: str
    words: list[OCRWord] = field(default_factory=list)
    mean_confidence: float = 0.0
    engine: str = "tesseract"


class OCRProvider(ABC):
    @abstractmethod
    def extract_text(self, image: Image.Image) -> OCRResult:
        raise NotImplementedError

    def extract_from_images(self, images: list[Image.Image]) -> OCRResult:
        all_texts: list[str] = []
        all_words: list[OCRWord] = []
        engine_name = "tesseract"

        for img in images:
            res = self.extract_text(img)
            engine_name = res.engine
            if res.text.strip():
                all_texts.append(res.text.strip())
            all_words.extend(res.words)

        mean_conf = (
            round(sum(w.confidence for w in all_words) / len(all_words), 2)
            if all_words
            else 0.0
        )
        return OCRResult(
            text="\n\n".join(all_texts),
            words=all_words,
            mean_confidence=mean_conf,
            engine=engine_name,
        )

