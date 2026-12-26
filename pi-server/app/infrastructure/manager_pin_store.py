"""Keep the manager page's PIN next to the other room state, as a slow hash."""

import hashlib
import hmac
import json
import os
import secrets
import tempfile
from pathlib import Path

from app.domain.manager_page import PinRecord
from app.ports import PinHasher, PinStore

FILE_NAME = "manager-page.json"


class JsonPinStore(PinStore):
    def __init__(self, state_dir: Path):
        self._path = Path(state_dir) / FILE_NAME

    def load(self) -> PinRecord | None:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            return PinRecord(
                pin_hash=str(raw["pin_hash"]),
                chosen=str(raw["chosen"]),
                failures=int(raw["failures"]),
                wait_until=float(raw["wait_until"]),
            )
        except FileNotFoundError:
            return None
        except (ValueError, TypeError, KeyError):
            # A damaged file must not let the next person choose a new PIN.
            return PinRecord(pin_hash="", chosen="")

    def save(self, record: PinRecord) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(prefix=f"{FILE_NAME}.", dir=self._path.parent)
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as file:
                json.dump(vars(record), file)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self._path)  # mkstemp made it readable by its owner only.
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise


class ScryptPinHasher(PinHasher):
    """A million PINs exist, so each guess on a stolen file has to be slow."""

    _COST = {"n": 2**14, "r": 8, "p": 1}

    def hash(self, pin: str) -> str:
        salt = secrets.token_bytes(16)
        return f"scrypt${salt.hex()}${self._digest(pin, salt)}"

    def matches(self, pin: str, pin_hash: str) -> bool:
        parts = pin_hash.split("$")
        if len(parts) != 3 or parts[0] != "scrypt":
            return False
        try:
            salt = bytes.fromhex(parts[1])
        except ValueError:
            return False
        return hmac.compare_digest(self._digest(pin, salt), parts[2])

    def _digest(self, pin: str, salt: bytes) -> str:
        return hashlib.scrypt(pin.encode("utf-8"), salt=salt, **self._COST).hex()
