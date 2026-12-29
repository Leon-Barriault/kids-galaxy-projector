"""Write a small state file that only its owner can read, in one step."""

import json
import os
import tempfile
from pathlib import Path
from typing import Any


def write_private_json(path: Path, payload: Any) -> None:
    """A power cut leaves the old file or the new one, never half of one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=f"{path.name}.", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(payload, file)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)  # mkstemp made it readable by its owner only.
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
