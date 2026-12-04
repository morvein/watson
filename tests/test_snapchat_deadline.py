"""Default Snapchat deadlines must be overridable without restarting checks."""
import asyncio
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from modules import snapchat
from modules.common import Result, Status, normalize, run_checks

PHONE = normalize("+12025550123")


class SnapchatDeadlineTests(unittest.IsolatedAsyncioTestCase):
    async def run_snapchat(self, workflow, *, default=0.03, timeout=None, manual=False):
        check = AsyncMock(side_effect=workflow)
        with patch.object(snapchat.adapter, "default_timeout", default), patch.object(snapchat.adapter, "check", check):
            results, interrupted = await run_checks(PHONE, [snapchat.adapter], None,
                {"_allow_recovery": True, "_snapchat_interactive": manual}, timeout=timeout)
        self.assertFalse(interrupted)
        check.assert_awaited_once()  # No retry or second identifier submission.
        return results[0]

    async def test_default_deadline_includes_all_phases_and_runs_cleanup(self):
        cleaned = []
        async def workflow(*_):
            try:
                await asyncio.sleep(0.02)  # Browser initialization.
                await asyncio.sleep(0.02)  # Result/CAPTCHA continuation.
                return Result("snapchat", Status.NOT_LINKED, "test", "Not found")
            finally:
                cleaned.append(True)
        result = await self.run_snapchat(workflow)
        self.assertEqual(result.status, Status.UNKNOWN)
        self.assertEqual(result.error_code, "snapchat_timeout")
        self.assertIn("--timeout 50", result.reason)
        self.assertEqual(cleaned, [True])

    async def test_explicit_timeout_extends_default(self):
        async def workflow(*_):
            await asyncio.sleep(0.05)
            return Result("snapchat", Status.NOT_LINKED, "test", "Not found")
        result = await self.run_snapchat(workflow, timeout=0.2)
        self.assertEqual(result.status, Status.NOT_LINKED)

    async def test_explicit_shorter_timeout_still_limits_run(self):
        async def workflow(*_):
            await asyncio.sleep(0.05)
            return Result("snapchat", Status.NOT_LINKED, "test", "Not found")
        result = await self.run_snapchat(workflow, default=0.2, timeout=0.02)
        self.assertEqual(result.error_code, "snapchat_timeout")

    async def test_early_conclusive_answer_is_preserved(self):
        async def workflow(*_):
            return Result("snapchat", Status.NOT_LINKED, "test", "Not found")
        result = await self.run_snapchat(workflow)
        self.assertEqual(result.status, Status.NOT_LINKED)
        self.assertIsNone(result.error_code)

    async def test_manual_window_does_not_get_automatic_default_deadline(self):
        async def workflow(*_):
            await asyncio.sleep(0.05)
            return Result("snapchat", Status.NOT_LINKED, "test", "Not found")
        result = await self.run_snapchat(workflow, manual=True)
        self.assertEqual(result.status, Status.NOT_LINKED)

    async def test_manual_window_respects_explicit_timeout(self):
        async def workflow(*_):
            await asyncio.sleep(0.05)
        result = await self.run_snapchat(workflow, manual=True, timeout=0.02)
        self.assertEqual(result.error_code, "snapchat_timeout")

    async def test_other_services_keep_existing_timeout_behavior(self):
        async def workflow(*_):
            await asyncio.sleep(0.05)
            return Result("other", Status.NOT_LINKED, "test", "Not found")
        adapter = SimpleNamespace(name="other", method="test", source_url="", check=workflow)
        results, _ = await run_checks(PHONE, [adapter], None, {})
        self.assertEqual(results[0].status, Status.NOT_LINKED)
        results, _ = await run_checks(PHONE, [adapter], None, {}, timeout=0.01)
        self.assertEqual(results[0].error_code, "deadline_exceeded")


if __name__ == "__main__":
    unittest.main()
