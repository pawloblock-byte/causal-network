# S-06 — Security Model (Normative)

Status: Normative. Implements CONSTITUTION C-3, C-7, C-8. Reference code:
`reference/causal/crypto.py`, `reference/causal/bench.py` (`T3`, `T6`).

---

## 1. The claim being made

Not "unhackable". The claim is narrower and checkable:

> No single compromised component may be sufficient to rewrite the rules, destroy the
> supply invariant, or force two conflicting final histories.

Every defence below exists to keep that sentence true. Defences that cannot be tested are
listed as open problems instead of being counted as features.

## 2. Threat model

| # | Threat | Defence | Residual risk |
| --- | --- | --- | --- |
| 1 | Economic capture | No stake-weighted anything; equal validator weight; no governance opcode | Wealth still buys storage and service priority in markets |
| 2 | Software compromise | Formal verification, multiple independent implementations, reproducible builds | A shared dependency compromises all implementations at once |
| 3 | Quantum adversary | Cryptographic agility: algorithm tags, migration certificates, pluggable signatures | v1.0 ships no post-quantum signature; only the adapter slot |
| 4 | Data corruption | Merkle roots, checksum verification, independent replicas | Silent corruption below the checksum layer |
| 5 | Network partition | Finality requires quorum; partitions halt rather than fork | Liveness lost during partition |
| 6 | Physical destruction | Independent replication + erasure coding + CSTP | Regional catastrophe can still erase every replica |
| 7 | Adversarial superintelligence | Capability-limited interfaces; no privileged caller; proof-gated change | An agent with root on enough machines can still delete data |

## 3. Cryptographic agility

Every signature envelope carries an algorithm tag; every state carries the algorithm set in
force. A hash or signature change is a normal transition, not a hard fork, and it produces
a CSTP certificate.

Candidate families for Phase 1: `ML-KEM-768`, `ML-DSA-65`, `SLH-DSA`, plus a classical
fallback for interop. Standardisation status changes; the adapter boundary does not.

**v1.0 reality check.** The shipped key scheme is an HMAC-SHA256 *demonstrator*. It is
labelled in the artefact (`"alg": "hmac-sha256-demo"`), in the CLI output, and in every
guide. It exists so the suite runs with no external dependency. Anybody who puts value
behind it will lose that value, and the documentation says so in those words.

## 4. Capability model

There is no root key. There is no upgrade key. There is no admin RPC. An operator can:

- run a node, propose events, attest time, store data;
- not change constants, not mint, not freeze, not confiscate.

An agent — human or machine — gets exactly the capabilities its keys allow and nothing
else. `T6` exercises seven out-of-role operations and asserts that every one is refused.

## 5. Denial of service

Not solved, and not claimed. The protocol limits damage: per-event gas, bounded payloads,
bounded validator set, and a refusal to accept unknown event kinds. It does not promise
that a well-funded attacker cannot fill your disk. Storage pricing (S-07 §5) is the
economic answer; it is a mitigation, not a proof.

## 6. Specification audit

The gate in S-04 proves statements about a specification. If the specification is wrong,
the proofs are wrong in a very rigorous way. Therefore:

1. The normative text is small, numbered, and diffable.
2. Each article maps to a predicate and a test (Constitution appendix).
3. Changes to the text are themselves change packages with their own claims.
4. External review is required before any mainnet claim; v1.0 has had none.

## 7. Disclosure

See `SECURITY.md` for the reporting process, the supported versions, and the explicit
statement that v1.0 is a research artefact with no bug-bounty and no production support.
