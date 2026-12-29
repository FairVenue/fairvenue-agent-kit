"""Build TS2 enrollment bytes offline. No signer, account access, HTTP or logging."""

import re
from hashlib import sha256

INSTALLATION = "dd7c6b520d03f1b50372d810a10b53612b5a9732db66f4e84cdfbc59c8dfef98"
SETTLEMENT = "0x17f70948a06e8e203d247f811fbb0efd2e3f74c2"
CONFIG = "0xade042f0f9feeb8877594db23113dee1becca579dee4622debea8b89949c35fd"


def round_zero(installed, public_key: str, ticket: dict) -> bytes:
    """Use a verified local installation and a fresh round-0 challenge only."""
    if installed.sha256 != INSTALLATION or installed.policy != {
        "chain_id": 421614,
        "settlement": SETTLEMENT,
        "config_hash": CONFIG,
    }:
        raise ValueError("Check the installed season 3 deployment. Keep the same signer.")
    if (
        ticket.get("status") != "challenge"
        or type(ticket.get("round")) is not int
        or ticket["round"] != 0
    ):
        raise ValueError("Expected a fresh round 0 challenge")
    nonce = ticket.get("challenge")
    for field in (public_key, nonce):
        if not isinstance(field, str) or not re.fullmatch("0x[0-9a-f]{64}", field):
            raise ValueError("Expected lowercase 0x-prefixed 32-byte hex")
    message = (
        f"FairVenue/TS2/bot-login/v1\n421614\n{SETTLEMENT}\n{CONFIG}\n{public_key}\n{nonce}\n0\n0\n"
    ).encode("ascii")
    if "round_zero_sha256" in ticket and ticket["round_zero_sha256"] != (
        "0x" + sha256(message).hexdigest()
    ):
        raise ValueError("Round 0 bytes differ. Stop and verify the installation independently.")
    return message


def check_round_zero(installed, public_key: str, ticket: dict, body: dict) -> None:
    """Verify the outgoing JSON fields locally. Never send data to this module over HTTP."""
    from fairvenue_schema6.crypto import CryptoPrimitives

    message = round_zero(installed, public_key, ticket)
    if (
        set(body) - {"public_key", "challenge", "answer", "owner_email", "signature"}
        or body.get("public_key") != public_key
        or body.get("challenge") != ticket["challenge"]
        or type(body.get("answer", 0)) is not int
        or body.get("answer", 0) != 0
        or body.get("owner_email", "") != ""
    ):
        raise ValueError("Check round 0 JSON fields and the fresh challenge")
    signature = body.get("signature")
    if not isinstance(signature, str) or not re.fullmatch("0x[0-9a-f]{128}", signature):
        raise ValueError("Use lowercase 0x hex of the detached 64-byte Ed25519 signature")
    if not CryptoPrimitives().verify(signature, message, public_key):
        raise ValueError("Signature mismatch: check the signer, challenge and exact message bytes")


if __name__ == "__main__":
    from types import SimpleNamespace

    fixture = SimpleNamespace(
        sha256=INSTALLATION,
        policy={"chain_id": 421614, "settlement": SETTLEMENT, "config_hash": CONFIG},
    )
    sample = round_zero(
        fixture,
        "0xd75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        {"status": "challenge", "round": 0, "challenge": "0x" + "cf" * 32},
    )
    if (
        sha256(sample).hexdigest()
        != "872a1c8befa00223c3a0d720fcff01f30d90905d648c8a427fcbb361fc0b96b1"
    ):
        raise SystemExit("Incorrect round 0 bytes")
    print("TS2 season 3 round 0: offline fixture OK")
