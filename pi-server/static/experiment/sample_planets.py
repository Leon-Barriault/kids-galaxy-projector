"""For the trial only: send twelve sample drawings to the wall, one by one.

    docker compose exec pi-server python /app/static/experiment/sample_planets.py
"""

import json
import struct
import time
import urllib.error
import urllib.request
import uuid
import zlib
from pathlib import Path

SERVER = "http://127.0.0.1:8000"


def plain_png(colour: str, size: int = 256) -> bytes:
    pixel = bytes.fromhex(colour.lstrip("#"))
    raw = (b"\x00" + pixel * size) * size

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def send(planet: dict) -> None:
    mark = uuid.uuid4().hex
    parts = [
        ("file", "p.png", "image/png", plain_png(planet["body_color"])),
        ("manifest", "m.json", "application/json", json.dumps(planet["manifest"]).encode()),
    ]
    parts += [(key, None, None, value.encode()) for key, value in planet.items() if key != "manifest"]
    body = b""
    for name, filename, kind, data in parts:
        body += f'--{mark}\r\nContent-Disposition: form-data; name="{name}"'.encode()
        if filename:
            body += f'; filename="{filename}"\r\nContent-Type: {kind}'.encode()
        body += b"\r\n\r\n" + data + b"\r\n"
    body += f"--{mark}--\r\n".encode()
    request = urllib.request.Request(
        f"{SERVER}/api/upload", body, {"Content-Type": f"multipart/form-data; boundary={mark}"}
    )
    for _ in range(20):
        try:
            urllib.request.urlopen(request, timeout=30).read()
            return
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
            time.sleep(1)


if __name__ == "__main__":
    for planet in json.loads(Path(__file__).with_name("planets.json").read_text(encoding="utf-8")):
        send(planet)
        print("sent", planet["name"], flush=True)
