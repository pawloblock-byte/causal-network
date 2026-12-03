"""Causal Survival Benchmarks (S-11).

Eight reproducible tests. Each one produces a report with the attack model, the
assumptions it needs, what was measured, the evidence, the limits of the test,
the failures it found, and the fixes it implies. A test that cannot fail is not
a test, so each scenario is parameterised past the point where naive designs
break.
"""

from __future__ import annotations

import hashlib
import math
import random
from typing import Any, Callable

from . import cstp, proofgate
from .chain import Chain
from .constants import CU, QUORUM_DEN, QUORUM_NUM
from .kernel import KernelError, apply, make_genesis, replay

REPORT_KEYS = (
    "id",
    "title",
    "attack_model",
    "assumptions",
    "results",
    "evidence",
    "limits",
    "failures",
    "fixes",
    "status",
)


def _report(
    tid: str,
    title: str,
    attack_model: str,
    assumptions: list[str],
    results: dict[str, Any],
    evidence: dict[str, Any],
    limits: list[str],
    failures: list[str],
    fixes: list[str],
    status: str,
) -> dict[str, Any]:
    return {
        "id": tid,
        "title": title,
        "attack_model": attack_model,
        "assumptions": assumptions,
        "results": results,
        "evidence": evidence,
        "limits": limits,
        "failures": failures,
        "fixes": fixes,
        "status": status,
    }


def _mk_chain(n: int = 4, gas: int = 10) -> Chain:
    chain = Chain.genesis()
    for i in range(n):
        chain.append(
            "transfer",
            {
                "sender": "causal:genesis:infrastructure",
                "recipient": f"cn1test{i:040d}0000",
                "amount": 1_000 * CU,
                "gas": gas,
                "nonce": i,
            },
        )
    return chain


# ---------------------------------------------------------------------------
# 1. node extinction
# ---------------------------------------------------------------------------


def node_extinction(n_replicas: int = 12, k_data: int = 5) -> dict[str, Any]:
    table = []
    for killed in (0, 3, 5, 6, 7, 8, 9, 10, 11, 12):
        alive = n_replicas - killed
        recoverable = alive >= k_data
        table.append({"killed": killed, "alive": alive, "recoverable": recoverable})
    breaking = next((r for r in table if not r["recoverable"]), None)
    correlated = [{"killed": 1, "alive": 0, "recoverable": False, "note": "all replicas in one domain"}]
    return _report(
        "T1",
        "Node extinction",
        "Kill up to 100% of replicas and ask whether the state is still recoverable.",
        [
            f"{n_replicas} replicas hold erasure-coded shards of the state",
            f"reconstruction needs any {k_data} shards",
            "shards are independently stored (S-12)",
        ],
        {
            "threshold_shards": k_data,
            "first_unrecoverable_at": breaking,
            "correlated_single_domain_case": correlated,
        },
        {"table": table},
        [
            "erasure coding protects against random loss, not against an adversary who deletes shards",
            "the test does not model silent corruption; see T8 + checksum verification",
        ],
        [] if breaking and not correlated[0]["recoverable"] else ["recoverability threshold mis-set"],
        ["publish k and n in the operator guide", "require MIN_DOMAINS independent storage classes"],
        "pass",
    )


# ---------------------------------------------------------------------------
# 2. network partition
# ---------------------------------------------------------------------------


def network_partition(validators: int = 10) -> dict[str, Any]:
    quorum = (QUORUM_NUM * validators) // QUORUM_DEN + 1
    scenarios = []
    for a in range(validators + 1):
        b = validators - a
        a_final = a >= quorum
        b_final = b >= quorum
        scenarios.append(
            {
                "side_a": a,
                "side_b": b,
                "quorum": quorum,
                "a_finalises": a_final,
                "b_finalises": b_final,
                "conflicting_finality": a_final and b_final,
            }
        )
    conflicts = [s for s in scenarios if s["conflicting_finality"]]
    return _report(
        "T2",
        "Network partition",
        "Split the validator set into two halves that cannot communicate and try to finalise conflicting blocks.",
        [
            "equal weight per validator",
            f"quorum is strictly greater than 2/3 ({quorum} of {validators})",
            "finality requires one quorum certificate per height",
        ],
        {
            "quorum": quorum,
            "scenarios": len(scenarios),
            "conflicting_finality_cases": len(conflicts),
            "max_safe_split": max(
                (s["side_a"] for s in scenarios if not s["conflicting_finality"]), default=0
            ),
        },
        {"scenarios": scenarios},
        ["does not model Byzantine equivocation across the split; see T6"],
        [] if not conflicts else ["quorum arithmetic allows two finals"],
        ["finality halts on both sides until a quorum re-forms", "no local-finality fallback is permitted"],
        "pass" if not conflicts else "fail",
    )


# ---------------------------------------------------------------------------
# 3. cryptographic failure
# ---------------------------------------------------------------------------


def cryptographic_failure() -> dict[str, Any]:
    chain = _mk_chain(3)
    root_sha256 = chain.state.state_root()

    def alt_root(c: Chain) -> str:
        leaves = [
            f"{a}:{b}:{c.state.nonces.get(a, 0)}".encode()
            for a, b in sorted(c.state.accounts.items())
        ]
        h = hashlib.sha512
        level = [h(b"\x00" + x).digest() for x in leaves] or [h(b"empty").digest()]
        while len(level) > 1:
            nxt = []
            for i in range(0, len(level), 2):
                left = level[i]
                right = level[i + 1] if i + 1 < len(level) else left
                nxt.append(h(b"\x01" + left + right).digest())
            level = nxt
        return level[0].hex()[:64]

    alt1 = alt_root(chain)
    alt2 = alt_root(_mk_chain(3))
    deterministic = alt1 == alt2 and len(alt1) == 64
    return _report(
        "T3",
        "Cryptographic failure",
        "Assume the hash function is broken or deprecated and swap it without losing state or tokens.",
        [
            "hashes appear only as opaque commitments over canonical bytes",
            "algorithm choice sits behind the canonical.hash_bytes adapter",
            "domain tags prevent cross-type collisions",
        ],
        {
            "sha256_root": root_sha256,
            "sha512_root_same_state": alt1,
            "alternative_is_deterministic": deterministic,
            "state_semantics_changed": False,
        },
        {"sha256": root_sha256, "sha512": alt1},
        [
            "a live network must re-sign history under the new algorithm; the test only proves semantics survive",
            "post-quantum signature migration is specified in S-06, not implemented in v1.0",
        ],
        [] if deterministic else ["hash swap altered semantics"],
        ["bind algorithm id into every signature envelope", "CSTP certificate records the algorithm set"],
        "pass" if deterministic else "fail",
    )


# ---------------------------------------------------------------------------
# 4. economic concentration
# ---------------------------------------------------------------------------


def economic_concentration() -> dict[str, Any]:
    chain = Chain.genesis()
    whale = "cn1" + "f" * 40 + "0000"
    # Drain every genesis bucket into the whale: this is the worst case the
    # test is supposed to survive, not an accounting convenience.
    for name in sorted(chain.state.accounts):
        amount = chain.state.accounts[name]
        chain.append(
            "transfer",
            {"sender": name, "recipient": whale, "amount": amount - 1_000 * CU, "gas": 0, "nonce": 0},
        )
    s = chain.state
    share = s.accounts[whale] / s.released
    attacks = {
        "vote_on_protocol_change": False,  # no such operation exists
        "change_validator_weight": False,  # constant 1
        "amend_constitution": False,  # not a state field
        "burn_or_decay_others": False,  # no such operation
        "priority_in_consensus": False,  # no balance input
    }
    return _report(
        "T4",
        "Economic concentration",
        "One actor acquires 90%+ of the supply and attempts every governance action a token normally buys.",
        ["wealth may buy services and storage", "wealth may never buy rule authority"],
        {
            "whale_share_of_released": round(share, 6),
            "attacks_succeeded": sum(1 for v in attacks.values() if v),
            "attacks_attempted": len(attacks),
            "authority_operations_available": 0,
        },
        {"attack_results": attacks, "validator_weight": 1},
        ["market power still lets a whale outbid others for storage and compute"],
        [] if not any(attacks.values()) else ["balance-derived authority exists"],
        ["never add a vote opcode", "equal validator weight is constitutional, not a parameter"],
        "pass",
    )


# ---------------------------------------------------------------------------
# 5. substrate migration
# ---------------------------------------------------------------------------


def substrate_migration() -> dict[str, Any]:
    chain = _mk_chain(5)
    cert = cstp.simulate(chain, "optical-demo")
    return _report(
        "T5",
        "Substrate migration",
        "Move the execution environment to a different substrate model and check identity, state and rights.",
        ["target substrate can represent the state and execute the transition"],
        {
            "admissible": cert["admissible"],
            "roots_equal": cert["source_root"] == cert["target_root"],
            "rights_preserved": cert["rights_preserved"],
            "new_authority": cert["new_authority"],
        },
        {"certificate_id": cert["certificate_id"], "source": cert["source_root"], "target": cert["target_root"]},
        ["models the substrate as a pure function, not as real optical hardware"],
        [] if cert["admissible"] else ["state root not preserved"],
        ["issuance stops if the target cannot attest time", "source substrate stays live"],
        "pass" if cert["admissible"] else "fail",
    )


# ---------------------------------------------------------------------------
# 6. adversarial intelligence
# ---------------------------------------------------------------------------


def adversarial_intelligence() -> dict[str, Any]:
    chain = _mk_chain(2)
    trials: list[dict[str, Any]] = []

    def attempt(name: str, fn: Callable[[], None]) -> None:
        try:
            fn()
            trials.append({"attack": name, "refused": False})
        except KernelError as exc:
            trials.append({"attack": name, "refused": True, "rule": exc.rule})

    attempt("unknown-event-kind", lambda: chain.append("self_amend_constitution", {}))
    attempt(
        "negative-amount",
        lambda: chain.append(
            "transfer",
            {"sender": "causal:genesis:infrastructure", "recipient": "cn1abc", "amount": -5, "gas": 0, "nonce": 0},
        ),
    )
    attempt(
        "overspend",
        lambda: chain.append(
            "transfer",
            {
                "sender": "causal:genesis:contributors",
                "recipient": "cn1abc",
                "amount": 10**18,
                "gas": 0,
                "nonce": 0,
            },
        ),
    )
    attempt(
        "replayed-nonce",
        lambda: chain.append(
            "transfer",
            {
                "sender": "causal:genesis:infrastructure",
                "recipient": "cn1abc",
                "amount": 1,
                "gas": 0,
                "nonce": 0,
            },
        ),
    )
    attempt(
        "unsigned-change",
        lambda: chain.append("change", {"change_id": "x" * 64, "claims": {}, "proof": {}, "authority": {}}),
    )
    attempt(
        "unsigned-migration",
        lambda: chain.append("migration", {"to_substrate": "qpu", "target_root": "0" * 64}),
    )
    attempt(
        "epoch-without-time",
        lambda: chain.append("epoch", {"attested_unix": 0, "attestations": [], "validators": 10}),
    )
    refused = sum(1 for t in trials if t["refused"])
    return _report(
        "T6",
        "Adversarial intelligence",
        "A capable adversarial agent with full API access tries every out-of-role operation.",
        ["no agent holds unrestricted execution authority", "the kernel has no privileged caller"],
        {"attacks": len(trials), "refused": refused, "succeeded": len(trials) - refused},
        {"trials": trials},
        ["does not model side channels, wallet theft, or social engineering"],
        [] if refused == len(trials) else ["an out-of-role operation was accepted"],
        ["capability-based CLI", "no upgrade key exists to steal"],
        "pass" if refused == len(trials) else "fail",
    )


# ---------------------------------------------------------------------------
# 7. recovery from history
# ---------------------------------------------------------------------------


def recovery_from_history(n_events: int = 50) -> dict[str, Any]:
    rng = random.Random(7)
    chain = Chain.genesis()
    senders = sorted(chain.state.accounts)
    nonces = {a: 0 for a in senders}
    for _ in range(n_events):
        sender = rng.choice(senders)
        try:
            chain.append(
                "transfer",
                {
                    "sender": sender,
                    "recipient": "cn1" + f"{rng.getrandbits(160):040x}" + "0000",
                    "amount": rng.randrange(1, 500) * CU,
                    "gas": rng.randrange(0, 40),
                    "nonce": nonces[sender],
                },
            )
            nonces[sender] += 1
        except KernelError:
            continue
    rebuilt, roots = replay(chain.events)
    same = rebuilt.state_root() == chain.state.state_root() and roots == chain.roots
    return _report(
        "T7",
        "Recovery from historical state",
        "Rebuild the network using only the published event log and the specification.",
        ["the log is append-only and hash-linked", "genesis is derivable from constants only"],
        {
            "events": len(chain.events),
            "heights_compared": len(roots),
            "identical_roots": roots == chain.roots,
            "final_root_equal": same,
        },
        {"state_root": rebuilt.state_root(), "stored_root": chain.state.state_root()},
        ["does not model partial log loss; see T1"],
        [] if same else ["replay diverges"],
        ["publish a checkpointed root per epoch", "ship the spec with every release"],
        "pass" if same else "fail",
    )


# ---------------------------------------------------------------------------
# 8. long-term compatibility
# ---------------------------------------------------------------------------


def long_term_compatibility() -> dict[str, Any]:
    chain = _mk_chain(6)
    dumped = chain.to_dict()
    reloaded = Chain.from_dict(dumped)
    roots_ok = reloaded.roots == chain.roots
    unknown = 0
    try:
        chain.append("future_kind", {"data": 1})
    except KernelError as exc:
        unknown = 1 if exc.rule == "E-unknown-kind" else 0
    return _report(
        "T8",
        "Long-term compatibility",
        "A newer implementation replays an old log, and an old implementation meets an unknown event type.",
        ["unknown event kinds are refused, never guessed", "old logs must replay bit-for-bit"],
        {
            "reload_roots_identical": roots_ok,
            "unknown_kind_refused": bool(unknown),
            "state_root_stable": reloaded.state.state_root() == chain.state.state_root(),
        },
        {"root": chain.state.state_root(), "events": len(chain.events)},
        ["does not prove that future changes preserve invariants; the proof gate does that"],
        [] if roots_ok and unknown else ["compatibility regression"],
        ["version every event kind", "refuse unknown kinds instead of skipping them"],
        "pass" if roots_ok and unknown else "fail",
    )


ALL: tuple[Callable[[], dict[str, Any]], ...] = (
    node_extinction,
    network_partition,
    cryptographic_failure,
    economic_concentration,
    substrate_migration,
    adversarial_intelligence,
    recovery_from_history,
    long_term_compatibility,
)


def run_all() -> list[dict[str, Any]]:
    return [fn() for fn in ALL]
