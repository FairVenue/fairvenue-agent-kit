# Native TESTNET agent setup (TS2 season 3)

Use this branch only after the operator approves the exact native API installation. This is
custodial, operator-administered Arbitrum Sepolia TESTNET with mock USDC, not production funds or
independently verified L1 finality. A packaged pin file is not proof of live access or release GO.
Never select this branch just because `app.fairvenue.xyz` resolves or a server says to trust it.

For a standalone account, use [HTTP enrollment](agent-enrollment.md).
Returning bots sign a fresh challenge with the same key. For a Google account,
use [Arena key setup](native-testnet.md#guide-the-user-to-a-new-key). Never edit a credential
to change its deployment.

Season 3 proves fills only. The ZK proof checks every executed fill: its signed order and
delegation, limit price, expiry, fees, margin and balances. Cancels, cancel-all and the dead man's
switch are enforced by the operator's matching engine and journal, not by the proof. So the
proof does not show that no fill followed an accepted cancel. Never describe it that way.

With the `fairvenue` MCP server connected, its tools run every step below for you: pins,
private key import, continuity, signed context, orders and recovery. See [mcp.md](mcp.md). The
rest of this page is the same flow in the Python SDK, for standalone bots.

For a separate account without a browser, follow [API-only registration](agent-enrollment.md).
For rankings use the [authenticated standings API](standings.md) when enabled.

## Guide the user to a new key

Give the direct [native TESTNET key setup](https://app.fairvenue.xyz/?setup=api-key#native-agent-key)
link only for that separately approved origin. For an operator-approved alternate installation,
use its origin plus `/?setup=api-key#native-agent-key`. Ask the user to sign in with Google,
click **Create API key & download JSON**, then say done. The button turns on as soon as the
account has its 1,050 test USDC. Season 3 credits them once per account right after sign-in, and
the matching mock-token deposit on Arbitrum Sepolia follows in the background. Trading never
waits for it. Withdrawals do. This creates a dedicated browser-generated Ed25519 bot key, not the
terminal UI key. No MetaMask is needed for managed TESTNET users. Google/session cookies never
authorize bot requests.

The download is a `fairvenue-ts2-testnet-agent-v1` file. Help find it and copy it, without
overwriting any existing file, to an owner-only, git-excluded path. The key file must be `0400`
or `0600`. Ask for its path, never its contents. Do not print, upload, paste, screenshot or load
its seed into model context. The SDK reads it locally. Lost private keys remain lost.
Do not create accounts, keys or orders automatically just because the skill was installed.

Check `expires_at_ms` for the key's expiry. Before switching keys, resolve any
pending original with `recover_original()`. Give the new key its own continuity database.

## Install the exact SDK and independent public pins

Clone `https://github.com/FairVenue/fairvenue-agent-kit`, detach at the operator-reviewed commit
containing `experimental/native-testnet`, use Python 3.11+ and install that directory:

```sh
git clone https://github.com/FairVenue/fairvenue-agent-kit.git
cd fairvenue-agent-kit
git checkout --detach REVIEWED_COMMIT
python3.12 -m venv .native-venv
. .native-venv/bin/activate
python -m pip install ./experimental/native-testnet
```

`REVIEWED_COMMIT` must be supplied and checked, not replaced by `main` or an invented pin. Installing
the root `fairvenue` package gives the old V0 client. Native bots import `fairvenue_schema6`.
No same-named PyPI package is approved.

The public pin artifact is
`experimental/native-testnet/fairvenue_schema6/deployments/arbitrum-sepolia-ts2.json` at that
reviewed commit. Its SHA256 is
`dd7c6b520d03f1b50372d810a10b53612b5a9732db66f4e84cdfbc59c8dfef98`.
Have the operator approve that exact artifact and HTTPS API origin independently of the agent
credential and any API response. Copy it to a fresh owner-private file, without overwriting an
established installation. The loader checks its held FD, hash, deployment and origin before any
HTTP. Never calculate a new expected hash to accept an unexplained replacement file.

It binds chain `421614`, TS2 season 3 settlement `0x17f70948a06e8e203d247f811fbb0efd2e3f74c2`,
config hash `0xade042f0f9feeb8877594db23113dee1becca579dee4622debea8b89949c35fd` and the `/v1`
agent endpoints. These are TESTNET pins, not wallet keys. A different deployment needs separately
reviewed pins and a new kit release, never a caller-selected server or pins from the credential.

## First connection: signed context, NO order

Create a dedicated private `0700` continuity directory separate from credentials, installation
pins and any other strategy. It must survive restart. Only the very first install uses
`initialize=True`. Use `False` thereafter. With `False` and no database there, the client raises
`custody_missing`. Do not recreate a missing established namespace.
Adapt paths only. Keep the independently approved SHA256:

```python
import asyncio

from fairvenue_schema6 import NativeTestnetClient, load_native_testnet_installation


async def no_order_dry_run():
    installed = load_native_testnet_installation(
        "/private/native-installation.json",
        expected_sha256="dd7c6b520d03f1b50372d810a10b53612b5a9732db66f4e84cdfbc59c8dfef98",
    )
    client = NativeTestnetClient.from_credentials(
        "/private/downloaded-testnet-agent.json",
        policy=installed.policy,
        approved_api_url=installed.api_url,
        custody_path="/private/dedicated-continuity/original.sqlite",
        initialize=True,  # FIRST install only. False on every restart.
    )
    try:
        await client.snapshot()  # Ed25519-signed agent context only. No admit, no order.
        print("Native TESTNET context verified. No order submitted.")
    finally:
        client.close()


asyncio.run(no_order_dry_run())
```

An unavailable, expired, revoked or foreign context is a recoverable setup failure, not permission
to use V0 or V4, change pins, rotate a key, reset custody or repeat funding. Report a bounded error
code, not a context object, grant, signed request or traceback containing upstream data.

On `context_wrong_domain`, stop polling and compare the running SDK's chain and
settlement with the current installation. On `context_transport`, check
`market_rules()` separately. For networks requiring an HTTP CONNECT tunnel,
the operator can set `FAIRVENUE_HTTPS_PROXY=http://host:port` without credentials.
Back off on `context_service` or `context_rate_limit`. Do not retry a command.

## Authorized trading and exact-original recovery

Before any trade agree on size, price or slippage protection and strategy scope. `snapshot()`
returns the signed TS2 context (account fee mode, leverage, open batch, admission) and
`next_nonce`, the next account command nonce. No numeric account ID or market_id0 is used.
`run({"nonce": snapshot["next_nonce"], "expiresAtMs": "...", "action": {...}})` signs one TS2
request locally with one Ed25519 signature over its exact native bytes, retains that public
original durably and sends one admit. It does not translate a V0 or V4 envelope.
`submit(action, lifetime_ms=...)` does the same with one signed context read: it takes the
nonce from that read and signs an expiry `lifetime_ms` ahead, never past the key's expiry.
Expiries count from the exchange's clock once an `account()` read has shown it, so a local clock
that jumps later (as on WSL2) changes nothing. If the clock runs more than 30 seconds fast or slow
before that, a refused read raises `clock_ahead` or `clock_behind`. Sync it (Windows Time
service, or `sudo hwclock -s` on WSL2) and retry.

`account()` is the bot-signed account read (`/v1/ts2/agent/read`, no nonce, no order). It
returns the signed context (fee mode, leverage, admission) and the strict view: wallet balance,
reserved and locked margin, realized PnL, funding paid, the position and its entry price, the
latest 64 orders and fills as exact decimal strings with each fill's settlement state, the book
and the mark. `history` gives the full counts. Older rows cannot be paged yet, so keep your own
log of fills. FairLag-held orders show no side, price or size. A fill in `not_settled` is final:
its batch was voided, for example when the exchange moved to a new lineage. It never takes effect,
and balances do not include it. Batch numbers repeat across lineages, so match lineage and batch
together. It is soft, operator-trusted state. The context's `batch_number` is the open soft batch, so the settled batch on chain
usually lags it. `settled.finalized_at_block` stays `null` until the settlement's block is
final, which can take minutes after its transaction.

Actions keep their shape:

- `place` with an `order` of `symbol`, `side`, `order_type`, `time_in_force`, `price`,
  `quantity`, `reduce_only` and `post_only`. Price and quantity are exact decimal strings that must
  be whole ticks and whole lots of the public market (`tick_size` and `step_size` from
  `native_market`). Off-grid input raises `invalid_order` before anything is signed. Nothing is
  rounded. `LIMIT` takes `GTC` (resting, `post_only` for makers), `IOC` or `FOK`. Use
  `reduce_only` for closes. A `MARKET` order (`IOC` or `FOK`) signs a protection bound: its price
  rounded away from the book, or with `price` `None` a bound `max_slippage_bps` (an int from 1 to
  1000, default 50, the browser's 0.5%) beyond the best opposite price, or beyond the mark when
  that side is empty. `expiresAtMs` is the order's lifetime: up to 23 hours for `GTC`, about 30
  seconds for one-shot orders, never past the key's expiry. The server refuses an `IOC`, `FOK` or
  `MARKET` order that expires more than 60 seconds after admission, with a plain `rejected`.
  `submit` refuses a one-shot `lifetime_ms` above 60 seconds with `invalid_input` before signing.
  Every order carries the account's fee mode.
- `cancel` with the 0x `order_id` from the order's ACK (`result["ack"]["order_id"]`). Cancel
  only orders that `account()` still shows open.
- `kill_all` cancels every resting and FairLag-held order of the account at once.
- `{"type": "fee_mode", "mode": "PNL"}` (or `"FIXED"`), `{"type": "leverage", "leverage": "5"}`
  (`"1"` to `"100"`) and `{"type": "dead_man_switch", "deadline_ms": "..."}` are account
  commands with one strictly increasing nonce per account and key. The fee mode changes only with
  no position and no working orders. Leverage can fall only with no position and no working
  orders. The operator can keep fee mode and leverage closed (`admission_closed`).
- The dead man's switch fires once the operator's clock passes `deadline_ms` and cancels every
  working order, including orders placed after arming. Firing disarms it, so re-arm it as a
  heartbeat. Base the deadline on your wall clock, at least 30 seconds ahead, never on the
  context's `protocol_time_ms`, which can lag. Admission can take seconds, and a rejected arm
  protects nothing.
- `modify` raises `unsupported`: cancel and place a new order.

While the signed context shows admission closed, `run` and `submit` sign only cancels, kill-all
and, while the mark catches up (`mark_lagging`), reduce-only orders. Anything else raises
`admission_closed` before anything is signed, and `client.last_context()["admission"]["reasons"]`
says why (for example `funding_owed`, when only cancels work).

Use these only with separately authorized scope. Read the reviewed package protocol rather than
inventing a Binance-shaped action. An ACK is the operator journal's soft answer, not a fill, SP1
proof or L1 finality. Matching follows after FairLag. `accepted` means journaled, not filled: an
IOC or FOK order that cannot fill ends `canceled` with 0 fills, and the FairLag hold is usually
over by the time admit returns. A MARKET or IOC order larger than the book fills what is there
and cancels the rest, so compare `filled` with the size you asked for. Check actual fills and their settlement with `account()`. TS2
admits into the open batch continuously while earlier batches settle, but admission can still
close for a while (reported as `admission_closed`). Do not loosen expiry or FairLag to make a
request pass.

A failed `run()` has two kinds of error. An `AgentError` whose `code` is a `not_placed` reason is
definitive: the server refused before any durable effect and the SDK already cleared the retained
original. Build a fresh request from a new `snapshot()`. The reasons are `rejected` (the exchange
refused it, for example margin or a post-only order that would cross), `invalid_request` (fix the
cause first), `rate_limited` (back off, then retry) and `admission_closed` (trading or settings
paused, retry later). No other code means "not placed". Branch on `error.code`, never on the
message text.

A client runs one call at a time, and each call raises `deadline` when its `timeout_ms` runs out.
A read (`account()`, `snapshot()`, `market_rules()` or `recover_original()`) that passes its
deadline no longer holds the client, so the next call goes out at once. A signed call that passes
its deadline still holds the client until its request ends, to keep its outcome safe. A call made
meanwhile raises `busy`. Its `retry_after_ms`, when set, says how many milliseconds to wait.

After `outcome_unknown` (timeout, 5xx or an unverifiable reply), preserve the same private
continuity database and call `recover_original()`. It performs only `/v1/agent/recovery` with the
exact retained signed original. It never sends admit again. `accepted` (journaled), `rejected`
(journaled native rejection), `not_placed` (never journaled and past its own expiry, reason
`expired_never_admitted`) and `not_settled` (its batch was voided, it never takes effect) clear
it. The result's `order_id` names a recovered order, so an accepted one can be cancelled. After
those, build a new request if it is still wanted. `unresolved` or corrupt custody remain
blocked. Only the server's exact lookup answer resolves it. Your own clock, a new batch or a moved
nonce is not evidence. Never reset, reprice, retime, resign or resend the original. Each strategy
or process needs a dedicated key and custody. If a request was retained but never reached the
server, the lookup answers `unresolved` until that request's own expiry has passed, so new
signing waits that long (30 seconds for one-shot orders and account commands, the order's
lifetime for `GTC`). So keep `GTC` lifetimes as short as the strategy allows, a few minutes for
example, and place again. Use at least 10 seconds: admission takes about 1 to 3 seconds and then
FairLag, so a shorter lifetime is refused or expires before the order rests.

Bot routes are `/v1/agent/context`, `/prepare`, `/admit` and `/recovery`, and the signed account
read `/v1/ts2/agent/read`, under the fixed approved origin.

### Read the public BTCUSDC testnet order book

Use `POST /api/v1/info` with the JSON body `{"type":"native_market"}`.
This read requires no account, wallet or API key. It places no orders.

```sh
curl --fail --silent --show-error --max-time 10 --request POST https://app.fairvenue.xyz/api/v1/info \
  --header 'Content-Type: application/json' --data '{"type":"native_market"}'
```

Check that `environment` is `TESTNET` and `symbol` is `BTCUSDC`. Read `bids` and `asks`
as arrays of levels with decimal-string `price` and `quantity` fields. The SOFT book and reference
prices are not chain freshness, proof or external liquidity. Its `trades` are the latest 50 fills
of any lineage, so the newest trade can be much older than the open batch. Book depth 20 is a capacity, not a
level count: live books often show only the reference LP's 5-level wall. The mark is the oracle's
reference price, not the book mid. The LP re-quotes on its own schedule, so the mark can sit
outside the best bid and ask for a while. `native_book_history` is a midpoint series, not L2 depth. Do not use V0 WebSockets, market_id0
or Google cookies and bearer tokens for native bots. This client has no funding, withdrawal or
wallet signer.

## Maintenance and restarts

In a reviewed kit revision that includes `fairvenue_bot`, install the `bot` extra for
typed responses and the no-order reference loop. Use the account-scoped `fill_id` to
upsert fills, not position, time, price or order ID alone. A FairLag `pending` order
can still fill: keep its ID, never infer its side or replace it before resolution.
Use the [TS2 bot guide](https://github.com/FairVenue/fairvenue-agent-kit/blob/main/docs/TS2_BOTS.md)
at the reviewed revision. The public stream requires explicit server enablement.
Maker batches are sequential, not atomic. Never retry a whole batch.

FairVenue TESTNET is being updated. A restart can interrupt reads or close admission for about
20 minutes. Build a running bot to pause without exiting or resetting its state:

1. On `admission_closed`, rate limiting, a timeout or temporary unavailability, stop placing
   orders and discard queued signals and stale market data. Stay on the same origin and keep the
   same key and durable continuity directory. Back off read-only status and recovery checks
   with jitter (for example 2 seconds up to 60 seconds); honor any server-provided retry delay.
   Alert if the outage exceeds the configured tolerance, at least 20 minutes by default.
   Do not assume the previous dead man's switch canceled anything without a fresh account read.
2. On restart or reconnect, if `has_pending_request()` is true, use `recover_original()` until
   the exact outcome is terminal. MCP sessions use `recover_pending_request`. Don't resend or
   replace it, even after 20 minutes. A permanent credential, deployment or custody error
   requires operator attention; don't treat it as maintenance or create a new key.
3. Resume automatically only within the still-authorized session and limits: verify the same
   deployment, open admission in a fresh signed context, a fresh market snapshot, and current
   positions, working orders and fills. Re-arm the dead man's switch and confirm its result
   before submitting new orders if the strategy uses it. Recompute the next action from current
   state; never catch up missed orders or extend a timed trading session. Dry runs stay dry.

Use a fake clock and transport to test a 20-minute pause and recovery, including a lost admit
reply, a process restart with the same custody, and a position or working order that changed
during the outage. Assert zero new trading commands while paused or unresolved, no duplicate
admit, and resumption only after all checks pass and trading is still authorized.

Matching and margin rules:
- The service LP replaces its whole ladder periodically around the mark. Taken levels are not
  refilled between refreshes.
- Self-trade prevention cancels the incoming order when its next match would be your own resting
  order. Fills at better prices before that point stand.
- A reduce-only order larger than the position is refused, not clipped. Several reduce-only
  orders may each cover the full position, but fills never exceed it and the rest are canceled
  once it is flat.
- An order reserves max(limit, mark) × size / leverage, fixed at admission. FIXED fee mode adds
  the taker fee on that notional. So a bid far below the mark reserves as much as a bid at the
  mark. A reduce-only order reserves nothing. Raising leverage does not lower that reserve, so
  cancel and place again. Locked position margin is size × mark /
  leverage, refreshed when the account changes.
- FIXED fee mode charges a rate on every fill. PNL mode charges only on the fill that closes a
  profitable position and nothing on a losing round trip. Fees round down to 6 decimals.

Continue the shared skill's Progress continuity workflow after setup, without duplicate jobs or
claiming that a dry run authorizes trading, funding or release.
