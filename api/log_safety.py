"""Remove short-lived WebSocket tickets from server-generated log records."""
import logging
import re

_TICKET = re.compile(r"([?&]ticket=)[^&\s\"]+", re.IGNORECASE)


class RedactTickets(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        def redact(value):
            return _TICKET.sub(r"\1[redacted]", value) if isinstance(value, str) else value

        record.msg = redact(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(redact(value) for value in record.args)
        elif isinstance(record.args, dict):
            record.args = {key: redact(value) for key, value in record.args.items()}
        return True


def install() -> None:
    for name in ("uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        if not any(isinstance(item, RedactTickets) for item in logger.filters):
            logger.addFilter(RedactTickets())
