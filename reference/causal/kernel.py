"""The Causal Kernel: a pure state-transition function.

Design rule (CONSTITUTION C-2): this module performs no I/O, reads no clock,
uses no randomness, and contacts no network. Everything that the kernel needs
arrives in the event payload. That is what makes replay on a foreign substrate
possible at all.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

from .canonical import (
    DOMAIN_EVENT,
    DOMAIN_STATE,
    canonical_bytes,
    hash_bytes,
    hash_value,
    merkle_root,
)
from .constants import (
    BASE_FEE_DENOM,
    BASE_FEE_MAX,
    BASE_FEE_MIN,
    CUMULATIVE_CAPS_CU,
    CU,
    FEE_DESTINATION,
    GENESIS_ALLOCATION_CU,
    GENESIS_ID,
    INVARIANT_IDS,
    ISSUANCE_SCHEDULE,
    MAX_DRIFT,
    MAX_SUPPLY_ATOMS,
    MIN_VALIDATORS,
    PROTOCOL_ID,
    QUORUM_DEN,
    QUORUM_NUM,
    SECONDS_PER_YEAR,
    VALIDATOR_WEIGHT,
)

TARGET_GAS = 20_000


class KernelError(Exception):
    """A refused transition. The message always starts with 'refused: <rule>'."""

    def __init__(self, rule: str, detail: str = "") -> None:
        self.rule = rule
        self.detail = detail
        super().__init__(f"refused: {rule}" + (f" ({detail})" if detail else ""))


@dataclass(frozen=True)
class Event:
    height: int
    kind: str
    payload: dict[str, Any]
    parents: tuple[str, ...]
    logical_time: int

    def body(self) -> dict[str, Any]:
        return {
            "height": self.height,
            "kind": self.kind,
            "payload": self.payload,
            "parents": list(self.parents),
            "logical_time": self.logical_time,
        }

    @property
    def digest(self) -> str:
        return hash_value(DOMAIN_EVENT, self.body())

    def to_dict(self) -> dict[str, Any]:
        d = self.body()
        d["digest"] = self.digest
        return d

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "Event":
        ev = Event(
            height=int(d["height"]),
            kind=str(d["kind"]),
            payload=dict(d["payload"]),
            parents=tuple(d["parents"]),
            logical_time=int(d["logical_time"]),
        )
        if d.get("digest") not in (None, ev.digest):
            raise KernelError("E-integrity", "event digest does not match its body")
        return ev


def genesis_accounts() -> dict[str, int]:
    """Genesis buckets, deterministic and audit-visible as ordinary accounts."""
    return {
        f"causal:genesis:{name}": amount * CU
        for name, amount in sorted(GENESIS_ALLOCATION_CU.items())
    }


@dataclass
class State:
    accounts: dict[str, int] = field(default_factory=genesis_accounts)
    nonces: dict[str, int] = field(default_factory=dict)
    released: int = 1_000_000 * CU
    locked: int = MAX_SUPPLY_ATOMS - 1_000_000 * CU
    escrow: int = 0
    epoch: int = 0
    base_fee: int = BASE_FEE_MIN
    genesis_time: int = 0
    last_attested: int = 0
    substrate: str = "reference-python"
    protocol_id: str = PROTOCOL_ID
    rights: tuple[str, ...] = (
        "ownership",
        "data-ownership",
        "access",
        "delegation",
        "responsibility-transfer",
        "continuity",
        "proof-of-ownership",
    )
    changes: list[dict[str, Any]] = field(default_factory=list)
    network_manifest: dict[str, Any] | None = None
    events: list[Event] = field(default_factory=list)

    # -- derived -----------------------------------------------------------
    def total_balance(self) -> int:
        return sum(self.accounts.values())

    def state_root(self) -> str:
        leaves = [
            f"{addr}:{bal}:{self.nonces.get(addr, 0)}".encode("ascii")
            for addr, bal in sorted(self.accounts.items())
        ]
        return hash_value(
            DOMAIN_STATE,
            {
                "accounts_merkle": merkle_root(leaves),
                "released": self.released,
                "locked": self.locked,
                "escrow": self.escrow,
                "epoch": self.epoch,
                "base_fee": self.base_fee,
                "rights": list(self.rights),
                "protocol_id": self.protocol_id,
            },
        )

    def clone(self) -> "State":
        # Events are immutable and their payloads are never mutated, so a
        # shallow copy of the event list is both correct and much cheaper than
        # deepcopy (which made append quadratic on long chains).
        return State(
            accounts=dict(self.accounts),
            nonces=dict(self.nonces),
            released=self.released,
            locked=self.locked,
            escrow=self.escrow,
            epoch=self.epoch,
            base_fee=self.base_fee,
            genesis_time=self.genesis_time,
            last_attested=self.last_attested,
            substrate=self.substrate,
            protocol_id=self.protocol_id,
            rights=self.rights,
            changes=list(self.changes),
            network_manifest=self.network_manifest,
            events=list(self.events),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "height": len(self.events),
            "accounts": dict(sorted(self.accounts.items())),
            "nonces": dict(sorted(self.nonces.items())),
            "released": self.released,
            "locked": self.locked,
            "escrow": self.escrow,
            "epoch": self.epoch,
            "base_fee": self.base_fee,
            "genesis_time": self.genesis_time,
            "last_attested": self.last_attested,
            "substrate": self.substrate,
            "protocol_id": self.protocol_id,
            "rights": list(self.rights),
            "changes": list(self.changes),
            "network_manifest": self.network_manifest,
            "state_root": self.state_root(),
        }


def make_genesis(genesis_time: int = 0, substrate: str = "reference-python") -> State:
    return State(genesis_time=genesis_time, substrate=substrate, last_attested=genesis_time)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _require(cond: bool, rule: str, detail: str = "") -> None:
    if not cond:
        raise KernelError(rule, detail)


def _int(value: Any, rule: str, name: str) -> int:
    _require(isinstance(value, int) and not isinstance(value, bool), rule, f"{name} must be an integer")
    return value


def quorum_for(validator_count: int) -> int:
    """Strictly greater than 2/3 of the validator set."""
    return (QUORUM_NUM * validator_count) // QUORUM_DEN + 1


def next_release_time(state: State, epoch_index: int) -> int:
    year = ISSUANCE_SCHEDULE[epoch_index][0]
    return state.genesis_time + year * SECONDS_PER_YEAR


def _adjust_base_fee(base: int, gas: int) -> int:
    if gas > TARGET_GAS:
        step = max(1, base // BASE_FEE_DENOM)
        return min(BASE_FEE_MAX, base + step)
    if gas < TARGET_GAS:
        step = max(1, base // BASE_FEE_DENOM)
        return max(BASE_FEE_MIN, base - step)
    return base


def _append(state: State, event: Event) -> None:
    state.events.append(event)


# ---------------------------------------------------------------------------
# transition function
# ---------------------------------------------------------------------------


def apply(state: State, event: Event) -> State:
    """Pure transition. Returns a new state; never mutates the input."""
    s = state.clone()
    handler = _HANDLERS.get(event.kind)
    if handler is None:
        raise KernelError("E-unknown-kind", event.kind)
    handler(s, event)
    s.events.append(event)
    return s


def _on_transfer(s: State, ev: Event) -> None:
    p = ev.payload
    sender = str(p["sender"])
    recipient = str(p["recipient"])
    amount = _int(p.get("amount"), "E-amount", "amount")
    gas = _int(p.get("gas", 0), "E-gas", "gas")
    nonce = _int(p.get("nonce"), "E-nonce", "nonce")

    _require(amount > 0, "E-amount", "amount must be positive")
    _require(gas >= 0, "E-gas", "gas must be non-negative")
    _require(recipient != sender, "E-self-transfer")
    _require(nonce == s.nonces.get(sender, 0), "E-nonce", "unexpected nonce")

    fee = gas * s.base_fee
    cost = amount + fee
    balance = s.accounts.get(sender, 0)
    _require(balance >= cost, "E-insufficient-funds", f"need {cost}, have {balance}")

    s.accounts[sender] = balance - cost
    s.accounts[recipient] = s.accounts.get(recipient, 0) + amount
    s.escrow += fee                      # fees are held, never destroyed
    s.nonces[sender] = nonce + 1
    s.base_fee = _adjust_base_fee(s.base_fee, gas)


def _on_epoch(s: State, ev: Event) -> None:
    p = ev.payload
    idx = s.epoch + 1
    _require(idx < len(ISSUANCE_SCHEDULE), "S08-schedule-exhausted")

    validators = _int(p.get("validators"), "S03-validators", "validators")
    attestations = [int(x) for x in p.get("attestations", [])]
    attested = _int(p.get("attested_unix"), "S08-time", "attested_unix")

    _require(validators >= MIN_VALIDATORS, "S03-too-few-validators")
    _require(len(attestations) >= quorum_for(validators), "S08-time-uncertain", "no quorum of timestamps")

    ordered = sorted(attestations)
    median = ordered[len(ordered) // 2]
    _require(abs(attested - median) <= MAX_DRIFT, "S08-time-uncertain", "attested time outside drift")
    _require(attested >= next_release_time(s, idx), "S08-too-early", "release epoch not reached")

    new_cap_cu = CUMULATIVE_CAPS_CU[idx]
    new_cap = new_cap_cu * CU
    delta = new_cap - s.released
    _require(delta > 0, "S08-no-progress")

    s.released = new_cap
    s.locked -= delta
    s.epoch = idx
    s.last_attested = median
    # Released units go to the continuity bucket, which is itself governed by
    # pre-committed disbursement rules (S-07 §6). The kernel only moves supply.
    s.accounts["causal:continuity"] = s.accounts.get("causal:continuity", 0) + delta


def _on_change(s: State, ev: Event) -> None:
    p = ev.payload
    claims = p.get("claims") or {}
    missing = [i for i in INVARIANT_IDS if not (claims.get(i) or {}).get("preserved")]
    _require(not missing, "G2-claims-incomplete", ",".join(missing))
    verifiers = p.get("proof", {}).get("verifiers") or []
    _require(len(verifiers) >= 2, "G2-proof-unverified", "two independent verifiers required")
    _require(all(v.get("result") == "verified" for v in verifiers), "G2-proof-unverified")
    _require(p.get("authority", {}).get("grants_new_authority") is False, "G5-new-authority")
    s.changes.append(
        {
            "change_id": p["change_id"],
            "kind": p.get("kind", "implementation"),
            "target_layer": p.get("target_layer", ""),
            "height": ev.height,
        }
    )


def _on_migration(s: State, ev: Event) -> None:
    p = ev.payload
    _require(bool(p.get("certificate_id")), "C1-no-certificate")
    target_root = p.get("target_root")
    _require(target_root == s.state_root(), "C1-root-mismatch", "state root differs after migration")
    s.substrate = str(p["to_substrate"])


_HANDLERS = {
    "transfer": _on_transfer,
    "epoch": _on_epoch,
    "change": _on_change,
    "migration": _on_migration,
}


# ---------------------------------------------------------------------------
# replay
# ---------------------------------------------------------------------------


def replay(events: list[Event], genesis: State | None = None) -> tuple[State, list[str]]:
    """Fold the log from genesis. Returns the final state and the root history."""
    state = (genesis or make_genesis()).clone()
    roots = [state.state_root()]
    for ev in events:
        state = apply(state, ev)
        roots.append(state.state_root())
    return state, roots


def event_body_bytes(ev: Event) -> bytes:
    return canonical_bytes(ev.body())


def event_id(ev: Event) -> str:
    return hash_bytes(b"event:" + event_body_bytes(ev))


def fee_rule() -> dict[str, Any]:
    return {
        "destination": FEE_DESTINATION,
        "weight": VALIDATOR_WEIGHT,
        "target_gas": TARGET_GAS,
        "genesis_id": GENESIS_ID,
    }
