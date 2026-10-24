import pytest

from app.config import Settings


def test_environment_configuration(monkeypatch):
    for key, value in {
        "DATABASE_PATH": "custom.sqlite3",
        "SCRAPE_TIMEOUT_MS": "1234",
        "MAX_CONCURRENT_QUERIES": "3",
        "QUEUE_TIMEOUT_SECONDS": "2",
        "CONSULTATION_TIMEOUT_SECONDS": "10",
        "LOG_LEVEL": "debug",
    }.items():
        monkeypatch.setenv(key, value)
    assert Settings.from_env() == Settings("custom.sqlite3", 1234, 10, 2, 3, "DEBUG")


@pytest.mark.parametrize("value", ["0", "-1", "abc", "1.5"])
def test_invalid_environment_fails_early(monkeypatch, value):
    monkeypatch.setenv("MAX_CONCURRENT_QUERIES", value)
    with pytest.raises(ValueError):
        Settings.from_env()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"database_path": " "},
        {"database_path": ":memory:"},
        {"log_level": "INVALID"},
        {"max_concurrent_queries": True},
        {"scrape_timeout_ms": 0},
    ],
)
def test_invalid_settings(kwargs):
    with pytest.raises(ValueError):
        Settings(**kwargs)
