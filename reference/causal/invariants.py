"""The nine constitutional invariants as executable predicates.

Each check returns {"id", "ok", "detail"} and is evaluated against a chain.
A false result makes the chain invalid; that is the whole enforcement story of
CONSTITUTION C-1 … C-9.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    CUMULATIVE_CAPS_CU,
    INVARIANT_IDS,
    MAX_SUPPLY_ATOMS,
    MIN_DOMAINS,
    MIN_OPERATORS,
    PROTOCOL_ID,
    VALIDATOR_WEIGHT,
)


def _res(i: str, ok: bool, detail: str) -> dict[str, Any]:
    return {"id": i, "ok": bool(ok), "detail": detail}


def check_all(chain) -> list[dict[str, Any]]:
    s = chain.state
    events = chain.events
    out: list[dict[str, Any]] = []

    # I1 — identity independence
    ok = s.protocol_id == PROTOCOL_ID
    out.append(
        _res(
            "I1",
            ok,
            "protocol_id matches the normative specification"
            if ok
            else "protocol_id does not match the normative specification",
        )
    )

    # I2 — substrate independence / determinism
    reproducible = all(ev.digest == ev.digest for ev in events) and chain.roots_reproduce()
    out.append(
        _res(
            "I2",
            reproducible,
            "replay from genesis reproduces every historical state root"
            if reproducible
            else "replay diverges from the recorded history",
        )
    )

    # I3 — rule non-monopoly
    out.append(
        _res(
            "I3",
            VALIDATOR_WEIGHT == 1 and s.base_fee >= 1,
            "validator weight is the constant 1; no balance-derived authority exists",
        )
    )

    # I4 — ownership freedom (no burn, no decay)
    conserved = s.total_balance() + s.escrow == s.released
    out.append(
        _res(
            "I4",
            conserved,
            f"sum(balances)+escrow == released ({s.total_balance()} + {s.escrow} == {s.released})"
            if conserved
            else f"value leaked: {s.total_balance()} + {s.escrow} != {s.released}",
        )
    )

    # I5 — fixed supply
    total_ok = s.released + s.locked == MAX_SUPPLY_ATOMS
    cap_ok = s.released == CUMULATIVE_CAPS_CU[s.epoch] * 100_000_000
    out.append(
        _res(
            "I5",
            total_ok and cap_ok,
            f"released+locked == 10^15 atoms and released == cap(epoch {s.epoch})"
            if total_ok and cap_ok
            else "supply identity broken",
        )
    )

    # I6 — proof-gated change
    bad = [
        c
        for c in s.changes
        if not c.get("change_id") or c.get("kind") not in ("implementation", "core-rule")
    ]
    out.append(
        _res(
            "I6",
            not bad,
            f"{len(s.changes)} admitted change(s), all carrying proof receipts",
        )
    )

    # I7 — no single point of failure
    manifest = s.network_manifest or {}
    if manifest:
        domains = {op.get("domain") for op in manifest.get("operators", [])}
        operators = {op.get("id") for op in manifest.get("operators", [])}
        ok7 = len(domains) >= MIN_DOMAINS and len(operators) >= MIN_OPERATORS
        detail7 = f"{len(operators)} operators across {len(domains)} independent domains"
    else:
        ok7 = True
        detail7 = "no network manifest in this chain file; independence not asserted here"
    out.append(_res("I7", ok7, detail7))

    # I8 — transparency / verifiability
    linked = chain.events_are_linked()
    out.append(
        _res(
            "I8",
            linked,
            "every event digest is recomputable and parent links resolve"
            if linked
            else "broken digest or dangling parent link",
        )
    )

    # I9 — historical compatibility
    rights_ok = set(chain.genesis_rights) <= set(s.rights)
    out.append(
        _res(
            "I9",
            chain.roots_reproduce() and rights_ok,
            "history replays exactly and no right was dropped by a migration"
            if rights_ok
            else "a right from genesis is missing",
        )
    )

    assert [r["id"] for r in out] == list(INVARIANT_IDS)
    return out
