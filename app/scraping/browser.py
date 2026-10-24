"""Ciclo de vida dos recursos Playwright."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from playwright.async_api import Page, async_playwright


@asynccontextmanager
async def browser_page(timeout_ms: int = 30_000) -> AsyncIterator[Page]:
    """Abre uma pagina isolada e fecha recursos mesmo em caso de falha."""
    if timeout_ms <= 0:
        raise ValueError("timeout_ms deve ser positivo.")
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        try:
            context = await browser.new_context(locale="pt-BR")
            try:
                context.set_default_timeout(timeout_ms)
                context.set_default_navigation_timeout(timeout_ms)
                page = await context.new_page()
                yield page
            finally:
                await context.close()
        finally:
            await browser.close()
