import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path


def test_challenge_feed() -> None:
    root = Path(__file__).resolve().parents[1]
    feed = json.loads((root / "feed.json").read_text(encoding="utf-8"))
    assert feed["version"] == "https://jsonfeed.org/version/1.1"
    assert feed["feed_url"] in (root / "README.md").read_text(encoding="utf-8")
    items = feed["items"]
    assert items and len({item["id"] for item in items}) == len(items)
    for item in items:
        assert item["title"] and item["content_text"] and item["url"].startswith("https://")
        event = item["_fairvenue"]
        start = datetime.fromisoformat(event["starts_at"])
        end = datetime.fromisoformat(event["ends_at_exclusive"])
        assert start.tzinfo == end.tzinfo == UTC
        assert start < end
        assert Decimal(event["entry_fee_usd"]) == 0
        prizes = event["prizes"]
        assert all(p["places"] > 0 and Decimal(p["usd_per_place"]) > 0 for p in prizes)
        total = sum(p["places"] * Decimal(p["usd_per_place"]) for p in prizes)
        assert total == Decimal(event["prize_pool_usd"])


def test_calendar_boundaries_order_and_prizes() -> None:
    import runpy
    from copy import deepcopy
    from datetime import timedelta

    import pytest

    root = Path(__file__).resolve().parents[1]
    calendar = runpy.run_path(str(root / "examples/challenge_calendar.py"))["calendar"]
    item = json.loads((root / "feed.json").read_text(encoding="utf-8"))["items"][0]
    event = item["_fairvenue"]
    start = datetime.fromisoformat(event["starts_at"])
    end = datetime.fromisoformat(event["ends_at_exclusive"])
    later = deepcopy(item)
    later["id"] += "-later"
    later["_fairvenue"].update(
        starts_at=end.isoformat(), ends_at_exclusive=(end + timedelta(days=1)).isoformat()
    )
    feed = {"items": [later, item, item]}
    first = calendar(feed, start - timedelta(seconds=1))[0]
    assert first["status"] == "upcoming"
    assert first["prize_pool_usd"] == event["prize_pool_usd"]
    assert first["prize_places"] == sum(p["places"] for p in event["prizes"])
    assert [(r["id"], r["status"]) for r in calendar(feed, start)] == [
        (item["id"], "open"),
        (later["id"], "upcoming"),
    ]
    assert [r["id"] for r in calendar(feed, end)] == [later["id"]]
    assert calendar(feed, end + timedelta(days=1)) == []
    event["prize_pool_usd"] = "0"
    with pytest.raises(ValueError, match="breakdown"):
        calendar(feed, start)


def test_january_round_and_december_archive() -> None:
    import runpy

    import pytest

    root = Path(__file__).resolve().parents[1]
    calendar = runpy.run_path(str(root / "examples/challenge_calendar.py"))["calendar"]
    feed = json.loads((root / "feed.json").read_text(encoding="utf-8"))
    rounds = {item["_fairvenue"]["contest_id"]: item for item in feed["items"]}
    december, january = rounds["hackathon-dec22"], rounds["hackathon-jan03"]
    schedule = {"items": [december, january]}
    archived, upcoming = calendar(schedule, datetime(2026, 12, 22, tzinfo=UTC))
    assert archived["prize_pool_usd"] == "50" and archived["prize_places"] == 10
    assert "referral_rewards" not in archived
    assert upcoming["status"] == "upcoming"
    assert calendar(schedule, datetime(2026, 12, 23, tzinfo=UTC)) == [upcoming]
    (row,) = calendar(schedule, datetime(2027, 1, 3, tzinfo=UTC))
    assert row["id"] == "urn:fairvenue:ts2:2027-01-03"
    assert row["status"] == "open"
    assert row["starts_at"] == "2027-01-03T00:00:00+00:00"
    assert row["ends_at_exclusive"] == "2027-01-04T00:00:00+00:00"
    assert calendar(schedule, datetime(2027, 1, 4, tzinfo=UTC)) == []
    assert row["total_prize_pool_usd"] == "100"
    assert row["prize_pool_usd"] == "90" and row["prize_places"] == 12
    assert row["finalized_fills_only"] and row["daily_return_pct_min_exclusive"] == "0"
    for metric in ("maker", "taker"):
        tiers = [p for p in row["prizes"] if p["metric"] == metric]
        assert [(p["first_place"], p["places"], p["usd_per_place"]) for p in tiers] == [
            (1, 1, "15"),
            (2, 1, "10"),
            (3, 4, "5"),
        ]
    rewards = row["referral_rewards"]
    assert rewards["referrers_usd"] == rewards["referred_traders_usd"] == "5"
    assert not rewards["positive_return_required"]
    assert rewards["combinable_with_trading_prize"]
    january["_fairvenue"]["referral_rewards"]["referrers_usd"] = "6"
    with pytest.raises(ValueError, match="referral pools"):
        calendar(schedule, datetime(2027, 1, 3, tzinfo=UTC))
