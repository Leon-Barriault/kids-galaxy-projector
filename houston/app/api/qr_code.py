"""Draw a QR code on this computer. No service on the Internet sees what is in it."""

import base64
import io

from fastapi import HTTPException


def qr_png_base64(payload: str) -> str:
    try:
        import segno
    except ImportError as error:
        raise HTTPException(status_code=500, detail="QR encoder missing") from error
    buffer = io.BytesIO()
    segno.make(payload, error="m").save(buffer, kind="png", scale=8, border=2)
    return base64.b64encode(buffer.getvalue()).decode("ascii")
