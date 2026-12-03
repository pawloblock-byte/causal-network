"""Proof-Gated Evolution (S-04).

The gate is mechanical. It evaluates a change package against five decidable
rules and returns a verdict. No holder vote, no council, no operator discretion,
and no founder key is consulted anywhere in this module — there is nothing to
consult.
"""

from __future__ import annotations

from typing import Any

from .canonical import hash_value
from .constants import INVARIANT_IDS

MACHINE_CHECKED_SYSTEMS = ("lean4", "coq", "isabelle", "tla+", "agda")
MIN_VERIFIERS = 2


def compute_change_id(package: dict[str, Any]) -> str:
    body = {k: v for k, v in package.items() if k != "change_id"}
    return hash_value("change:", body)


def evaluate(package: dict[str, Any], chain=None) -> dict[str, Any]:
    reasons: list[str] = []
    checks: list[dict[str, Any]] = []
    refused_by: str | None = None

    def fail(rule: str, detail: str) -> None:
        nonlocal refused_by
        reasons.append(f"{rule}: {detail}")
        if refused_by is None:
            refused_by = rule

    # G1 — integrity of the package itself
    computed = compute_change_id(package)
    ok = package.get("change_id") == computed
    checks.append({"rule": "G1-integrity", "ok": ok, "detail": computed})
    if not ok:
        fail("G1-integrity", "change_id does not match the package content")

    # G2 — claims cover all nine articles
    claims = package.get("claims") or {}
    missing = [i for i in INVARIANT_IDS if not (claims.get(i) or {}).get("preserved")]
    ok = not missing
    checks.append({"rule": "G2-claims-complete", "ok": ok, "detail": ",".join(missing) or "all nine"})
    if not ok:
        fail("G2-claims-incomplete", "missing or unpreserved: " + ", ".join(missing))

    # G3 — independent verification
    proof = package.get("proof") or {}
    verifiers = proof.get("verifiers") or []
    names = {v.get("name") for v in verifiers}
    verified = [v for v in verifiers if v.get("result") == "verified"]
    ok = len(verified) >= MIN_VERIFIERS and len(names) >= MIN_VERIFIERS
    checks.append(
        {"rule": "G2-proof-independent", "ok": ok, "detail": f"{len(verified)} verified by {sorted(names)}"}
    )
    if not ok:
        fail("G2-proof-unverified", "fewer than two independent verifiers reported success")

    # G4 — machine-checked proof required for core-rule changes
    kind = package.get("kind", "implementation")
    system = str(proof.get("system", "")).lower()
    ok = kind != "core-rule" or system in MACHINE_CHECKED_SYSTEMS
    checks.append({"rule": "G4-machine-check", "ok": ok, "detail": f"kind={kind} system={system or 'none'}"})
    if not ok:
        fail("G4-core-rule-needs-machine-check", "core-rule changes need a machine-checked proof")

    # G5 — no new authority
    authority = package.get("authority") or {}
    ok = authority.get("grants_new_authority") is False
    checks.append({"rule": "G5-authority", "ok": ok, "detail": str(authority)})
    if not ok:
        fail("G5-new-authority", "the change would create authority that did not exist before")

    # G6 — historical compatibility
    compat = package.get("compatibility") or {}
    roots = compat.get("historical_roots") or []
    ok = bool(roots) and bool(compat.get("replay_root"))
    detail = f"{len(roots)} historical root(s) replayed"
    if ok and chain is not None:
        current = chain.state.state_root()
        ok = compat["replay_root"] == current
        detail += "; matches current state root" if ok else "; does NOT match current state root"
    elif chain is None and ok:
        detail += "; chain not supplied, strict comparison skipped"
    checks.append({"rule": "G3-compatibility", "ok": ok, "detail": detail})
    if not ok:
        fail("G3-compatibility-missing", "history could not be replayed onto the new rules")

    accepted = refused_by is None
    return {
        "accepted": accepted,
        "change_id": package.get("change_id") or computed,
        "kind": kind,
        "refused_by": refused_by,
        "reasons": reasons,
        "checks": checks,
    }


def admit(chain, package: dict[str, Any]) -> dict[str, Any]:
    """Evaluate and, if accepted, append the change to the chain."""
    verdict = evaluate(package, chain)
    if not verdict["accepted"]:
        return verdict
    chain.append(
        "change",
        {
            "change_id": package["change_id"],
            "claims": package["claims"],
            "proof": {"verifiers": package["proof"]["verifiers"]},
            "authority": package["authority"],
            "kind": package.get("kind", "implementation"),
            "target_layer": package.get("target_layer", ""),
        },
    )
    verdict["height"] = len(chain.events) - 1
    return verdict
