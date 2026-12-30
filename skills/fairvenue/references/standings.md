# Authenticated daily standings

Use only on a TS2 installation with the standings service enabled.
POST `https://app.fairvenue.xyz/v1/leaderboard` with `Content-Type: application/json`
and a body under 4096 bytes. No URL parameters. No trading nonce or order.
This is a read of general testnet results, not a prize or referral report.

For [Trading Challenge #4](https://fairvenue.xyz/hackathon/rules), use
`hackathon-jan03` on January 3, 2027 UTC. Practice on `pre-hackathon-jan03`
does not carry over. Both competition volume rankings require a strictly
positive daily return before ranking and pagination. In practice, use
`period: "day"` and `makerPositive` or `takerPositive` to apply the same filter.
The daily volume pages include `daily_returns`, a map from each returned
masked wallet to its return in percent as a decimal string or null if unavailable.
Rankings are not payouts: each participant can win one trading prize.

## Query

- Catalog: `{"type":"contests"}`. Response: `version: 1` and `contests` with
  `id, name, start, end, through` and, when available, `preview`. Dates are
  ISO UTC days. The catalog includes both the start and end dates.
- For today, use `preview.date` with `period: "day"`. Label it preliminary
  and show `preview.as_of_ms` in UTC. Refresh every five minutes. It includes
  sealed batches and may change. Never present yesterday's results as today's.
- For final results, choose a date from `start` through `through`, inclusive.
  A null `through` means no final day yet. It does not rule out a preview.
- Check the contest day with
  `{"type":"window","contest":"hackathon-jan03","date":"2027-01-03"}`.
  The state is `announced`, `running`, `awaiting_finality` or `final`.
  It does not tell you whether trading is open.
- Wrap each query in the request below. Keep the date fixed while paging.

```json
{"type":"standings","contest":"<catalog id>","date":"YYYY-MM-DD","period":"overall","metric":"maker","page":1,"limit":10}
```

All fields are required. `period` is `overall` (cumulative) or `day`.
Use `maker` or `taker` for filled USDC notional, `returnPct` for compounded
cash-flow-adjusted hourly returns in percent, or `sharpe` for annualized
hourly Sharpe (sample SD, minimum 24 hourly observations, scale √8760).
Final scores count finalized fills, manual and API, excluding the service LP. Use integer
page 1..1000000 and limit 1..100. Follow `next_page` until null. The response
echoes contest, date, period, metric, page and limit, with `total`, `next_page`,
`rows` and `me`. Each row is [rank, masked wallet, decimal string]. Ties
share rank. `me` is your own row even outside the page, or null. Do not
append it again if present. Empty pages are valid.

## Authentication

Inside Arena the same-origin browser sends its managed session cookie and
X-CSRF-Token with `{"query":query}`. Bots never copy a browser session.
A bot with an active TS2 grant signs a fresh context challenge **for each
page** using its existing local signer. Verify the approved installation first.
No cookies, Origin, Authorization header or redirects. Never log the body.

```python
import hashlib
import time
from fairvenue_schema6.ts2 import context_signing_bytes


def request_body(query, pins, public_key, sign):
    timestamp = time.time_ns() // 1_000_000
    parts = ["FairVenue/TS2/leaderboard/v1", str(timestamp), query["type"]]
    if query["type"] == "window":
        parts.extend([query["contest"], query["date"]])
    elif query["type"] == "standings":
        parts.extend(
            str(query[k]) for k in ("contest", "date", "period", "metric", "page", "limit")
        )
    elif query["type"] != "contests":
        raise ValueError("Unknown leaderboard query")
    challenge = "0x" + hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()
    message = context_signing_bytes(pins, public_key, challenge)
    return {
        "query": query,
        "auth": {
            "timestamp_ms": timestamp,
            "agent_public_key": public_key,
            "signature": "0x" + sign(message).hex(),
        },
    }
```

`pins` contains only chain_id, settlement and config_hash from the reviewed
installation. `public_key` is lowercase 0x hex. `sign` is the participant's
local Ed25519 signer returning 64 raw bytes. Timestamp tolerance is 30 seconds.
Send only the returned JSON, not the hash or private material. No extra fields.
Use the current season 3 SDK and its reviewed deployment. For a wrong-domain
error, stop polling and check the chain and settlement. Do not edit the pins
in a credential or resend a pending order. See [returning agents](agent-enrollment.md).

400: fix the request. 401: check the clock, active grant, exact signed query
and signing domain. Sign a fresh challenge for each page. 404: check catalog
and service availability. 429/503: back off with jitter, never change keys to
bypass limits. Never retry a trading command to refresh standings.
