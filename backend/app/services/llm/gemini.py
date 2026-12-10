import json
import re
import time
from typing import Any
import urllib.error
import urllib.request

from app.core.config import settings
from app.core.errors import AppError
from app.services.llm.base import LLMProvider


def _strip_json_fences(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    return text.strip()


class GeminiLLMProvider(LLMProvider):
    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = (api_key if api_key is not None else settings.gemini_api_key).strip()
        self.model = (model if model is not None else settings.gemini_model).strip() or "gemini-3.8-flash"

    def _candidate_models(self) -> list[str]:
        candidates = [
            self.model,
            "gemini-3.8-flash",
            "gemini-3.8-flash-lite",
            "gemini-3.5-flash",
        ]
        seen: list[str] = []
        for m in candidates:
            if m and m not in seen:
                seen.append(m)
        return seen

    def extract_fields(self, redacted_ocr_text: str, prompt: str) -> dict[str, Any]:
        if not self.api_key:
            raise AppError(
                code="LLM_NOT_CONFIGURED",
                message="GEMINI_API_KEY is not configured in backend/.env.",
                status_code=500,
            )

        full_prompt = f"{prompt}\n\n--- OCR TEXT ---\n{redacted_ocr_text}"
        payload = {
            "contents": [{"parts": [{"text": full_prompt}]}],
            "generationConfig": {
                "temperature": 0.0,
                "responseMimeType": "application/json",
            },
        }
        encoded_payload = json.dumps(payload).encode("utf-8")

        last_err_msg = "Unknown Gemini error"
        resp_data: dict[str, Any] | None = None

        for model_name in self._candidate_models():
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model_name}:generateContent?key={self.api_key}"
            )
            for attempt in range(3):
                req = urllib.request.Request(
                    url,
                    data=encoded_payload,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(req, timeout=60) as resp:
                        resp_data = json.loads(resp.read().decode("utf-8"))
                    break
                except urllib.error.HTTPError as exc:
                    err_body = exc.read().decode("utf-8", errors="replace")
                    last_err_msg = f"Gemini API ({model_name}) returned HTTP {exc.code}: {err_body}"
                    if exc.code in {429, 500, 502, 503, 504} and attempt < 2:
                        time.sleep(1.5 * (attempt + 1))
                        continue
                    break
                except Exception as exc:
                    last_err_msg = f"Failed to call Gemini API ({model_name}): {exc}"
                    if attempt < 2:
                        time.sleep(1.0)
                        continue
                    break
            if resp_data is not None:
                break

        if resp_data is None:
            raise AppError(
                code="LLM_EXTRACTION_ERROR",
                message=last_err_msg,
                status_code=502,
            )

        try:
            candidates = resp_data.get("candidates") or []
            parts = candidates[0]["content"]["parts"]
            raw_json = "".join(part.get("text", "") for part in parts)
            cleaned = _strip_json_fences(raw_json)
            parsed = json.loads(cleaned)
            if not isinstance(parsed, dict):
                raise ValueError("Expected a JSON object from Gemini")
            return parsed
        except Exception as exc:
            raise AppError(
                code="LLM_INVALID_JSON",
                message=f"Gemini did not return valid JSON: {exc}",
                status_code=502,
            ) from exc
