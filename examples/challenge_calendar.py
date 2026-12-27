"""List live and upcoming competitions from a FairVenue feed on stdin. Python 3.11+."""

import json
import sys
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any


def instant(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("A contest timestamp must specify its time zone")
    return parsed.astimezone(UTC)


def calendar(feed: dict[str, Any], now: datetime) -> list[dict[str, Any]]:
    """Use half-open windows and stable IDs, regardless of feed order."""
    if now.tzinfo is None:
        raise ValueError("Supply a timezone-aware clock")
    seen: set[str] = set()
    rows = []
    for item in feed["items"]:
        event = item["_fairvenue"]
        start = instant(event["starts_at"])
        end = instant(event["ends_at_exclusive"])
        if start >= end:
            raise ValueError("Invalid contest window")
        if now >= end or item["id"] in seen:
            continue
        seen.add(item["id"])
        prizes = event["prizes"]
        pool = Decimal(event["prize_pool_usd"])
        if sum(Decimal(p["usd_per_place"]) * p["places"] for p in prizes) != pool:
            raise ValueError("Prize breakdown does not match pool")
        referrals = Decimal(0)
        if "referral_rewards" in event:
            rewards = event["referral_rewards"]
            referrals = Decimal(rewards["referrers_usd"]) + Decimal(rewards["referred_traders_usd"])
        if pool + referrals != Decimal(event.get("total_prize_pool_usd", pool)):
            raise ValueError("Trading and referral pools do not match total")
        optional = ("total_prize_pool_usd", "trading_prize_rule", "referral_rewards")
        rows.append(
            {
                **{k: event[k] for k in optional if k in event},
                "prize_pool_usd": str(pool),
                "prize_places": sum(p["places"] for p in prizes),
                "id": item["id"],
                "status": "open" if now >= start else "upcoming",
                "starts_at": start.isoformat(),
                "ends_at_exclusive": end.isoformat(),
                "entry_fee_usd": event["entry_fee_usd"],
                "prizes": prizes,
                "daily_return_pct_min_exclusive": event["daily_return_pct_min_exclusive"],
                "finalized_fills_only": event["finalized_fills_only"],
                "rules_url": event["rules_url"],
            }
        )
    return sorted(
        rows,
        key=lambda r: (0, r["ends_at_exclusive"]) if r["status"] == "open" else (1, r["starts_at"]),
    )


if __name__ == "__main__":
    print(json.dumps(calendar(json.load(sys.stdin), datetime.now(UTC)), indent=2))
