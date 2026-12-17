"""Strict models for decoded SDK replies, not a substitute for native wire checks."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

UInt = Annotated[str, Field(pattern=r"^(0|[1-9][0-9]*)$")]
Amount = Annotated[str, Field(pattern=r"^-?(0|[1-9][0-9]*)(\.[0-9]+)?$")]
Digest = Annotated[str, Field(pattern=r"^0x[0-9a-f]{64}$")]


class Model(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)


class Admission(Model):
    open: bool
    reasons: list[str]


class Context(Model):
    chain_id: Literal[421614]
    settlement: str
    config_hash: Digest
    account_key: str = Field(repr=False)
    batch_number: UInt
    lineage: UInt
    protocol_time_ms: UInt
    fee_mode: Literal[0, 1]
    leverage: UInt
    admission: Admission
    account_settings_enabled: bool | None


class Level(Model):
    price: Amount
    quantity: Amount


class MarketRules(Model):
    tick_size: Amount
    step_size: Amount
    best_bid: Amount | None
    best_ask: Amount | None
    mark_price: Amount | None


class Market(Model):
    symbol: Literal["BTCUSDC"]
    tick_size: Amount
    step_size: Amount
    fairlag_ms: UInt
    bids: list[Level] = Field(max_length=20)
    asks: list[Level] = Field(max_length=20)
    mark_price: Amount | None
    mark_observed_at_ms: UInt | None


class Pending(Model):
    order_id: Digest
    status: Literal["pending"]
    lineage: UInt
    admitted_at_ms: UInt


class Order(Model):
    order_id: Digest
    status: Literal[
        "resting",
        "partially_filled",
        "filled",
        "canceled",
        "killed",
        "expired",
        "rejected",
        "not_in_book",
        "unknown",
    ]
    lineage: UInt
    admitted_at_ms: UInt
    side: Literal["BUY", "SELL"]
    order_type: Literal["LIMIT", "MARKET"]
    time_in_force: Literal["GTC", "IOC", "FOK"]
    price: Amount
    quantity: Amount
    filled: Amount
    remaining: Amount
    expires_at_ms: UInt
    post_only: bool
    reduce_only: bool


class Chain(Model):
    state_root: Digest
    transaction_hash: Digest
    block_hash: Digest
    block_number: UInt
    finalized_at_block: UInt | None


class Observed(Chain):
    state: Literal["controller_observed_settled", "controller_observed_settled_final"]


class Local(Model):
    state: Literal["operator_soft", "operator_sealed", "not_settled"]


class Fill(Model):
    fill_id: str
    position: UInt
    at_ms: UInt
    kind: Literal["fill", "liquidation", "close"]
    role: Literal["maker", "taker"]
    side: Literal["BUY", "SELL"]
    order_id: Digest
    price: Amount
    quantity: Amount
    fee: Amount
    batch_number: UInt
    lineage: UInt
    settlement: Annotated[Local | Observed, Field(discriminator="state")]


class Balance(Model):
    wallet_balance: Amount
    realized_pnl: Amount
    funding_paid: Amount
    position_quantity: Amount


class Soft(Balance):
    reserved_order_margin: Amount
    locked_position_margin: Amount
    position_entry_price: Amount | None


class Settled(Chain, Balance):
    batch_number: UInt
    lineage: UInt
    exit_micros: UInt


class History(Model):
    order_count: UInt
    fill_count: UInt
    row_limit: Literal[64]
    orders_truncated: bool
    fills_truncated: bool


class Readiness(Model):
    reason: str
    source: str
    expires_at_ms: UInt | None


class View(Model):
    schema_name: Literal["fairvenue-ts2-agent-view-v1"] = Field(alias="schema")
    observed_at_ms: UInt
    trading_enabled: bool
    admission: str
    readiness: Readiness
    market: Market
    account: Soft | None
    settled: Settled | None
    settled_final: Settled | None
    orders: list[Annotated[Order | Pending, Field(discriminator="status")]] = Field(max_length=64)
    fills: list[Fill] = Field(max_length=64)
    history: History


class Account(Model):
    context: Context | None
    view: View


class Recovery(Model):
    schema_name: Literal["fairvenue-ts2-agent-recovery-v1"] = Field(alias="schema")
    status: Literal["accepted", "unresolved", "not_settled", "rejected", "not_placed"]
    wire_status: Literal["operator_journaled", "unknown", "not_settled", "not_placed"]
    reason: Literal["rejected", "expired_never_admitted"] | None
    request_sha256: Digest
    action: str
    lineage: UInt | None
    retry_authorized: Literal[False]
    order_id: Digest | None


class Ack(Model):
    status: Literal["operator_journaled"]
    action: str
    request_sha256: Digest
    order_id: Digest | None = None
    held: bool | None = None
    duplicate: bool | None = None
    batch: UInt | None = None
    position: UInt | None = None
    lineage: UInt | None = None


class Submission(Model):
    ack: Ack
    recovery: Recovery
