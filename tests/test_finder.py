import asyncio
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from playwright.async_api import Error, TimeoutError

from app.domain import CompanyData
from app.scraping.errors import ExtractionError, PortalTimeoutError, PortalUnavailableError
from app.scraping.finder import consult_cnpj, extract_result, query_page

CNPJ = "04252011000110"


def test_consult_success_and_cleanup():
    result = CompanyData(CNPJ, "EMPRESA LTDA", "Ativa")
    closed = []

    @asynccontextmanager
    async def opened(timeout_ms):
        try:
            yield MagicMock()
        finally:
            closed.append(True)

    with (
        patch("app.scraping.finder.browser_page", opened),
        patch("app.scraping.finder.query_page", AsyncMock(return_value=result)),
    ):
        assert asyncio.run(consult_cnpj(CNPJ)) == result
    assert closed == [True]


@pytest.mark.parametrize(
    "error, expected",
    [
        (TimeoutError("timeout"), PortalTimeoutError),
        (Error("network"), PortalUnavailableError),
        (ExtractionError("missing"), ExtractionError),
    ],
)
def test_query_failures_release_page(error, expected):
    closed = []

    @asynccontextmanager
    async def opened(timeout_ms):
        try:
            yield MagicMock()
        finally:
            closed.append(True)

    with (
        patch("app.scraping.finder.browser_page", opened),
        patch("app.scraping.finder.query_page", AsyncMock(side_effect=error)),
        pytest.raises(expected),
    ):
        asyncio.run(consult_cnpj(CNPJ))
    assert closed == [True]


def test_invalid_input_does_not_launch_browser():
    with patch("app.scraping.finder.browser_page") as opened, pytest.raises(ValueError):
        asyncio.run(consult_cnpj("123"))
    opened.assert_not_called()


def test_invalid_timeout_does_not_launch_browser():
    with patch("app.scraping.finder.browser_page") as opened, pytest.raises(ValueError):
        asyncio.run(consult_cnpj(CNPJ, timeout_ms=0))
    opened.assert_not_called()


def test_http_failure():
    page = MagicMock()
    page.goto = AsyncMock(return_value=MagicMock(status=503))
    with pytest.raises(PortalUnavailableError):
        asyncio.run(query_page(page, CNPJ))


@pytest.mark.parametrize(
    "name,status,matches", [("", "Ativa", 1), ("EMPRESA", " ", 1), ("EMPRESA", "Ativa", 0)]
)
def test_incomplete_or_wrong_result(name, status, matches):
    page = MagicMock()
    heading = page.get_by_role.return_value
    heading.wait_for = AsyncMock()
    heading.inner_text = AsyncMock(return_value=name)
    card = heading.locator.return_value
    card.locator.return_value.inner_text = AsyncMock(return_value=status)
    card.get_by_text.return_value.count = AsyncMock(return_value=matches)
    with pytest.raises(ExtractionError):
        asyncio.run(extract_result(page, CNPJ))
