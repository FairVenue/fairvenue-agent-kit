"""The signed fixture and local socket only. No live endpoints or credentials."""

import json
import tempfile
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from fairvenue_bot.maker import Maker, Quote, ready_account
from fairvenue_bot.models import Account, MarketRules, Recovery, Submission
from fairvenue_bot.reference import previews
from fairvenue_bot.stream import decode
from fairvenue_mcp.market import MarketDataError
from fairvenue_schema6 import AgentError

from test_native_testnet import NativeFixture

A = Quote(side="BUY", price="79980", quantity="0.002")
B = Quote(side="SELL", price="80020", quantity="0.001")


class BotTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.f = NativeFixture()
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.client = self.f.client(self.directory.name)
        self.addCleanup(self.client.close)
        self.maker = Maker(self.client)
        self.held = self.f.view["orders"].pop(1)
        self.old = self.f.view["orders"][0]
        self.old["detail"]["post_only"] = True
        self.replace = A.model_copy(update={"replace_id": self.old["order_id"]})

    async def test_sdk_shapes_and_held(self):
        MarketRules.model_validate(await self.client.market_rules())
        self.f.view["orders"].append(self.held)
        data = await self.client.account()
        Account.model_validate(data)
        data["view"]["orders"][-1]["side"] = "BUY"
        with self.assertRaises(ValidationError):
            Account.model_validate(data)
        self.assertIsNone(await ready_account(self.client))
        self.assertEqual((await self.maker.batch_place([A], live=True))[0].status, "paused")
        self.assertEqual(self.f.calls["admit"], 0)

    async def test_preview_survives_maintenance_and_does_not_catch_up(self):
        self.f.view["orders"] = []
        self.f.view["account"]["soft"]["position_quantity"] = "0"
        self.f.context["admission"] = {"open": False, "reasons": ["funding_owed"]}
        loop = previews(self.client)
        with patch("fairvenue_bot.reference.asyncio.sleep") as sleep:
            elapsed = 0
            while elapsed < 1200:
                self.assertEqual(await anext(loop), [])
                if sleep.await_args:
                    elapsed += sleep.await_args.args[0]
            self.f.view["market"]["book"]["bids"][0]["price"] = "79990"
            self.f.context["admission"] = {"open": True, "reasons": []}
            plan = await anext(loop)
            self.assertEqual([q.price for q in plan], ["79990", "80000.2"])
            await loop.aclose()
        self.assertEqual(self.f.calls["admit"], 0)

    async def test_no_churn_or_partial_bad_input(self):
        same = self.replace.model_copy(update={"price": "79990.0"})
        self.assertEqual((await self.maker.batch_place([same], live=True))[0].status, "unchanged")
        self.assertEqual((await self.maker.batch_place([A]))[0].status, "would_place")
        with self.assertRaises(AgentError):
            await self.maker.batch_place(
                [A, B.model_copy(update={"quantity": "0.0011"})], live=True
            )
        self.assertEqual(self.f.calls["admit"], 0)

    async def test_replace_requires_readback_and_stops_on_fill(self):
        def filled(view):
            if self.f.calls["admit"]:
                view["orders"][0]["status"] = "canceled"
                view["orders"][0]["detail"]["filled_lots"] = "2"

        self.f.view_edit = filled
        result = await self.maker.batch_place([self.replace, B], live=True)
        self.assertEqual(result[0].status, "replan")
        self.assertEqual([r["action"]["type"] for r in self.f.admitted()], ["cancel"])

    async def test_successful_replace_and_batch(self):
        def canceled(view):
            if self.f.calls["admit"]:
                view["orders"][0]["status"] = "canceled"

        self.f.view_edit = canceled
        result = await self.maker.batch_place([self.replace, B], live=True)
        self.assertEqual([r.status for r in result], ["accepted", "accepted"])
        self.assertEqual(
            [r["action"]["type"] for r in self.f.admitted()], ["cancel", "order", "order"]
        )
        self.assertEqual(result[0].canceled_id, self.old["order_id"])

    async def test_lost_reply_blocks_next_and_recovery_is_read_only(self):
        self.f.lost_reply = True
        result = await self.maker.batch_place([A, B], live=True)
        self.assertEqual([r.status for r in result], ["outcome_unknown"])
        self.f.recovery_status = "unknown"
        self.assertIsNone(await ready_account(self.client))
        self.f.recovery_status = None
        self.assertIsNotNone(await ready_account(self.client))
        self.assertEqual(self.f.calls["admit"], 1)

    async def test_budget_and_models(self):
        with patch.object(self.maker, "available", return_value=1):
            result = await self.maker.batch_place([self.replace], live=True)
            self.assertEqual(result[0].status, "budget")
        self.assertFalse(self.f.admitted())
        result = await self.client.submit(A.action(), lifetime_ms=30000)
        Submission.model_validate(result)
        Recovery.model_validate(result["recovery"])

    def test_gap_rejects_and_new_connection_starts_fresh(self):
        def frame(n):
            return json.dumps(
                {
                    "schema": "fairvenue-ts2-market-stream-v1",
                    "sequence": str(n),
                    "market": self.f.market,
                }
            )

        first = decode(frame(6), None)
        second = decode(frame(7), first)
        for n in (6, 7, 9):
            with self.assertRaises(MarketDataError):
                decode(frame(n), second)
        self.assertEqual(decode(frame(9), None).sequence, 9)
        self.f.market["trades"][0]["trade_id"] = "70"
        with self.assertRaises(MarketDataError):
            decode(frame(8), second)
        self.f.market["config_hash"] = "0x" + "00" * 32
        with self.assertRaises(MarketDataError):
            decode(frame(8), None)
