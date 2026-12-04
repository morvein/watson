"""Interactive browser windows must remain available after lookup completion."""
import asyncio
from contextlib import redirect_stderr
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import AsyncMock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from modules.base import close_lookup_browser


class Browser:
    def __init__(self, connected=True):
        self.connected = connected
        self.listeners = {}
        self.close = AsyncMock()

    def on(self, event, callback):
        self.listeners[event] = callback

    def remove_listener(self, event, callback):
        self.listeners.pop(event, None)

    def is_connected(self):
        return self.connected

    def user_closes_window(self):
        self.connected = False
        self.listeners["disconnected"](self)


class BrowserWindowTests(unittest.IsolatedAsyncioTestCase):
    async def test_interactive_window_waits_for_user_before_cleanup(self):
        browser = Browser()
        with redirect_stderr(io.StringIO()):
            task = asyncio.create_task(close_lookup_browser(browser, True, "Amazon"))
            await asyncio.sleep(0)
            self.assertFalse(task.done())
            browser.close.assert_not_awaited()
            browser.user_closes_window()
            await task
        browser.close.assert_awaited_once()
        self.assertEqual(browser.listeners, {})

    async def test_headless_window_closes_without_waiting(self):
        browser = Browser()
        await close_lookup_browser(browser, False, "Amazon")
        browser.close.assert_awaited_once()
        self.assertEqual(browser.listeners, {})

    async def test_already_closed_browser_does_not_hang(self):
        browser = Browser(connected=False)
        await asyncio.wait_for(close_lookup_browser(browser, True, "Snapchat"), 0.2)
        browser.close.assert_awaited_once()
        self.assertEqual(browser.listeners, {})

    async def test_ctrl_c_or_deadline_can_cancel_window_wait(self):
        browser = Browser()
        with redirect_stderr(io.StringIO()):
            task = asyncio.create_task(close_lookup_browser(browser, True, "Amazon"))
            await asyncio.sleep(0)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        browser.close.assert_awaited_once()
        self.assertEqual(browser.listeners, {})

    async def test_cancelled_lookup_skips_manual_wait_during_cleanup(self):
        browser = Browser()
        started = asyncio.Event()

        async def lookup():
            try:
                started.set()
                await asyncio.Event().wait()
            finally:
                await close_lookup_browser(browser, True, "Amazon")

        task = asyncio.create_task(lookup())
        await started.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(task, 0.2)
        browser.close.assert_awaited_once()
        self.assertEqual(browser.listeners, {})


if __name__ == "__main__":
    unittest.main()
