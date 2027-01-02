"""Reference loop: a preview only. This module has no path to submit or cancel."""

import argparse
import asyncio
from collections.abc import AsyncIterator
from decimal import Decimal
from secrets import randbelow

from fairvenue_schema6 import AgentError, NativeTestnetClient, load_native_testnet_installation

from .maker import Quote, ready_account

PIN = "dd7c6b520d03f1b50372d810a10b53612b5a9732db66f4e84cdfbc59c8dfef98"


async def previews(client: NativeTestnetClient) -> AsyncIterator[list[Quote]]:
    """Discard the old plan on every iteration, including maintenance and restart."""
    backoff = 2
    while True:
        delay = 0.0
        try:
            account = await ready_account(client)
        except AgentError as error:
            if error.code not in {
                "busy",
                "unavailable",
                "context_service",
                "context_transport",
                "context_rate_limit",
                "deadline",
                "outcome_unknown",
                "admission_closed",
                "rate_limited",
            }:
                raise
            delay = (error.retry_after_ms or 0) / 1000
            account = None
        if account is None:
            yield []
            await asyncio.sleep(max(delay, backoff + randbelow(1000) / 1000))
            backoff = min(60, backoff * 2)
            continue
        backoff = 2
        view = account.view
        # A capped history cannot certify that no working order exists.
        if (
            not view.account
            or Decimal(view.account.position_quantity) != 0
            or view.history.orders_truncated
            or any(o.status in ("resting", "partially_filled", "not_in_book") for o in view.orders)
        ):
            yield []
        else:
            yield [
                Quote(side="BUY", price=view.market.bids[0].price, quantity=view.market.step_size),
                Quote(side="SELL", price=view.market.asks[0].price, quantity=view.market.step_size),
            ]
        await asyncio.sleep(5)


async def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only TS2 preview using established custody")
    for name in ("installation", "credentials", "custody"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    pins = load_native_testnet_installation(args.installation, expected_sha256=PIN)
    client = NativeTestnetClient.from_credentials(
        args.credentials,
        policy=pins.policy,
        approved_api_url=pins.api_url,
        custody_path=args.custody,
        initialize=False,
    )
    try:
        async for plan in previews(client):
            print("Dry run:", len(plan), "candidate levels. Nothing sent.")
    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(main())
