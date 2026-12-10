from datetime import date, datetime
import re

INDIAN_DATE_FORMATS = (
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%d.%m.%Y",
    "%d/%m/%y",
    "%d-%m-%y",
    "%d %b %Y",
    "%d %B %Y",
    "%d-%b-%Y",
    "%d-%B-%Y",
    "%Y-%m-%d",
)


def parse_indian_date(value: str | date | None) -> date | None:
    """Parse dates assuming Indian day-first format (DD/MM/YYYY) and return a Python date."""
    if value is None:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()

    cleaned = str(value).strip()
    if not cleaned:
        return None

    # Normalise multiple spaces
    cleaned = re.sub(r"\s+", " ", cleaned)

    for fmt in INDIAN_DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue

    return None

