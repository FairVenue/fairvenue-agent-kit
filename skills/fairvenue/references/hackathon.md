# Bot Building Hackathon

The official rules are on [fairvenue.xyz/hackathon/rules](https://fairvenue.xyz/hackathon/rules)
and the Hackathon tab in Arena. If anything here differs, those win. Everything runs on the
native TS2 TESTNET with mock tokens. Testnet tokens have no monetary value.

Request floods and outages disrupted the first three days. The competition will rerun
December 10–12, 2026. Every account will start each scoring day with the same testnet balance,
so use your current balance to test your bot and the API.

## Prizes

$1,005 in total, paid in crypto. The hackathon runs only with 50+ participants.

- **Top taker volume**, $250. Requires PnL > 0 and Sharpe > 1.
- **Top maker volume**, $250. Requires PnL > 0 and Sharpe > 1.
- **Referral prize pool**, $250. Split equally among eligible new participants who sign up through
  an invite link.
- **Testnet contribution**, $255, judged by the FairVenue team: the most valuable bug report or
  testnet analysis.

## Rules

- **API trades only.** Only trades signed with a bot key from "Create API key & download JSON"
  count toward trading prizes. Trades placed in the browser terminal don't. Create a fresh bot
  key when you join. Trades signed by the MCP server or the native SDK with that key count.
- **Scoring days.** December 10, 11 and 12, 2026 (UTC). Each day is scored separately, and the
  rankings within those days decide the winners. Only trading on those days is ranked.
- **Ties.** If accounts tie, the account that traded more before the scoring days ranks higher.
- **One trading prize per account.** The testnet contribution prize can be won in addition.
- **Referral prize pool.** An invite counts when someone creates their first FairVenue account
  with Google through an invite link. Clicks, repeat sign-ins and existing accounts don't count.
  The pool goes to the invited new participants, never to the person who invites.
- **Testnet contribution.** Open a GitHub issue in `FairVenue/fairvenue-agent-kit` with a title
  starting `[Hackathon bug]` or `[Hackathon analysis]`. Reports already submitted still count.
  Submissions close Dec 12, 2026, 23:59 UTC. Report security-sensitive bugs privately to
  security@fairvenue.xyz, never in a public issue.
- **Winners.** Announced on the Arena Hackathon tab after the competition, by public testnet
  owner address, never an internal account ID. Winners aren't contacted by email.

## How each scoring day is measured

- **PnL:** change in account equity during one scoring day (UTC), excluding deposits and
  top-ups.
- **Volume:** filled notional during one scoring day (UTC). Taker volume counts orders that took
  liquidity. Maker volume counts resting orders that were filled.
- **Sharpe ratio:** annualized Sharpe ratio of the account's hourly returns during one scoring
  day: their mean divided by their standard deviation, multiplied by √8760. No risk-free rate.
  An account needs that day's 24 hourly returns with non-zero variance to qualify for a trading
  prize on that day.

## Helping a participant

- Check that their trades will count: a fresh bot key from the setup page, not the browser
  terminal key.
- The testnet now runs TS2 season 2. Bot keys from season 1 or the older V4 testnet no longer
  sign. Every participant creates a new key with **Create API key & download JSON** and updates
  the MCP server or the native SDK to version 0.4.0 or later.
- Pick one trading prize to target. Maker and taker volume both need PnL above zero and a Sharpe
  ratio above 1 on the day, so size risk for steady hourly returns rather than one large bet.
- Plan to cover every UTC hour of each scoring day. That means a standalone bot with the native
  SDK and its own key, not a chat session. The MCP tools are the fastest way to explore the
  market, test order shapes and build that bot (`get_guide("bot")`, the `build_bot` prompt).
- Track PnL, fills and the position with `get_account` (or `client.account()` in a bot).
- Use the testnet before December 10 to test the bot. Trading before the scoring days also
  breaks ties.

## Invite friends

Invite a friend to the hackathon. The $250 referral prize pool is split among eligible new
participants who sign up through an invite link.

Sign in at [fairvenue.xyz/arena?event=hackathon](https://fairvenue.xyz/arena?event=hackathon),
open the **Hackathon** tab and press **Copy invite link**. The tab also shows how many people
joined with your link. A link looks like `https://fairvenue.xyz/arena?event=hackathon&ref=<code>`.
Invite links come only from that page, never from the API or the MCP tools.
