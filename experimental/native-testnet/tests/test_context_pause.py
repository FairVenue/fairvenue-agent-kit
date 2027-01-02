import os
import tempfile
import unittest
from unittest.mock import patch

from fairvenue_schema6 import AgentError, ts2

from test_native_testnet import NativeFixture


class ContextPauseTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.fixture = NativeFixture()
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        os.chmod(directory.name, 0o700)
        self.client = self.fixture.client(directory.name)
        self.addCleanup(self.client.close)

    async def test_domain_pause_checks_public_pins_before_signing_again(self):
        with patch.object(
            self.client, "_post", side_effect=AgentError("context_wrong_domain")
        ) as post:
            for _ in range(3):
                with self.assertRaises(AgentError) as error:
                    await self.client.snapshot()
                self.assertEqual(error.exception.code, "context_wrong_domain")
            self.assertEqual(post.await_count, 1)
        self.assertIsNone(self.client.last_context())
        with patch.object(self.client._signer, "sign_bytes", side_effect=AssertionError):
            for field in ("settlement", "chain_id", "config_hash"):
                self.client._domain_check_after = 0
                with patch.dict(self.fixture.market, {field: None}):
                    with self.assertRaises(AgentError) as blocked:
                        await self.client.snapshot()
                    self.assertEqual(blocked.exception.code, "context_wrong_domain")
                with self.assertRaises(AgentError):
                    await self.client.snapshot()
        self.assertEqual(self.fixture.calls["info"], 3)
        self.assertEqual(self.fixture.calls["context"], 0)
        self.client._domain_check_after = 0
        await self.client.snapshot()
        await self.client.snapshot()
        self.assertEqual(self.fixture.calls["info"], 4)
        self.assertEqual(self.fixture.calls["context"], 2)
        self.assertEqual(self.fixture.calls["admit"], 0)
        self.assertEqual(self.client.settlement, ts2.PINS["settlement"])
