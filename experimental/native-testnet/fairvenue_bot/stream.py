"""Read-only full TS2 market snapshots. No account data or command transport."""

import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from itertools import pairwise
from time import monotonic

from websockets.asyncio.client import connect

from fairvenue_mcp.market import Market, MarketDataError, parse_market, uint
from fairvenue_schema6 import ts2

URL = "wss://app.fairvenue.xyz/v1/ts2/market/ws"


@dataclass(frozen=True)
class Snapshot:
    sequence: int
    market: Market


def decode(raw: str | bytes, previous: Snapshot | None) -> Snapshot:
    try:
        frame = json.loads(raw)
    except (ValueError, RecursionError):
        raise MarketDataError("Invalid snapshot") from None
    if (
        not isinstance(frame, dict)
        or frame.get("schema") != "fairvenue-ts2-market-stream-v1"
        or not isinstance(frame.get("market"), dict)
    ):
        raise MarketDataError("Wrong feed")
    sequence = uint(frame.get("sequence"))
    if not sequence or (previous and sequence != previous.sequence + 1):
        raise MarketDataError("Sequence gap: discard the book and reconnect")
    market = parse_market(frame["market"], ts2.SETTLEMENT)
    if market.config_hash != ts2.CONFIG_HASH or len(market.trades) > 50:
        raise MarketDataError("Wrong deployment or invalid tape")
    ids = [int(t.trade_id) for t in market.trades]
    if 0 in ids or any(a - b != 1 for a, b in pairwise(ids)):
        raise MarketDataError("Non-contiguous tape")
    if previous is not None:
        old = previous.market
        if market.lineage != old.lineage or market.protocol_time_ms < old.protocol_time_ms:
            raise MarketDataError("Market changed: reconcile before resuming")
        last = int(old.trades[0].trade_id) if old.trades else 0
        newest = ids[0] if ids else 0
        if newest < last or newest - last > len(ids):
            raise MarketDataError("Trade gap: reconcile before resuming")
    return Snapshot(sequence, market)


async def snapshots() -> AsyncIterator[Snapshot]:
    """Start fresh on each connection. On ANY exit discard all cached liquidity."""
    previous = None
    async with connect(
        URL,
        max_size=131072,
        max_queue=2,
        compression=None,
        open_timeout=5,
        close_timeout=2,
        proxy=None,
    ) as socket:
        while True:
            raw = await asyncio.wait_for(socket.recv(), timeout=4)
            previous = decode(raw, previous)
            delivered = monotonic()
            yield previous
            if monotonic() - delivered >= 1:
                raise MarketDataError("Consumer fell behind: discard the book and reconnect")
