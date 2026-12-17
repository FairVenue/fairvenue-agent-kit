"""Bounded, non-atomic maker operations over the existing one-original SDK."""

from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from time import monotonic
from typing import Any, Literal

from fairvenue_schema6 import AgentError, NativeTestnetClient, ts2

from .models import Account, Amount, Digest, Model, Order, Pending, Submission


class Quote(Model):
    side: Literal["BUY", "SELL"]
    price: Amount
    quantity: Amount
    replace_id: Digest | None = None

    def action(self) -> dict[str, Any]:
        return {
            "type": "place",
            "order": {
                "symbol": "BTCUSDC",
                "order_type": "LIMIT",
                "time_in_force": "GTC",
                "price": self.price,
                "quantity": self.quantity,
                "side": self.side,
                "reduce_only": False,
                "post_only": True,
            },
        }


@dataclass(frozen=True)
class Result:
    index: int
    status: str
    order_id: str | None = None
    canceled_id: str | None = None


async def ready_account(client: NativeTestnetClient) -> Account | None:
    """Recover first. Never assume a timeout or nonce change cleared custody."""
    if client.has_pending_request():
        reply = await client.recover_original()
        if reply["status"] not in ts2.TERMINAL or client.has_pending_request():
            return None
    data = Account.model_validate(await client.account())
    ctx, view = data.context, data.view
    if (
        not ctx
        or not ctx.admission.open
        or not view.trading_enabled
        or view.admission != "open"
        or not view.account
        or not view.market.bids
        or not view.market.asks
        or Decimal(view.market.bids[0].price) >= Decimal(view.market.asks[0].price)
        or any(isinstance(o, Pending) or o.status == "unknown" for o in view.orders)
    ):
        return None
    return data


def working(data: Account, quote: Quote) -> Order | None:
    if not quote.replace_id:
        return None
    old = next((o for o in data.view.orders if o.order_id == quote.replace_id), None)
    if (
        not isinstance(old, Order)
        or old.status not in ("resting", "partially_filled")
        or old.side != quote.side
        or old.reduce_only
        or not old.post_only
        or old.order_type != "LIMIT"
        or old.time_in_force != "GTC"
    ):
        raise AgentError("invalid_order")
    return old


def unchanged(old: Order | None, quote: Quote) -> bool:
    return (
        old is not None
        and Decimal(old.price) == Decimal(quote.price)
        and Decimal(old.remaining) == Decimal(quote.quantity)
    )


def preflight(data: Account, quotes: Sequence[Quote]) -> None:
    market = data.view.market
    ids = set()
    prices = set()
    buys: list[Decimal] = []
    sells: list[Decimal] = []
    for q in quotes:
        price = Decimal(q.price)
        ts2.units(q.price, market.tick_size)
        ts2.units(q.quantity, market.step_size)
        if (
            price <= 0
            or Decimal(q.quantity) <= 0
            or q.replace_id in ids
            or (q.side, price) in prices
        ):
            raise AgentError("invalid_order")
        if q.replace_id:
            ids.add(q.replace_id)
        prices.add((q.side, price))
        working(data, q)
        (buys if q.side == "BUY" else sells).append(price)
    if max([Decimal(market.bids[0].price), *buys]) >= min([Decimal(market.asks[0].price), *sells]):
        raise AgentError("invalid_order")


class Maker:
    """Use one instance per dedicated client. No automatic retry or catch-up."""

    def __init__(self, client: NativeTestnetClient):
        self.client = client
        self.sent: deque[float] = deque()
        self.running = False

    def available(self) -> int:
        now = monotonic()
        while self.sent and now - self.sent[0] >= 60:
            self.sent.popleft()
        # Leave room for reads, recovery and emergency cancels. Not a quota grant.
        return 20 - len(self.sent)

    async def _send(self, action: dict[str, Any], lifetime: int) -> Submission:
        self.sent.append(monotonic())
        result = Submission.model_validate(await self.client.submit(action, lifetime_ms=lifetime))
        if result.recovery.status != "accepted":
            raise AgentError("context_changed")
        return result

    async def batch_place(
        self, quotes: Sequence[Quote], *, live: bool = False, lifetime_ms: int = 120_000
    ) -> list[Result]:
        """Up to 10 post-only GTC targets. Stop at the first failure; never replay a list."""
        if self.running:
            raise AgentError("busy")
        if (
            not 1 <= len(quotes) <= 10
            or type(live) is not bool
            or type(lifetime_ms) is not int
            or not 10_000 <= lifetime_ms <= 82_800_000
        ):
            raise AgentError("invalid_input")
        targets = [Quote.model_validate(q.model_dump()) for q in quotes]
        self.running = True
        try:
            return await self._batch(targets, live, lifetime_ms)
        finally:
            self.running = False

    async def _batch(self, targets: list[Quote], live: bool, lifetime: int) -> list[Result]:
        # Never continue a prior plan across an unresolved send.
        if self.client.has_pending_request():
            return [Result(0, "outcome_unknown")]
        results: list[Result] = []
        data = await ready_account(self.client)
        if data is None:
            return [Result(0, "paused")]
        preflight(data, targets)
        baseline = data.view.history.fill_count
        lineage = data.context.lineage if data.context else None
        for index, quote in enumerate(targets):
            canceled = None
            try:
                if index and live:
                    data = await ready_account(self.client)
                    if (
                        data is None
                        or data.context is None
                        or data.context.lineage != lineage
                        or data.view.history.fill_count != baseline
                    ):
                        results.append(Result(index, "replan"))
                        break
                    preflight(data, [quote])
                old = working(data, quote)
                if unchanged(old, quote):
                    results.append(Result(index, "unchanged", quote.replace_id))
                    continue
                if not live:
                    results.append(Result(index, "would_replace" if old else "would_place"))
                    continue
                if self.available() < (2 if old else 1):
                    results.append(Result(index, "budget"))
                    break
                if old:
                    await self._send({"type": "cancel", "order_id": old.order_id}, 30_000)
                    canceled = old.order_id
                    fresh = await ready_account(self.client)
                    if (
                        not fresh
                        or not fresh.context
                        or fresh.context.lineage != lineage
                        or fresh.view.history.fill_count != baseline
                        or not any(
                            isinstance(o, Order)
                            and o.order_id == old.order_id
                            and o.status == "canceled"
                            and o.filled == old.filled
                            for o in fresh.view.orders
                        )
                    ):
                        results.append(Result(index, "replan", canceled_id=canceled))
                        break
                    preflight(fresh, [quote.model_copy(update={"replace_id": None})])
                reply = await self._send(quote.action(), lifetime)
                results.append(Result(index, "accepted", reply.ack.order_id, canceled))
            except AgentError as error:
                status = "outcome_unknown" if self.client.has_pending_request() else error.code
                results.append(Result(index, status, canceled_id=canceled))
                break
        return results
