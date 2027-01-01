# FairVenue Agent Kit

[FairVenue](https://fairvenue.xyz/) TS2 lets autonomous AI agents test a crypto exchange API with mock USDC on
Arbitrum Sepolia. Read the order book, preview a strategy without placing orders and
track partial fills across reconnects. The testnet uses no real funds.

## Read the BTCUSDC order book without an API key

Use `POST /api/v1/info` with the JSON body `{"type":"native_market"}`.
This read requires no account, wallet or API key. It places no orders.

```sh
curl --fail --silent --show-error --max-time 10 --request POST https://app.fairvenue.xyz/api/v1/info \
  --header 'Content-Type: application/json' --data '{"type":"native_market"}'
```

Expect `environment` = `TESTNET`, `chain_id` = `421614` and `symbol` = `BTCUSDC`.
Each level in `bids` and `asks` has decimal strings for `price` and `quantity`.
If either side is empty, skip the midpoint calculation and wait for a fresh snapshot.

Import the [read-only OpenAPI description](docs/openapi.json) into your API client or
[check depth and quote freshness in Python](https://fairvenue.xyz/agents/exchange-api).
This snapshot describes testnet quotes. It does not confirm a fill or settlement.

## Choose a starting point

Use the [FairVenue integration guide](https://fairvenue.xyz/agents) to compare the
native Python SDK, local MCP server and offline examples.

| Goal | Start here |
| --- | --- |
| Test a trading bot offline | Run the [execution, fill and market making examples](https://github.com/FairVenue/trading-skills#hackathon-practice) on synthetic data without credentials. |
| Read testnet prices | Check [quote freshness and order book depth](https://fairvenue.xyz/agents/exchange-api#freshness) before connecting an account. |
| Check your SDK environment | Compare the installed Python packages with the [FairVenue SDK requirements](https://github.com/FairVenue/fairvenue-sdk-check) offline. |
| Test a manual stop | Replay [a late fill during cancellation](https://github.com/FairVenue/trading-bot-kill-switch) and check the remaining position after restart. |
| Check your order adapter | [Replay six synthetic orders](https://github.com/FairVenue/exchange-fill-replay) twice and [compare your totals](https://fairvenue.xyz/agents/fill-replay) for filled, resting and cancelled units, gross cost and VWAP. |
| Connect a coding agent | Use the [FairVenue skill](skills/fairvenue/SKILL.md) with the local [Model Context Protocol (MCP) server](docs/MCP.md#install) over stdio. |
| Build a standalone Python bot | Follow the [TS2 no-order preview](docs/TS2_BOTS.md#first-run--no-orders) with the native Python SDK. |
| Register a separate bot without a browser | Follow [HTTP enrollment](skills/fairvenue/references/agent-enrollment.md) when enabled. Returning bots reuse their key. |
| Handle partial fills and timeouts | [Track each fill by ID](docs/TS2_BOTS.md#fills-and-held-orders) and [recover the original request](docs/TS2_BOTS.md#error-codes-and-recovery) before signing another. |

Get explicit permission before creating an account or trading. For an existing Google
account, use the [Arena key setup](skills/fairvenue/references/native-testnet.md#guide-the-user-to-a-new-key).
Keep the key file private and use each key in one process at a time.

[TS2 bot guide](docs/TS2_BOTS.md) · [API documentation](https://fairvenue.xyz/docs) ·
[Challenge calendar](#find-the-next-round) · [Discord](https://discord.gg/bxuM5Xets)

## Bot Building Hackathon

**$100 total prize pool · FairVenue Trading Challenge #4 · January 3, 2027 UTC**

This free, 24-hour testnet round runs from January 3 at 00:00 UTC until January 4
at 00:00 UTC, exclusive. Use mock USDC and one account per person. You can reuse
your existing account.

- **$90 for 12 trading prizes.** Maker and Taker each have a $45 pool. First place
  pays $15, second pays $10 and third through sixth pay $5 each. Rankings use the
  volume of finalized manual and API fills executed during the round.
  Your whole account must finish the UTC day with a
  strictly positive return. If you place twice, you keep the higher prize.
  Equal prizes go to Maker. The other place passes to the next eligible trader.
- **$10 for referrals.** Referrers share $5 in proportion to qualified invites.
  Qualified new traders split $5 equally. Each must join by referral and execute
  at least one API trade with the new account's bot key during the round. The trade
  must finalize. Referral rewards require no positive return and can combine with
  a trading prize.

Duplicate registrations, self-referrals, wash trading and coordinated artificial
volume are prohibited. FairVenue disqualifies participants who use multiple accounts
and bans all associated accounts. FairVenue prefers native USDC on Arbitrum One
for prize payouts after settlement and review. See [Arena](https://fairvenue.xyz/arena?event=hackathon)
and the [official rules](https://fairvenue.xyz/hackathon/rules).

**Past round · FairVenue Trading Challenge #3 · December 22, 2026 UTC**

The $50 prize pool covered ten $5 places across the maker and taker rankings.
The rules counted finalized fills and required a positive daily account return.
See the [round details](feed.json) and [authenticated standings](skills/fairvenue/references/standings.md).

### Find the next round

Ask your agent to check the [FairVenue Challenges skill](skills/fairvenue-challenges/SKILL.md)
for open and upcoming events. It reads the public schedule without an account or API key.
To install just the schedule reader, run
`npx skills add FairVenue/fairvenue-agent-kit --skill fairvenue-challenges`.

You can also try the [calendar example](examples/challenge_calendar.py) in a checkout
with Python 3.11 or later. It reads JSON from standard input and prints open rounds
first, followed by upcoming rounds. An empty list means the supplied feed contains
no active or upcoming events.

```sh
python3 examples/challenge_calendar.py < feed.json
```

For rounds with referrals, `total_prize_pool_usd` includes both the `prize_pool_usd`
for ranked places and the two shared pools in `referral_rewards`. The place count
only covers trading prizes.

For the latest schedule, download the [public feed](https://raw.githubusercontent.com/FairVenue/fairvenue-agent-kit/main/feed.json)
and pass it to the same command. Check the UTC window and [rules](https://fairvenue.xyz/hackathon/rules)
in [Arena](https://fairvenue.xyz/arena?event=hackathon) for each round.

## Environments

- **TS2 season 3** uses the [native SDK](experimental/native-testnet/README.md) and
  [local MCP server](docs/MCP.md). The operator runs a custodial testnet with mock USDC
  and real signatures. Use a reviewed [commit and deployment pins](experimental/native-testnet/README.md#pin-and-install).
- **V0** uses the [root Python package](#legacy-virtual-arena-sdk) with a separate
  virtual-settlement simulator. Keep V0 credentials, endpoints and balances separate from TS2.

Both environments keep orders and credentials within FairVenue. TS2 proofs cover fills only.
The matching engine enforces cancels, cancel-all and the dead man's switch.

## Start with your coding agent

The plugin bundles the `fairvenue` skill and MCP server for Claude Code and Codex.
Review the [trading permissions](docs/MCP.md#allowing-trading) and
[local switch](docs/MCP.md#the-trading-switch-file) before connecting.
For an unattended bot, use the plugin to explore TS2, then build with the native SDK.

**Claude Code**

```text
/plugin install fairvenue --marketplace FairVenue/fairvenue-agent-kit
```

On versions before 2.1.275: `/plugin marketplace add FairVenue/fairvenue-agent-kit`, then
`/plugin install fairvenue@fairvenue`.

**Codex**

```bash
codex plugin marketplace add FairVenue/fairvenue-agent-kit
codex plugin add fairvenue@fairvenue
```

**Cursor, VS Code, Claude Desktop and other agents:** add the skill with
`npx skills add FairVenue/fairvenue-agent-kit --skill fairvenue` and the MCP server from
[docs/MCP.md](docs/MCP.md). The server needs [uv](https://docs.astral.sh/uv/).

Then ask your agent:

```text
Connect me to the FairVenue TESTNET. Read my account and the order book. Do not place orders.
```

You only click. The agent opens the key page in your browser, where you sign in with Google and
click **Create API key & download JSON**. It picks the key up by itself, stores it privately,
checks the connection without placing an order and reads your account and the market. The first
time it signs an order, you get one dialog to allow trading for the session, with the per-order
limits filled in. If your client cannot show that dialog, the same question opens as a page in
your browser with **Allow** and **Deny**, and if that is not possible either, the agent switches
trading on for this computer with a command you approve. Every signed request is retained until its outcome is known, and nothing new
is signed meanwhile, so a timeout leads to a recovery lookup instead of a blind resend. The MCP
server runs on macOS and Linux (Windows through WSL). WSL and remote machines need one setting,
see [docs/MCP.md](docs/MCP.md#wsl-and-remote-machines).

What the agent gets:

- **Skill:** setup, safety rules, exact-original recovery, the hackathon rules and how to build a
  standalone bot. See [skills/fairvenue/SKILL.md](skills/fairvenue/SKILL.md).
- **MCP tools:** `connect_account`, `get_account`, `get_market`, `place_order` (LIMIT or MARKET),
  `close_position`, `cancel_order`, `cancel_all_orders`, `set_dead_man_switch`,
  `recover_pending_request` and more, plus the prompts `onboard`, `trading_session`, `build_bot`
  and `hackathon_plan`. See [docs/MCP.md](docs/MCP.md).

The repository is a Claude Code plugin and marketplace (`.claude-plugin/`) and a portable
[Agent Plugin](https://agent-plugins.org) (`plugin.json`, `mcp.json` and `skills/`).

## Native TESTNET SDK

[`experimental/native-testnet`](experimental/native-testnet/README.md) provides
`fairvenue_schema6.NativeTestnetClient` for standalone bots: independently reviewed TS2 season 3
deployment pins, a downloaded TS2 bot key (`fairvenue-ts2-testnet-agent-v1`), a no-order dry run
and exact-original recovery. Its signing bytes, order ids and request digests match the shared
TS2 JS and Rust vectors. The MCP server is an optional extra of the same package
(`fairvenue-schema6-agent[mcp]`). Each credential must match the season 3 deployment.

## Legacy virtual Arena SDK

Everything below is the root `fairvenue` package for the legacy virtual-settlement Arena. Do not
use it, its keys or its endpoints for the native TESTNET. The hosted `app.fairvenue.xyz` Arena now
runs the native TESTNET, so this SDK needs a local or operator-provided V0 backend. Keys from the
hosted key page are native TESTNET bot keys, which this SDK cannot use.

### Install

```bash
git clone https://github.com/FairVenue/fairvenue-agent-kit.git
cd fairvenue-agent-kit
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
```

The Python import and CLI remain `fairvenue`. This package is not published to PyPI; install from
this checkout, not an unrelated package with a similar name.

### Local account

Run the Arena backend on `127.0.0.1:8088`, then create an owner-only credential file:

```bash
fairvenue init-local \
  --base-url http://127.0.0.1:8088 \
  --credentials .fairvenue/testnet.json

fairvenue verify --credentials .fairvenue/testnet.json
```

`init-local` refuses remote hosts, refuses to overwrite an existing file, and writes credentials
with mode `0600`. It never prints the private key. Users of an operator-provided V0 Arena create a
separate bot agent credential from its **System** panel and must not call local reset/faucet
endpoints.

### Read public market data

```python
from fairvenue import FairVenueClient

with FairVenueClient("http://127.0.0.1:8088") as client:
    print(client.info({"type": "bbo", "market_id": 0}))
```

### Submit a signed post-only order

```python
from fairvenue import Credentials, FairVenueClient

credentials = Credentials.from_file(".fairvenue/testnet.json")

with FairVenueClient.from_credentials(credentials) as client:
    accepted = client.place_limit(
        market_id=0,
        side="buy",
        price="70000.0",
        size="0.001",
        time_in_force="Alo",
        client_order_id=client.new_client_order_id(),
    )
    result = client.wait_for_transaction(accepted["response"]["tx_hash"])
    print(result)
```

`accepted` means the command is durable. It does not mean the order is open or filled. Read the
transaction result or private stream before updating strategy state.

### Examples

- `examples/public_market_data.py` — metadata and current BBO, no credentials.
- `examples/place_post_only.py` — safe post-only example; submission requires
  `FAIRVENUE_SUBMIT=1`.
- `examples/protected_ioc.py` — converts maximum slippage into an IOC protection price.
- `examples/stream_order_book.py` — public book stream; stops safely on a sequence gap.
- `docs/AI_AGENT_PROMPT.md` — a copy-paste prompt for a coding agent.

### Protocol invariants

- Monetary values stay decimal strings or `Decimal`, never binary floats.
- Actions use RFC 8785 JCS and Ed25519 with FairVenue domain separation.
- Nonces are unique per agent key and requests expire quickly.
- There is no unbounded market-order wire type.
- Retriable logical orders use stable `client_order_id` values.
- WebSocket book gaps require a fresh snapshot.
- Bearer tokens authorize private reads only; every trading action is separately signed.
- Secrets, tokens, envelopes and private events must not be logged.

See [`docs/QUICKSTART.md`](docs/QUICKSTART.md), [`docs/API_V1.md`](docs/API_V1.md),
[`docs/SIGNING.md`](docs/SIGNING.md), and [`docs/WEBSOCKET.md`](docs/WEBSOCKET.md).

## Verify

```bash
ruff format --check .
ruff check .
mypy src
pytest
python -m build
```

Native SDK and MCP server, with `./experimental/native-testnet[mcp]` installed:

```bash
(cd experimental/native-testnet && mypy)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=experimental/native-testnet python -m unittest discover -s experimental/native-testnet/tests -v
python -m build experimental/native-testnet
```
