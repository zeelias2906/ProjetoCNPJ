"""Configuracao carregada na inicializacao da aplicacao."""

import os
from dataclasses import dataclass


def positive_integer(name: str, default: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError as exc:
        raise ValueError(f"{name} deve ser um inteiro positivo.") from exc
    if value <= 0:
        raise ValueError(f"{name} deve ser um inteiro positivo.")
    return value


@dataclass(frozen=True)
class Settings:
    database_path: str = "data/companies.sqlite3"
    scrape_timeout_ms: int = 30_000
    consultation_timeout_seconds: int = 45
    queue_timeout_seconds: int = 5
    max_concurrent_queries: int = 2
    log_level: str = "INFO"

    def __post_init__(self):
        for name in (
            "scrape_timeout_ms",
            "consultation_timeout_seconds",
            "queue_timeout_seconds",
            "max_concurrent_queries",
        ):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                raise ValueError(f"{name} deve ser um inteiro positivo.")
        if not self.database_path.strip() or self.database_path == ":memory:":
            raise ValueError("database_path deve apontar para um arquivo SQLite.")
        if self.log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("LOG_LEVEL invalido.")

    @classmethod
    def from_env(cls):
        return cls(
            database_path=os.getenv("DATABASE_PATH", "data/companies.sqlite3"),
            scrape_timeout_ms=positive_integer("SCRAPE_TIMEOUT_MS", 30_000),
            consultation_timeout_seconds=positive_integer("CONSULTATION_TIMEOUT_SECONDS", 45),
            queue_timeout_seconds=positive_integer("QUEUE_TIMEOUT_SECONDS", 5),
            max_concurrent_queries=positive_integer("MAX_CONCURRENT_QUERIES", 2),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )
