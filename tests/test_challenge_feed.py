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
