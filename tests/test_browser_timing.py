"""Regressions for stalled browser checks and site-requested CAPTCHA."""
import asyncio
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from modules import amazon_web, snapchat
from modules.base import browser_failure_result, run_browser_lookup
from modules.common import Status, normalize

PHONE = normalize("+12025550123")


def grpc(payload):
    return b"\x00" + len(payload).to_bytes(4, "big") + payload


class BrowserDeadlineTests(unittest.IsolatedAsyncioTestCase):
    async def test_deadline_covers_all_steps_and_runs_cleanup(self):
        cleaned = []

        async def lookup(phone, timeout, interactive):
            try:
                await asyncio.sleep(0.03)
                await asyncio.sleep(0.03)
            finally:
                cleaned.append(True)

        with self.assertRaises(TimeoutError):
            await run_browser_lookup(lookup, PHONE, 0.05)
        self.assertEqual(cleaned, [True])

    async def test_default_network_budget_is_capped_per_operation(self):
        lookup = AsyncMock(return_value="result")
        self.assertEqual(await run_browser_lookup(lookup, PHONE, 60), "result")
        lookup.assert_awaited_once_with(PHONE, 15, False)

    async def test_manual_captcha_can_outlast_automatic_budget(self):
        async def lookup(phone, timeout, interactive):
            await asyncio.sleep(0.03)
            return interactive

        self.assertTrue(await run_browser_lookup(lookup, PHONE, 0.01, interactive=True))

    def test_node_connection_timeout_has_specific_diagnostic(self):
        for adapter in (amazon_web.adapter, snapchat.adapter):
            result = browser_failure_result(adapter, RuntimeError("Route.fetch: connect ETIMEDOUT 192.0.2.1:443"), PHONE)
            self.assertEqual(result.error_code, f"{adapter.name}_timeout")
            self.assertEqual(result.status, Status.UNKNOWN)


class SubmissionTimingTests(unittest.IsolatedAsyncioTestCase):
    def snap_route(self, body):
        # A WebLogin CAPTCHA challenge: response code 2, challenge field 12.
        response = SimpleNamespace(status=200, headers={}, body=AsyncMock(return_value=grpc(b"\x08\x02\x3a\x02\x62\x00")))
        request = SimpleNamespace(method="POST", url=snapchat.WEB_LOGIN, post_data_buffer=body)
        return SimpleNamespace(request=request, fetch=AsyncMock(return_value=response),
                               fulfill=AsyncMock(), abort=AsyncMock(), continue_=AsyncMock())

    def identifier(self):
        number = PHONE.e164.encode()
        return grpc(b"\x22" + bytes([len(number)]) + number)

    async def test_headless_captcha_wait_is_bounded_by_lookup_deadline(self):
        guard = snapchat.SubmissionGuard(PHONE, 15000)
        route = self.snap_route(self.identifier())
        await guard(route)
        self.assertFalse(guard.reply.done())
        with self.assertRaises(TimeoutError):
            async with asyncio.timeout(0.05):
                await guard.reply
        await guard(route)
        self.assertEqual(route.fetch.await_count, 1)

    async def test_manual_captcha_waits_for_user(self):
        notify = []
        guard = snapchat.SubmissionGuard(PHONE, 15000, lambda: notify.append(True))
        try:
            await guard(self.snap_route(self.identifier()))
            self.assertEqual(notify, [True])
            self.assertFalse(guard.reply.done())
        finally:
            guard.reply.cancel()

    async def test_site_can_finish_invisible_captcha_after_three_seconds(self):
        guard = snapchat.SubmissionGuard(PHONE, 15000)
        try:
            await guard(self.snap_route(self.identifier()))
            # A valid site continuation may arrive after the former 3-second cutoff.
            await asyncio.sleep(3.1)
            self.assertFalse(guard.reply.done())
            # ChallengeAnswer field 13 contains CaptchaChallengeAnswer field 1.
            answer = b"\x32\x05\x6a\x03\x0a\x01x"
            route = self.snap_route(grpc(answer))
            route.fetch.return_value.body.return_value = grpc(b"\x08\x0b")
            await guard(route)
            status, _ = await guard.reply
            self.assertEqual(status, Status.NOT_LINKED)
        finally:
            guard.reply.cancel()

    async def test_amazon_unrecognized_redirect_reports_path_without_query_tokens(self):
        guard = amazon_web.AmazonGuard(PHONE, 15000, interactive=True)
        guard.identifier_path = "/ax/claim"
        request = SimpleNamespace(method="POST", url="https://www.amazon.com/ax/claim", post_data="email=%2B12025550123")
        response = SimpleNamespace(status=302, headers={"location": "/ap/new-step?token=secret&email=%2B12025550123"})
        route = SimpleNamespace(request=request, fetch=AsyncMock(return_value=response),
                                fulfill=AsyncMock(), abort=AsyncMock(), continue_=AsyncMock())
        await guard(route)
        result = await guard.reply
        self.assertEqual(result.extra, {"redirect_path": "/ap/new-step"})
        self.assertNotIn("secret", str(result))
        route.abort.assert_awaited_once()

    async def test_amazon_post_preserving_redirect_never_repeats_submission(self):
        for status in (307, 308):
            guard = amazon_web.AmazonGuard(PHONE, 15000)
            guard.identifier_path = "/ax/claim"
            request = SimpleNamespace(method="POST", url="https://www.amazon.com/ax/claim", post_data="email=%2B12025550123")
            response = SimpleNamespace(status=status, headers={"location": "/ax/claim"})
            route = SimpleNamespace(request=request, fetch=AsyncMock(return_value=response),
                                    fulfill=AsyncMock(), abort=AsyncMock(), continue_=AsyncMock())
            await guard(route)
            self.assertEqual((await guard.reply).outcome, "action_required")
            await guard(route)
            self.assertEqual(route.fetch.await_count, 1)
            route.fulfill.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
