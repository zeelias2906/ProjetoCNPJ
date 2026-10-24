"""Logs JSON sem dados cadastrais ou detalhes de credenciais."""

from datetime import datetime, timezone
import json
import logging

logger = logging.getLogger("cnpj")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "event": record.getMessage(),
        }
        for key in ("request_id", "status_code", "duration_ms", "error_code"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str):
    if not any(getattr(handler, "cnpj_handler", False) for handler in logger.handlers):
        handler = logging.StreamHandler()
        handler.cnpj_handler = True
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
