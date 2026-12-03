# S-04 — Proof-Gated Evolution (Normative)

Status: Normative. Implements CONSTITUTION C-6. Reference code:
`reference/causal/proofgate.py`.

---

## 1. Why a gate instead of a vote

A vote answers "who wants this?". A gate answers "does this preserve the rules?". Only
the second question has a checkable answer. A token vote on rules also contradicts C-3,
which forbids balance-derived authority.

The gate therefore has no electorate, no committee, no veto holder, and no emergency
switch. If a change is needed urgently, it still has to be proven; urgency is not a proof.

## 2. Change classes

| Class | Condition | Outcome |
| --- | --- | --- |
| Contradiction | The package claims, or implies, the negation of C-1…C-9 | Deterministic refusal |
| Preservation | A machine-checkable proof that every article still holds | Admissible |
| Undecidable | No proof either way | Not admissible to the kernel; may exist outside it |

The third class is the honest one. Most interesting changes are undecidable in practice,
so an undecidable change is not rejected forever — it is kept *outside the kernel*, where
it cannot rewrite the constitution. This is what lets the network evolve without letting
it drift.

## 3. Package format

```json
{
  "change_id": "sha256 over the package minus this field",
  "kind": "implementation | core-rule",
  "target_layer": "L2",
  "summary": "one sentence",
  "assumptions": ["..."],
  "claims": {"I1": {"preserved": true, "evidence": "..."}, "...": {}},
  "proof": {
    "system": "lean4 | coq | isabelle | tla+ | agda | python-checker",
    "artifact_digest": "sha256",
    "verifiers": [
      {"name": "verifier-a", "version": "1.2", "result": "verified", "transcript_digest": "sha256"},
      {"name": "verifier-b", "version": "0.9", "result": "verified", "transcript_digest": "sha256"}
    ]
  },
  "compatibility": {
    "historical_roots": ["sha256", "..."],
    "replay_root": "sha256",
    "certificate_digest": "sha256"
  },
  "authority": {"grants_new_authority": false}
}
```

A `core-rule` change must name a machine-checked system. An `implementation` change may
use a checker (a test suite with a published transcript), but the same independence
requirement applies.

## 4. Decision procedure

```
Accept(P) = Verify(Q) ∧ Preserve(H) ∧ Compatible(C)
```

Executable rules, in order, each producing a stable rule id:

| Rule | Rejects when |
| --- | --- |
| `G1-integrity` | `change_id` does not hash to the package body |
| `G2-claims-incomplete` | any of I1…I9 is missing or not marked preserved |
| `G2-proof-unverified` | fewer than two distinct verifiers, or any reports failure |
| `G4-core-rule-needs-machine-check` | `kind = core-rule` and the proof system is informal |
| `G5-new-authority` | the package would create authority that did not exist |
| `G3-compatibility-missing` | no historical roots, no replay root, or replay root ≠ current state root |

The order matters only for reporting. All rules are evaluated; the first failure is
reported as `refused_by` and every failure is listed in `reasons`. A refusal is exit code
3 and never writes to the chain.

## 5. Verifier independence

A single verifier becomes a de facto ruler: whoever owns it decides what "proven" means.
Mitigations, all mandatory:

1. At least two independent verifier implementations, from different authors.
2. Published verifier specifications and a shared conformance corpus.
3. Proof artefacts that are checkable by third-party tools (no proprietary checker as
   the only path).
4. A small, formally reviewed core of verification rules.
5. No hosted verification service as a precondition for running the network.

This does not make verification infallible. A proof is only as strong as the statement it
proves, so the statement itself — the specification — is audited separately (S-06 §6).

## 6. Transition between rule sets

There is a difference between:

- changing *the rules that define the network* (a new `protocol_id`; a constitutional act);
- changing *how those rules are executed* (same `protocol_id`; an implementation change).

The first needs a full C-10 amendment. The second needs the gate plus a compatibility
certificate, and it must reproduce every historical state root. The reference test
`test_replay_reproduces_all_historical_roots` is the smallest embodiment of that rule.

## 7. Limits

- The gate can prove preservation relative to a formal statement of the articles. If the
  statement is wrong, the gate proves the wrong thing, faithfully.
- Cost: proofs are expensive and rare. A protocol that requires proofs for everything
  changes slowly. That is the intended trade, and it should be stated in the pitch.
- No gate can prevent a majority of operators from *forking*. It can only guarantee that
  the fork is visible, named as a fork, and unable to inherit the identity digest.
