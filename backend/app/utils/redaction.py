from dataclasses import dataclass, field
import re

# Standalone 10-character PAN (not embedded inside a 15-char GSTIN)
# Negative lookbehind for 2 state digits, negative lookahead for 3 GSTIN suffix chars
PAN_REGEX = re.compile(r"(?<![0-9A-Z])(?<!\d{2})([A-Z]{5}[0-9]{4}[A-Z])(?![0-9A-Z]{3})(?![0-9A-Z])")

# Full 12-digit Aadhaar (4-4-4 with spaces or hyphens, or 12 contiguous digits starting 2-9)
AADHAAR_FULL_REGEX = re.compile(
    r"(?<![0-9A-Za-z])([2-9][0-9]{3}[\s-][0-9]{4}[\s-][0-9]{4}|[2-9][0-9]{11})(?![0-9A-Za-z])"
)

# Masked Aadhaar (XXXX-XXXX-1234 or ********1234 with optional spaces/hyphens)
AADHAAR_MASKED_REGEX = re.compile(
    r"(?<![0-9A-Za-z])([X*]{4}[\s-]?[X*]{4}[\s-]?[0-9]{4})(?![0-9A-Za-z])",
    re.IGNORECASE,
)


@dataclass
class RedactionResult:
    redacted_text: str
    pans: list[str] = field(default_factory=list)
    aadhaars: list[str] = field(default_factory=list)


def extract_and_redact_ids(ocr_text: str) -> RedactionResult:
    """Extract standalone PAN and Aadhaar numbers using local regex and redact them
    from the OCR text before sending it to the LLM.
    Note: 15-character GSTINs (which contain a PAN in characters 3-12) are preserved
    for invoice extraction because PAN_REGEX excludes matches preceded by 2 digits
    and followed by 3 alphanumeric characters.
    """
    pans: list[str] = []
    aadhaars: list[str] = []

    def _replace_pan(match: re.Match[str]) -> str:
        pans.append(match.group(1).upper())
        return "[REDACTED_PAN]"

    def _replace_aadhaar(match: re.Match[str]) -> str:
        aadhaars.append(match.group(1))
        return "[REDACTED_AADHAAR]"

    text = AADHAAR_MASKED_REGEX.sub(_replace_aadhaar, ocr_text)
    text = AADHAAR_FULL_REGEX.sub(_replace_aadhaar, text)
    text = PAN_REGEX.sub(_replace_pan, text)

    return RedactionResult(redacted_text=text, pans=pans, aadhaars=aadhaars)

