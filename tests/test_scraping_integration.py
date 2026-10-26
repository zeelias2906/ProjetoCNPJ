"""Chromium real com respostas locais: nenhum acesso ao portal externo."""

import asyncio

import pytest

from app.domain import CompanyData
from app.scraping.browser import browser_page
from app.scraping.errors import ExtractionError, PortalTimeoutError, PortalUnavailableError
from app.scraping.finder import consult_cnpj, query_page

CNPJ = "04252011000110"
HOME = """<main><form action='/cnpj/04252011000110' onsubmit="event.preventDefault();location.href=this.action">
<input aria-label='Nome da empresa ou CNPJ' required pattern='[0-9]{14}'>
<button type='submit'>Consultar</button></form></main>
"""
RESULT = """<main><div><h1 style='min-height:20px'>EMPRESA DE TESTE LTDA</h1><div>
<span>04.252.011/0001-10</span><span data-slot='badge'>Ativa</span>
</div></div><section><span data-slot='badge'>Nao Optante</span></section></main>
"""


@pytest.mark.parametrize(
    "failure",
    [None, "home_http", "result_http", "wrong_cnpj", "empty_name", "missing_badge", "wrong_url"],
)
def test_real_form_navigation_and_extraction(failure):
    async def run():
        result = RESULT
        if failure == "wrong_cnpj":
            result = result.replace("04.252.011/0001-10", "11.222.333/0001-81")
        elif failure == "empty_name":
            result = result.replace("EMPRESA DE TESTE LTDA", " ")
        elif failure == "missing_badge":
            result = "<main><h1>EMPRESA</h1><p>04.252.011/0001-10</p></main>"
        home = (
            HOME.replace("/cnpj/04252011000110", "/not-found") if failure == "wrong_url" else HOME
        )

        async def route_handler(route):
            homepage = route.request.url == "https://www.cnpjfinder.com.br/"
            status = (
                503
                if (homepage and failure == "home_http")
                or (not homepage and failure == "result_http")
                else 200
            )
            await route.fulfill(
                status=status, content_type="text/html", body=home if homepage else result
            )

        async with browser_page(5000) as page:
            await page.route("**/*", route_handler)
            if failure:
                expected = PortalUnavailableError if failure.endswith("http") else ExtractionError
                # Ausencia de seletor e reportada pelo Playwright como timeout.
                if failure == "missing_badge":
                    from playwright.async_api import TimeoutError

                    expected = TimeoutError
                with pytest.raises(expected):
                    await query_page(page, CNPJ)
            else:
                assert await query_page(page, CNPJ) == CompanyData(
                    CNPJ, "EMPRESA DE TESTE LTDA", "Ativa"
                )

    asyncio.run(run())


def test_network_failure_maps_to_unavailable(monkeypatch):
    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def offline_page(timeout_ms):
        async with browser_page(timeout_ms) as page:
            await page.route("**/*", lambda route: route.abort("connectionfailed"))
            yield page

    monkeypatch.setattr("app.scraping.finder.browser_page", offline_page)
    with pytest.raises(PortalUnavailableError):
        asyncio.run(consult_cnpj(CNPJ, timeout_ms=1500))


def test_missing_result_times_out_and_closes_real_browser(monkeypatch):
    from contextlib import asynccontextmanager

    closed_pages = []

    @asynccontextmanager
    async def empty_page(timeout_ms):
        async with browser_page(timeout_ms) as page:
            await page.route(
                "**/*",
                lambda route: route.fulfill(
                    content_type="text/html", body="<main>Indisponivel</main>"
                ),
            )
            closed_pages.append(page)
            yield page

    monkeypatch.setattr("app.scraping.finder.browser_page", empty_page)
    with pytest.raises(PortalTimeoutError):
        asyncio.run(consult_cnpj(CNPJ, timeout_ms=300))
    assert closed_pages[0].is_closed()
