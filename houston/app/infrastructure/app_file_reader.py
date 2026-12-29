"""Read what an Android app file says about itself, without Android's own tools.

An app file is a ZIP archive. Its manifest is not text: Android's tools compile it
into chunks, each with a type, the size of its head and its whole size. Attributes
have numbers that never change, and a release build may drop their names.
"""

from __future__ import annotations

import struct
import zipfile
from collections.abc import Iterator
from pathlib import Path

from app.domain.app_sharing import AppFile

MANIFEST = "AndroidManifest.xml"
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
SIGNING_BLOCK = b"APK Sig Block 42"

_WORDS, _NUMBERS, _START = 0x0001, 0x0180, 0x0102
_VERSION_CODE, _VERSION_NAME, _DEBUGGABLE = 0x0101021B, 0x0101021C, 0x0101000F
_TEXT = 0x03
_IS_UTF8 = 0x100


class NotAnAppError(Exception):
    """The file cannot be read as an Android app."""


def read_app_file(path: Path) -> AppFile:
    try:
        facts = path.stat()
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            if archive.getinfo(MANIFEST).file_size > MAX_MANIFEST_BYTES:
                raise NotAnAppError(path.name)
            elements = _elements(archive.read(MANIFEST))
            # Android's signature stands right before the archive's list of files.
            signed = _read_before(path, archive.start_dir, len(SIGNING_BLOCK)) == SIGNING_BLOCK
        manifest = elements["manifest"]
        return AppFile(
            path=path,
            package=str(manifest["package"]),
            version_name=str(manifest.get(_VERSION_NAME, "")),
            version_code=int(manifest.get(_VERSION_CODE, 0)),
            size=facts.st_size,
            changed_at=facts.st_mtime,
            is_signed=signed,
            is_test_build=bool(elements.get("application", {}).get(_DEBUGGABLE)),
            holds_card=any(name.lower().endswith(".p12") for name in names),
        )
    except (OSError, zipfile.BadZipFile, KeyError, ValueError, IndexError, struct.error) as error:
        raise NotAnAppError(path.name) from error


def _read_before(path: Path, position: int, length: int) -> bytes:
    with path.open("rb") as file:
        file.seek(max(0, position - length))
        return file.read(length)


def _elements(raw: bytes) -> dict[str, dict[str | int, str | int]]:
    """The attributes of the first element of each name, by number or else by name."""
    words: list[str] = []
    numbers: tuple[int, ...] = ()
    found: dict[str, dict[str | int, str | int]] = {}
    for kind, start, size in _chunks(raw):
        if kind == _WORDS:
            words = _word_pool(raw[start : start + size])
        elif kind == _NUMBERS:
            numbers = struct.unpack_from(f"<{(size - 8) // 4}I", raw, start + 8)
        elif kind == _START:
            name = words[struct.unpack_from("<I", raw, start + 20)[0]]
            found.setdefault(name, dict(_attributes(raw, start, words, numbers)))
    return found


def _chunks(raw: bytes) -> Iterator[tuple[int, int, int]]:
    position = struct.unpack_from("<H", raw, 2)[0]
    while position + 8 <= len(raw):
        kind, _head, size = struct.unpack_from("<HHI", raw, position)
        if size < 8:
            raise ValueError("chunk")
        yield kind, position, size
        position += size


def _attributes(
    raw: bytes, start: int, words: list[str], numbers: tuple[int, ...]
) -> Iterator[tuple[str | int, str | int]]:
    # The element's own part begins after 16 bytes: the chunk's head, a line and a comment.
    first, step, count = struct.unpack_from("<HHH", raw, start + 24)
    for index in range(count):
        name, _raw, _size, _zero, kind, value = struct.unpack_from(
            "<IIHBBI", raw, start + 16 + first + step * index + 4
        )
        known = name < len(numbers)
        yield (numbers[name] if known else words[name]), words[value] if kind == _TEXT else value


def _word_pool(chunk: bytes) -> list[str]:
    count, _styles, flags, start = struct.unpack_from("<4I", chunk, 8)
    offsets = struct.unpack_from(f"<{count}I", chunk, 28)
    read = _utf8_word if flags & _IS_UTF8 else _utf16_word
    return [read(chunk, start + offset) for offset in offsets]


def _utf8_word(chunk: bytes, at: int) -> str:
    _signs, at = _short_length(chunk, at)
    length, at = _short_length(chunk, at)
    return chunk[at : at + length].decode("utf-8", errors="replace")


def _short_length(chunk: bytes, at: int) -> tuple[int, int]:
    """One byte, or two when the first bit is set."""
    first = chunk[at]
    if first & 0x80:
        return (first & 0x7F) << 8 | chunk[at + 1], at + 2
    return first, at + 1


def _utf16_word(chunk: bytes, at: int) -> str:
    length = struct.unpack_from("<H", chunk, at)[0]
    at += 2
    if length & 0x8000:
        length = (length & 0x7FFF) << 16 | struct.unpack_from("<H", chunk, at)[0]
        at += 2
    return chunk[at : at + 2 * length].decode("utf-16-le", errors="replace")
