# Start here: FairVenue TS2

For chat, use [MCP setup](MCP.md). For Python, use the native SDK below.
Both use the Arbitrum Sepolia testnet and mock USDC. The root package and
its WebSocket examples are for the retired V0 simulator.

With permission to create a separate bot account, use [API enrollment](../skills/fairvenue/references/agent-enrollment.md)
when enabled. Returning bots reuse the original key. For hackathons, check the
[challenge calendar](../README.md#find-the-next-round) and [private standings](../skills/fairvenue/references/standings.md).

## Read market data before connecting a bot

The public testnet order book uses `POST /api/v1/info` with `{"type":"native_market"}`.
Try the [curl example](../README.md#read-the-btcusdc-order-book-without-an-api-key)
or import the [OpenAPI file](openapi.json). No account or signing key is needed for this read.

## First run — no orders

1. Follow the [native setup](../experimental/native-testnet/README.md) at an approved
   revision that includes `fairvenue_bot`. From the repository root install
   `python -m pip install './experimental/native-testnet[bot]'`.
2. Use a dedicated bot key. Complete the signed no-order check with a new private
   continuity directory **once**. On restart use the same database, never initialize again.
3. Stop other clients using this key. Run the [reference loop](../experimental/native-testnet/fairvenue_bot/reference.py):

```sh
python -m fairvenue_bot.reference --installation /private/native-installation.json \
  --credentials /private/downloaded-testnet-agent.json \
  --custody /private/dedicated-continuity/original.sqlite
```

The loop recovers any pending original, reads the account and book, then previews two
post-only levels only if flat, open and clear of working orders. No submit path.
An empty plan means wait, not cancel. It drops old signals on maintenance; Ctrl+C stops it.

## Responses

[Strict Pydantic models](../experimental/native-testnet/fairvenue_bot/models.py)
describe **decoded Python results**, not raw HTTP bodies. Run SDK verification first.
Money stays in decimal strings. Do not log full replies or validation inputs.

| SDK method | Model |
| --- | --- |
| `account()` | `Account` (context is null with `with_context=False`) |
| `market_rules()` | `MarketRules` |
| `submit()`, `run()` | `Submission` (acknowledgment and exact recovery) |
| `recover_original()` | `Recovery` |

```python
from fairvenue_bot.models import Account

schema = Account.model_json_schema()
data = Account.model_validate(await client.account())
```

## Fills and held orders

- Upsert each private fill by **deployment, account, fill_id**. The SDK and MCP derive the
  ID from its lineage, order ID and append-only account ordinal (total fill count minus
  zero-based newest-first index). It survives sealing, finalization and voids.
  An operation can match multiple makers, even at identical prices and times.
  A `not_settled` row reverses a soft observation; don't count it as another fill.
- Only the newest 64 rows are returned. If the count jumps by more than 64, falls,
  or an unsettled fill leaves the window, stop relying on incremental history.
  Reconcile balances and open exposure; request history from the operator if needed.
- An ACK is journaled, not executed. During FairLag, `pending` deliberately has no
  side, quantity or price. Correlate with your own saved order ID. Reserve risk, wait
  for another read or cancel by ID. Never replace it on a timer. This is different
  from an unknown **request** where you must recover before signing anything.

### How do I count partial fills after a reconnect?

Suppose a resting order fills in two parts at the same price. You see fill
`A` for one unit before a reconnect, then `A` and `B` for one unit each in the next
account snapshot. Within the same deployment and account, update `A` and insert `B`.
Count two units so far. Track finalization separately for each fill and reverse the
provisional quantity of any fill that changes to `not_settled`.

## Public book and executions

Only on installations with the new feed enabled. No key, signature or browser session.
Connect to `wss://app.fairvenue.xyz/v1/ts2/market/ws` after the operator confirms activation.
The server pushes full snapshots, not deltas: `schema=fairvenue-ts2-market-stream-v1`,
decimal-string `sequence` and `market` (same shape as `native_market`).
Each snapshot includes up to 20 levels per side and the last 50 public trades.

```python
from fairvenue_bot.stream import snapshots

async for event in snapshots():
    book = event.market
    # Replace, don't append. Keep this consumer fast and handle errors outside it.
    bids, asks, tape = book.bids, book.asks, book.trades
```

A sequence counts **frames**, not matches. Intermediate depth changes may coalesce.
Upsert public trades by deployment and `trade_id`; never join them to your account by price.
On any exception, timeout, sequence gap, tape gap or lineage change invalidate local data,
back off, reconnect and reconcile. The first frame starts a new sequence baseline.
Until enabled, use the existing HTTPS snapshot. Get private fills from `account()` only.

## Batch quotes and replace

```python
from fairvenue_bot.maker import Maker, Quote

maker = Maker(client)  # one instance per dedicated client
plan = [Quote(side="BUY", price="79990", quantity="0.001")]
preview = await maker.batch_place(plan)  # no submit
```

After authorization only, `live=True` submits up to 10 distinct post-only GTC levels
sequentially. For replacement, set `replace_id` to the working order ID and specify
the desired **remaining** quantity. An unchanged level retains priority. A change
cancels, confirms the cancellation on a fresh read, then places a new order with new
priority. This is **not atomic**. A missing order, intervening fill or unknown outcome
can stop the batch. Earlier actions stand. Inspect each result and refresh the account;
never replay the batch. Only pass new targets once; persist the IDs returned on acceptance.

The helper caps its own sends at 20 per rolling minute. TS2 counts placements/settings
(60/min per account) separately from cancels (120/min), with a shared command cap
of 120/min across the venue. Reads/context/recovery share their own limits. No capacity
is guaranteed. Size and position limits, order ownership and shutdown remain your responsibility.

## Error codes and recovery

Use `AgentError.code`, not message text. Check custody **first**, even on cancellation or timeout.

| Code or status | Action |
| --- | --- |
| Pending request, `outcome_unknown`, recovery `unresolved` | Preserve the database. Only `recover_original()` on that same client. Never resend. |
| Recovery `accepted` | Journaled. Read orders, fills and position before deciding again. |
| Recovery `not_placed`, `rejected`, `not_settled` | Terminal. Reconcile, then recompute; never replay a list. |
| `rate_limited`, `admission_closed` | Pause new orders. Respect backoff and check admission again. |
| `busy`, `deadline`, `unavailable`, `context_service`, `context_rate_limit` | Honor retry_after_ms; back off read-only checks with jitter, up to 60 s. |
| `context_wrong_domain` | Stop polling. Check chain 421614 and the settlement loaded by the running process against the current installation. Keep your key and database. |
| `context_transport`, `invalid_proxy` | Check public access with `market_rules()`. For a required HTTP CONNECT tunnel, [configure the SDK proxy](../experimental/native-testnet/README.md#check-connectivity). |
| `rejected`, `invalid_request`, `invalid_order`, `invalid_input`, `unsupported` | Correct the order or setup. Do not automatically loosen protection. |
| `clock_ahead`, `clock_behind` | Sync your clock, then read again. |
| `custody_missing`, `context_changed`, `previous_deployment`, `response_invalid`, other | Stop and inspect. Never recreate keys, pins or custody to clear uncertainty. |

## Stop trading

Stop scheduling orders first. Recover any pending original. With explicit authorization,
`await client.submit({"type":"kill_all"}, lifetime_ms=30_000)` cancels **all** resting
and held orders on the account, including other bots' orders. Check recovery and read back
the account. A truncated history cannot prove the book is clear. Positions remain.
Before continuous trading, arm and verify the dead man's switch and refresh it as a heartbeat.
A stopped process, a disconnected feed or a revoked key does not prove cancellation.
