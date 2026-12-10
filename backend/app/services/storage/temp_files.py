from collections.abc import Generator
from contextlib import contextmanager
import os
from pathlib import Path
import tempfile


@contextmanager
def temporary_upload_file(content: bytes, suffix: str = "") -> Generator[Path, None, None]:
    """Save uploaded bytes to a temporary file and always delete it in a finally block."""
    fd, raw_path = tempfile.mkstemp(prefix="verifyflow_", suffix=suffix)
    temp_path = Path(raw_path)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(content)
        yield temp_path
    finally:
        try:
            if temp_path.exists():
                temp_path.unlink()
        except OSError:
            pass

