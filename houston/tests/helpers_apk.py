"""Make small app files, with the compiled manifest that Android's tools write."""

from __future__ import annotations

import struct
import zipfile
from pathlib import Path

VERSION_CODE, VERSION_NAME, DEBUGGABLE = 0x0101021B, 0x0101021C, 0x0101000F
NOTHING = 0xFFFFFFFF
TEXT, NUMBER, YES_NO = 0x03, 0x10, 0x12


def compiled_manifest(
    package: str,
    version_name: str = "1.2.0",
    version_code: int = 3,
    *,
    debuggable: bool | None = None,
    utf8: bool = False,
    nameless: bool = False,
) -> bytes:
    """``nameless`` is what a release build can do: the names go, their numbers stay."""
    names = ["", "", ""] if nameless else ["versionCode", "versionName", "debuggable"]
    words = [*names, "package", "manifest", "application", package, version_name]
    pool = _word_pool(words, utf8)
    numbers = _chunk(0x0180, 8, struct.pack("<3I", VERSION_CODE, VERSION_NAME, DEBUGGABLE))
    parts = [
        _start(
            4,
            (0, NOTHING, NUMBER, version_code),
            (1, 7, TEXT, 7),
            (3, 6, TEXT, 6),
        ),
        _start(5, *([] if debuggable is None else [(2, NOTHING, YES_NO, -int(debuggable))])),
        _end(5),
        _end(4),
    ]
    body = pool + numbers + b"".join(parts)
    return struct.pack("<HHI", 0x0003, 8, 8 + len(body)) + body


def write_apk(
    path: Path,
    package: str = "com.kidsgalaxy",
    *,
    signed: bool = True,
    more: dict[str, bytes] | None = None,
    **manifest,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as apk:
        apk.writestr("AndroidManifest.xml", compiled_manifest(package, **manifest))
        apk.writestr("classes.dex", b"dex\n035\0" + b"\0" * 2_000)
        for name, content in (more or {}).items():
            apk.writestr(name, content)
    if signed:
        _add_signing_block(path)
    return path


def _add_signing_block(path: Path) -> None:
    """Put the block of a v2 signature before the list of files. Its content is not checked here."""
    raw = path.read_bytes()
    end = raw.rindex(b"PK\x05\x06")
    start = struct.unpack_from("<I", raw, end + 16)[0]
    pairs = struct.pack("<QI", 8, 0x7109871A) + b"sign"
    size = len(pairs) + 24
    block = struct.pack("<Q", size) + pairs + struct.pack("<Q", size) + b"APK Sig Block 42"
    tail = bytearray(raw[start:])
    struct.pack_into("<I", tail, end - start + 16, start + len(block))
    path.write_bytes(raw[:start] + block + bytes(tail))


def _chunk(kind: int, header_size: int, content: bytes) -> bytes:
    return struct.pack("<HHI", kind, header_size, 8 + len(content)) + content


def _word_pool(words: list[str], utf8: bool) -> bytes:
    offsets, data = [], b""
    for word in words:
        offsets.append(len(data))
        if utf8:
            raw = word.encode("utf-8")
            data += bytes([len(word), len(raw)]) + raw + b"\0"
        else:
            data += struct.pack("<H", len(word)) + word.encode("utf-16-le") + b"\0\0"
    data += b"\0" * (-len(data) % 4)
    start = 28 + 4 * len(words)
    head = struct.pack("<5I", len(words), 0, 0x100 if utf8 else 0, start, 0)
    return _chunk(0x0001, 28, head + struct.pack(f"<{len(words)}I", *offsets) + data)


def _start(name: int, *attributes: tuple[int, int, int, int]) -> bytes:
    head = struct.pack("<IIIIHHHHHH", 1, NOTHING, NOTHING, name, 20, 20, len(attributes), 0, 0, 0)
    rows = b"".join(
        struct.pack("<IIIHBBi", NOTHING, attribute, raw, 8, 0, kind, value)
        for attribute, raw, kind, value in attributes
    )
    return _chunk(0x0102, 16, head + rows)


def _end(name: int) -> bytes:
    return _chunk(0x0103, 16, struct.pack("<IIII", 1, NOTHING, NOTHING, name))
