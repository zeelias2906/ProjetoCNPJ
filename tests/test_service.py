import asyncio
import threading
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.config import Settings
from app.scraping.finder import CompanyData
from app.service import ConsultationError, ConsultationService

COMPANY = CompanyData("04252011000110", "Empresa", "Ativa")


def test_consultation_timeout_cancels_scraper_and_releases_slot():
    async def run():
        cleaned = asyncio.Event()

        async def scrape(*args, **kwargs):
            try:
                await asyncio.Event().wait()
            finally:
                cleaned.set()

        repository = MagicMock()
        service = ConsultationService(
            repository, Settings(consultation_timeout_seconds=1, max_concurrent_queries=1), scrape
        )
        with pytest.raises(ConsultationError) as caught:
            await service.consult(COMPANY.cnpj)
        assert caught.value.status_code == 504
        assert cleaned.is_set()
        repository.save.assert_not_called()
        service.scraper = AsyncMock(return_value=COMPANY)
        repository.save.side_effect = lambda company: company
        assert (await service.consult(COMPANY.cnpj)).situacao_cadastral == "ATIVA"

    asyncio.run(run())


def test_concurrency_and_queue_timeout():
    async def run():
        entered = asyncio.Event()
        release = asyncio.Event()
        active = 0
        maximum = 0

        async def scrape(*args, **kwargs):
            nonlocal active, maximum
            active += 1
            maximum = max(maximum, active)
            entered.set()
            try:
                await release.wait()
                return COMPANY
            finally:
                active -= 1

        repository = MagicMock()
        repository.save.side_effect = lambda company: company
        service = ConsultationService(
            repository, Settings(max_concurrent_queries=1, queue_timeout_seconds=1), scrape
        )
        first = asyncio.create_task(service.consult(COMPANY.cnpj))
        await entered.wait()
        try:
            with pytest.raises(ConsultationError) as caught:
                await service.consult(COMPANY.cnpj)
            assert caught.value.code == "capacity_exceeded"
            assert maximum == 1
        finally:
            release.set()
            await first
        await service.consult(COMPANY.cnpj)
        assert maximum == 1

    asyncio.run(run())


def test_mismatched_cnpj_is_not_saved():
    repository = MagicMock()
    service = ConsultationService(
        repository,
        Settings(),
        AsyncMock(return_value=CompanyData("11222333000181", "Empresa", "Ativa")),
    )
    with pytest.raises(ConsultationError) as caught:
        asyncio.run(service.consult(COMPANY.cnpj))
    assert caught.value.status_code == 502
    repository.save.assert_not_called()


def test_cancellation_keeps_slot_until_database_thread_finishes():
    async def run():
        entered = asyncio.Event()
        release = threading.Event()
        loop = asyncio.get_running_loop()

        def save(company):
            loop.call_soon_threadsafe(entered.set)
            if not release.wait(5):
                raise RuntimeError("Teste nao liberou a gravacao")
            return company

        repository = MagicMock()
        repository.save.side_effect = save
        service = ConsultationService(
            repository, Settings(max_concurrent_queries=1), AsyncMock(return_value=COMPANY)
        )
        task = asyncio.create_task(service.consult(COMPANY.cnpj))
        try:
            await asyncio.wait_for(entered.wait(), 5)
            task.cancel()
            await asyncio.sleep(0)
            assert service.slots.locked()
            assert not task.done()
        finally:
            release.set()
            with pytest.raises(asyncio.CancelledError):
                await task
        assert not service.slots.locked()
        assert (await service.consult(COMPANY.cnpj)).cnpj == COMPANY.cnpj

    asyncio.run(run())


def test_cancelled_scraper_cleans_up_and_allows_next_request():
    async def run():
        entered = asyncio.Event()
        cleaned = asyncio.Event()

        async def scrape(*args, **kwargs):
            entered.set()
            try:
                await asyncio.Event().wait()
            finally:
                cleaned.set()

        repository = MagicMock()
        service = ConsultationService(repository, Settings(max_concurrent_queries=1), scrape)
        task = asyncio.create_task(service.consult(COMPANY.cnpj))
        await asyncio.wait_for(entered.wait(), 5)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert cleaned.is_set()
        repository.save.assert_not_called()
        service.scraper = AsyncMock(return_value=COMPANY)
        repository.save.side_effect = lambda company: company
        assert (await service.consult(COMPANY.cnpj)).cnpj == COMPANY.cnpj

    asyncio.run(run())
