import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.scraping.browser import browser_page


@pytest.mark.parametrize(
    "fail_at", [None, "launch", "new_context", "new_page", "query", "context_close"]
)
def test_browser_resources_are_closed(fail_at):
    playwright = MagicMock()
    browser = MagicMock()
    context = MagicMock()
    page = MagicMock()
    playwright.chromium.launch = AsyncMock(return_value=browser)
    browser.new_context = AsyncMock(return_value=context)
    browser.close = AsyncMock()
    context.new_page = AsyncMock(return_value=page)
    context.close = AsyncMock()
    manager = MagicMock()
    manager.__aenter__ = AsyncMock(return_value=playwright)
    manager.__aexit__ = AsyncMock(return_value=False)
    if fail_at == "launch":
        playwright.chromium.launch.side_effect = RuntimeError("failure")
    elif fail_at == "context_close":
        context.close.side_effect = RuntimeError("failure")
    elif fail_at == "new_context":
        browser.new_context.side_effect = RuntimeError("failure")
    elif fail_at == "new_page":
        context.new_page.side_effect = RuntimeError("failure")

    async def run():
        async with browser_page(1000) as opened:
            assert opened is page
            if fail_at == "query":
                raise RuntimeError("failure")

    with patch("app.scraping.browser.async_playwright", return_value=manager):
        if fail_at:
            with pytest.raises(RuntimeError):
                asyncio.run(run())
        else:
            asyncio.run(run())
    if fail_at == "launch":
        browser.close.assert_not_awaited()
    else:
        browser.close.assert_awaited_once()
    if fail_at not in {"launch", "new_context"}:
        context.close.assert_awaited_once()
    manager.__aexit__.assert_awaited_once()


def test_browser_rejects_unbounded_timeout():
    async def run():
        async with browser_page(0):
            pytest.fail("Pagina nao deveria abrir")

    with pytest.raises(ValueError):
        asyncio.run(run())
