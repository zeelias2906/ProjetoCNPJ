"""Extracao assincrona do portal CNPJ Finder."""

import re
from dataclasses import dataclass

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import Page
from playwright.async_api import TimeoutError as PlaywrightTimeout

from app.scraping.browser import browser_page
from app.scraping.errors import ExtractionError, PortalTimeoutError, PortalUnavailableError
from app.validation import validate_cnpj

PORTAL_URL = "https://www.cnpjfinder.com.br/"


@dataclass(frozen=True)
class CompanyData:
    cnpj: str
    razao_social: str
    situacao_cadastral: str


async def extract_result(page: Page, cnpj: str) -> CompanyData:
    """Le campos do cartao principal, evitando badges de outras secoes."""
    heading = page.get_by_role("heading", level=1)
    await heading.wait_for(state="visible")
    card = heading.locator("xpath=ancestor::div[.//span[@data-slot='badge']][1]")
    name = await heading.inner_text()
    status = await card.locator("span[data-slot='badge']").inner_text()
    formatted = f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"
    if await card.get_by_text(formatted, exact=True).count() != 1:
        raise ExtractionError("O resultado nao corresponde ao CNPJ consultado.")
    if not name.strip() or not status.strip():
        raise ExtractionError("Razao social ou situacao cadastral ausente.")
    return CompanyData(cnpj=cnpj, razao_social=name, situacao_cadastral=status)


async def query_page(page: Page, cnpj: str) -> CompanyData:
    """Pesquisa pelo formulario real, sem depender de classes visuais."""
    response = await page.goto(PORTAL_URL, wait_until="domcontentloaded")
    if response is None or response.status >= 400:
        raise PortalUnavailableError("O portal retornou uma resposta HTTP invalida.")
    await page.get_by_role("textbox", name="Nome da empresa ou CNPJ", exact=True).fill(cnpj)
    async with page.expect_navigation(wait_until="domcontentloaded") as navigation:
        await page.get_by_role("button", name="Consultar", exact=True).click()
    response = await navigation.value
    if response is not None and response.status >= 400:
        raise PortalUnavailableError(f"A consulta retornou HTTP {response.status}.")
    if not re.fullmatch(rf"https://www\.cnpjfinder\.com\.br/cnpj/{cnpj}/?", page.url):
        raise ExtractionError("O portal nao abriu a ficha do CNPJ solicitado.")
    return await extract_result(page, cnpj)


async def consult_cnpj(cnpj: str, *, timeout_ms: int = 30_000) -> CompanyData:
    """Consulta o portal e garante a liberacao do navegador em qualquer saida."""
    validate_cnpj(cnpj)
    if timeout_ms <= 0:
        raise ValueError("timeout_ms deve ser positivo.")
    try:
        async with browser_page(timeout_ms) as page:
            return await query_page(page, cnpj)
    except PlaywrightTimeout as exc:
        raise PortalTimeoutError("Tempo limite excedido ao consultar o portal.") from exc
    except PlaywrightError as exc:
        raise PortalUnavailableError("Falha no navegador ou na comunicacao com o portal.") from exc
