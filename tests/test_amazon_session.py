"""Saved Amazon sessions must survive closing and reopening Chrome."""
import asyncio
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import AsyncMock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from modules.amazon_web import adapter, open_amazon_context
from modules.base import browser_failure_result, close_lookup_browser
from modules.common import Status, normalize


class AmazonSessionTests(unittest.IsolatedAsyncioTestCase):
    async def test_manual_and_automatic_runs_use_the_same_profile(self):
        from types import SimpleNamespace
        launcher = AsyncMock()
        playwright = SimpleNamespace(chromium=SimpleNamespace(launch_persistent_context=launcher))
        with tempfile.TemporaryDirectory(prefix="watson-profile-config-") as folder:
            await open_amazon_context(playwright, interactive=True, profile_dir=folder)
            await open_amazon_context(playwright, interactive=False, profile_dir=folder)
        manual, automatic = launcher.call_args_list
        self.assertEqual(manual.kwargs["user_data_dir"], automatic.kwargs["user_data_dir"])
        self.assertFalse(manual.kwargs["headless"])
        self.assertTrue(automatic.kwargs["headless"])

    async def test_profile_cleanup_closes_context_gracefully(self):
        from types import SimpleNamespace
        browser = SimpleNamespace(close=AsyncMock())
        close_context = AsyncMock()
        await close_lookup_browser(browser, False, "Amazon", close=close_context)
        close_context.assert_awaited_once()
        browser.close.assert_not_awaited()

    def test_profile_lock_has_an_actionable_result(self):
        result = browser_failure_result(adapter, RuntimeError("Failed to create a ProcessSingleton for the profile directory"), normalize("+12025550123"))
        self.assertEqual(result.status, Status.USER_ACTION_REQUIRED)
        self.assertEqual(result.error_code, "amazon_browser_profile_in_use")

    @unittest.skipUnless(os.environ.get("WATSON_BROWSER_TESTS") == "1", "Set WATSON_BROWSER_TESTS=1 to run real Chrome persistence checks")
    async def test_real_chrome_retains_cookies_and_local_storage(self):
        from playwright.async_api import async_playwright
        url = "https://www.amazon.com/watson-session-test"
        with tempfile.TemporaryDirectory(prefix="watson-profile-persistence-") as folder:
            async with async_playwright() as playwright:
                context = await open_amazon_context(playwright, profile_dir=folder)
                try:
                    await context.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html", body="<p>Local session fixture</p>"))
                    page = context.pages[0]
                    await page.goto(url)
                    await page.evaluate("localStorage.setItem('watson_session_fixture', 'saved')")
                    await context.add_cookies([{"name": "watson_fixture", "value": "saved", "url": url, "expires": time.time() + 3600, "secure": True, "httpOnly": True}])
                finally:
                    await close_lookup_browser(context.browser, False, "Amazon", close=context.close)
                context = await open_amazon_context(playwright, profile_dir=folder)
                try:
                    await context.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html", body="<p>Local session fixture</p>"))
                    page = context.pages[0]
                    await page.goto(url)
                    self.assertEqual(await page.evaluate("localStorage.getItem('watson_session_fixture')"), "saved")
                    cookies = {cookie["name"]: cookie["value"] for cookie in await context.cookies(url)}
                    self.assertEqual(cookies.get("watson_fixture"), "saved")
                finally:
                    await close_lookup_browser(context.browser, False, "Amazon", close=context.close)


if __name__ == "__main__":
    unittest.main()
