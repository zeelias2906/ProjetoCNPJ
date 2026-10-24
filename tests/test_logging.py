import json
import logging

from fastapi.testclient import TestClient

from app.config import Settings
from app.logging_config import JsonFormatter, logger
from app.main import create_app


def test_request_logs_are_json_and_correlated(tmp_path):
    records = []

    class Capture(logging.Handler):
        def emit(self, record):
            records.append(json.loads(JsonFormatter().format(record)))

    handler = Capture()
    logger.addHandler(handler)
    try:
        with TestClient(
            create_app(Settings(database_path=str(tmp_path / "logs.sqlite3")))
        ) as client:
            response = client.get("/cnpj/invalid")
        request_id = response.headers["X-Request-ID"]
        related = [record for record in records if record.get("request_id") == request_id]
        assert {record["event"] for record in related} == {"http_request", "consultation_failed"}
        assert all(record["status_code"] == 422 for record in related)
        assert (
            next(record for record in related if record["event"] == "http_request")["duration_ms"]
            >= 0
        )
    finally:
        logger.removeHandler(handler)


def test_formatter_excludes_unapproved_extra_fields():
    record = logging.LogRecord("cnpj", logging.ERROR, "", 1, "storage_error", (), None)
    record.secret = "token-that-must-not-appear"
    assert "token-that-must-not-appear" not in JsonFormatter().format(record)
