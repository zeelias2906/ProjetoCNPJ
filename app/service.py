import asyncio
import sqlite3
from collections.abc import Awaitable, Callable

from app.config import Settings
from app.domain import CompanyData
from app.normalization import normalize_company
from app.repository import CompanyRepository
from app.scraping.errors import ExtractionError, PortalTimeoutError, PortalUnavailableError
from app.scraping.finder import consult_cnpj
from app.validation import validate_cnpj

Scraper = Callable[..., Awaitable[CompanyData]]


class ConsultationError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code


class ConsultationService:
    def __init__(
        self, repository: CompanyRepository, settings: Settings, scraper: Scraper = consult_cnpj
    ) -> None:
        self.repository = repository
        self.settings = settings
        self.scraper = scraper
        self.slots = asyncio.Semaphore(settings.max_concurrent_queries)

    async def consult(self, cnpj: str) -> CompanyData:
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
                    raise ExtractionError("Dados cadastrais inválidos.") from exc
                # O cancelamento não interrompe a thread SQLite; mantenha a vaga até ela terminar.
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
                    503, "portal_unavailable", "O portal está indisponível."
                ) from exc
            except ExtractionError as exc:
                raise ConsultationError(
                    502, "invalid_portal_data", "Não foi possível obter dados válidos do portal."
                ) from exc
            except sqlite3.Error as exc:
                raise ConsultationError(
                    503, "storage_unavailable", "Não foi possível persistir a consulta."
                ) from exc
        finally:
            self.slots.release()
