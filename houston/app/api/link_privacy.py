"""Keep the code of a download link out of the logs and the health page."""

import logging
import re

LINK = re.compile(r"/get/[^/?\s]+")


def without_code(path: str) -> str:
    return LINK.sub("/get/***", path)


class HideLinkCodes(logging.Filter):
    """The web server writes one line for each request, with its whole path."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(
                without_code(value) if isinstance(value, str) else value for value in record.args
            )
        return True


def hide_link_codes(logger: logging.Logger) -> None:
    if not any(isinstance(known, HideLinkCodes) for known in logger.filters):
        logger.addFilter(HideLinkCodes())
