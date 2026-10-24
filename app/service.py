"""Fluxo de consulta, normalizacao e persistencia."""

import asyncio
import sqlite3

from app.config import Settings
from app.normalization import normalize_company
from app.repository import CompanyRepository
from app.scraping.errors import ExtractionError, PortalTimeoutError, PortalUnavailableError
from app.scraping.finder import consult_cnpj
from app.validation import validate_cnpj


class ConsultationError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.code = code


class ConsultationService:
    def __init__(self, repository: CompanyRepository, settings: Settings, scraper=consult_cnpj):
        self.repository = repository
        self.settings = settings
        self.scraper = scraper
        self.slots = asyncio.Semaphore(settings.max_concurrent_queries)

    async def consult(self, cnpj: str):
        validate_cnpj(cnpj)
        try:
            await asyncio.wait_for(self.slots.acquire(), self.settings.queue_timeout_seconds)
        except asyncio.TimeoutError as exc:
            raise ConsultationError(
                503, "capacity_exceeded", "Consultas ocupadas. Tente novamente mais tarde."
            ) from exc
        try:
            try:
                raw = await asyncio.wait_for(
                    self.scraper(cnpj, timeout_ms=self.settings.scrape_timeout_ms),
                    timeout=self.settings.consultation_timeout_seconds,
                )
                if raw.cnpj != cnpj:
                    raise ExtractionError("CNPJ divergente.")
                try:
                    company = normalize_company(raw)
                except ValueError as exc:
                    raise ExtractionError("Dados cadastrais invalidos.") from exc
                # Cancelar a coroutine nao interrompe a thread SQLite. A vaga
                # continua ocupada ate a gravacao terminar, inclusive ao cancelar.
                write = asyncio.create_task(asyncio.to_thread(self.repository.save, company))
                try:
                    return await asyncio.shield(write)
                except asyncio.CancelledError:
                    await asyncio.gather(write, return_exceptions=True)
                    raise
            except (asyncio.TimeoutError, PortalTimeoutError) as exc:
                raise ConsultationError(
                    504, "portal_timeout", "O portal excedeu o tempo de consulta."
                ) from exc
            except PortalUnavailableError as exc:
                raise ConsultationError(
                    503, "portal_unavailable", "O portal esta indisponivel."
                ) from exc
            except ExtractionError as exc:
                raise ConsultationError(
                    502, "invalid_portal_data", "Nao foi possivel obter dados validos do portal."
                ) from exc
            except sqlite3.Error as exc:
                raise ConsultationError(
                    503, "storage_unavailable", "Nao foi possivel persistir a consulta."
                ) from exc
        finally:
            self.slots.release()
