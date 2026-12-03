# The Causal Network Constitution

**Article set C-1 … C-9, plus C-0 (scope) and C-10 (amendment).**
Version 1.0.0. Normative. Drafted to be machine-readable, testable, and void where it cannot be.

---

## C-0 — Scope and honesty clause

This Constitution defines what the Causal Network **is**, not what it promises. It is written so that
each article maps to (a) a predicate over states, (b) an executable test, and (c) a specification
section. Any article that cannot be mapped this way is struck from the text rather than kept as
decoration.

It is a constraint on the design that the following cannot be proven for any finite system and are
therefore never claimed: physical immortality, immunity from destruction, universal substrate
execution, and safety of any arbitrary change merely because it carries a proof.

## C-1 — Identity Independence

**Article.** The identity of the network is a mathematical object — the protocol digest — and not a
company, a server, a chain, a coin ticker, or any physical medium.

**Definition.** Constants are stated in S-00 §7. Identity is preserved under a transition
`a → b` when:

```
protocol_id(a) = protocol_id(b)  ∧  state_root(a) = state_root(b)  ∧  rights(a) ⊆ rights(b)
```

**Enforcement.** `causal digest` recomputes the digest from the normative files. `causal verify`
rejects any chain whose stored `protocol_id` differs from the recomputed one. `causal migrate`
refuses to issue a continuity certificate if the state root, the rights set, or the authority set
changes.

**Non-claim.** Preserving identity does not preserve *availability*. A network can be correct and
still be offline.

## C-2 — Substrate Independence

**Article.** The kernel is a pure function of `(state, event)`. It must be executable on silicon,
optical, biological, or quantum substrates whenever a substrate can represent the state and execute
the transition, and it may not depend on any property of a particular substrate.

**Definition.** For every event `e`: `apply(s, e)` performs no I/O, reads no clock, contacts no
network, and is deterministic. Formally, the reference kernel is a total function
`apply : S × E → S ∪ {⊥}`.

**Enforcement.** Structural test `test_kernel_is_pure`: the kernel module imports no networking,
time, filesystem, or randomness module, and replaying the same event log twice on two fresh
processes yields byte-identical `state_root`.

**Non-claim.** A substrate that cannot store the state or cannot run the rules is out of scope, and
the protocol says so instead of pretending otherwise.

## C-3 — Rule Non-Monopoly

**Article.** No amount of currency, compute, storage, or validator count confers the power to change
the rules. Economic weight may buy throughput and storage; it may never buy the text of the
Constitution.

**Definition.** The state transition function contains no operation whose effect depends on
`balance` except value transfer and fee payment. Constitutional text is not a state field: it is a
build artefact identified by `protocol_id`, and a change to it produces a *different*
`protocol_id` unless admitted through C-6.

**Enforcement.** Tests `test_no_balance_weighted_authority` (validator weight is the constant 1 for
every member) and `test_no_governance_opcode` (the action enum has no vote/proposal/override
variant).

**Non-claim.** Wealth still influences markets, lobbying, and service prices. This article removes
protocol authority, not economic power.

## C-4 — Ownership Freedom

**Article.** Holding, accumulating, or transferring Causal Units is never penalised. There is no
balance decay, no demurrage, no inactivity tax, no burn, and no balance-linked privilege.

**Definition.** The set of state-changing operations contains no operation `burn`, `decay`, `expire`,
or `freeze` applicable to a user balance. For every fee operation:
`Σ balances + escrow` is invariant.

**Enforcement.** `test_no_burn_opcode`, `test_fee_is_redistribution`, and a monotonicity property
test: replaying a chain with an added wall-clock delay cannot change any balance.

**Non-claim.** A holder may still lose value through market price, fraud, or key loss. Freedom of
ownership is not a price guarantee.

## C-5 — Fixed Supply

**Article.** The maximum supply is 10 000 000 CU and the issuance schedule is the frozen seven-entry
table of S-00 §2.1.

**Definition.** At every state:
`released + locked = 10^15 atoms`, `released` equals the cumulative cap of the current epoch, and
no event may increase either side beyond the schedule.

**Enforcement.** `test_supply_conserved_under_all_actions` fuzzes 10 000 random action sequences and
asserts the identity; `test_issuance_requires_time_attestation` asserts that a missing quorum of time
attestations blocks release instead of estimating it.

**Non-claim.** Fixed supply says nothing about price, liquidity, or distribution fairness.

## C-6 — Proof-Gated Evolution

**Article.** A change enters the kernel only if it carries a verifiable proof that it preserves
C-1…C-5, C-7…C-9. There is no discretionary body that can accept or reject a change, and no holder
vote.

**Definition.** A package `P = (A, H, Q, C)` is admissible iff

```
Accept(P) = Verify(Q) ∧ Preserve(H) ∧ Compatible(C)
```

where `A` are declared assumptions, `H` the preserved claims, `Q` the proof artefact with an
independent verifier result, and `C` a certificate replaying historical state roots.

Three classes, from S-04:

| Class | Outcome |
| --- | --- |
| Contradicts a constitutional article | Deterministic refusal |
| Proves preservation of every article | Admissible under the declared transition rules |
| Cannot be proven safe | May not enter the kernel; may exist only as an out-of-kernel extension |

**Enforcement.** `causal change` returns accepted/refused mechanically, with the refusing rule id.
`test_proof_gate_rejects_undecidable`, `test_gate_ignores_balance_and_operator_count`.

**Non-claim.** A proof is only as good as its specification and its verifier. The gate removes
discretion, not fallibility, which is why S-04 requires independent verifier implementations and
specification audit.

## C-7 — No Single Point of Failure

**Article.** State, specifications, and the ability to rebuild must be independently distributed. A
network whose ten replicas sit in one datacenter is not distributed in the sense of this article.

**Definition.** Rebuildability = `f(distinct domains, distinct operators, distinct implementations)`.
The Causal Independence Index `D(N)` of S-12 is the published measure, and a resilience claim
requires `D(N) ≥ 0.60` together with its raw inputs.

**Enforcement.** `causal independence` refuses to print a number without inputs;
`test_independence_detects_collusion` asserts that ten replicas under one operator score no better
than one.

**Non-claim.** Independence reduces correlated failure; it does not eliminate it.

## C-8 — Transparency and Independent Verification

**Article.** Any party may verify the state and any operation without asking permission from any
central actor.

**Definition.** `verify(chain) → {valid, invariants, state_root}` is computable from public data
alone with no privileged input, no API key, and no trusted third party. The kernel and its proofs
are published.

**Enforcement.** `test_verification_is_offline` runs verification with networking disabled and
asserts identical results; CI verifies a published fixture chain on every run.

**Non-claim.** Transparency of the protocol does not imply transparency of users. Personal data is
not required for verification and must not be collected for it (C-9).

## C-9 — Historical Compatibility and Rights

**Article.** No update may erase a valid right, rewrite a proven history, or quietly create an
authority that did not exist before. A user's identity is separable from a user's assets; losing a
device must not mean losing ownership by default.

**Definition.** Two sub-articles:

- **C-9a (history).** The event log is append-only and hash-linked; any state at height `h` is
  reproducible from genesis. A new release must reproduce every historical `state_root`.
- **C-9b (rights).** The rights surface — ownership, data ownership, access, delegation, transfer of
  responsibility, continuity after a provider disappears — is independent of the currency layer.
  Migrations must satisfy `rights(a) ⊆ rights(b)`.

**Enforcement.** `test_replay_reproduces_all_historical_roots`,
`test_migration_cannot_drop_rights`, `test_no_retroactive_edit` (editing any past event changes the
root and is detected).

**Non-claim.** Key loss is still a real risk; recovery is designed to be multi-path and
non-custodial, not impossible.

## C-10 — Amendment

**Article.** This document changes only by producing a new normative text, re-deriving `protocol_id`,
and demonstrating — with a verifier that anyone can run — that each of C-1…C-9 remains satisfied or
that the change is an explicit, declared, provable extension of the article set.

**Procedure.**

1. Publish the diff of normative files.
2. Publish the change package (S-04) with `claims` covering all nine articles.
3. Run the conformance suite locally; publish the transcript.
4. Publish the resulting `protocol_id` and the migration certificate (S-05).
5. Only then may a network call itself Causal Network v1.x.

There is no fast path, no emergency override, and no founder key. If a situation seems to require
one, that situation is a defect in the design and must be documented rather than hacked around.

---

## Appendix — Article-to-artefact map

The executable predicates are named `I1 … I9` and correspond one-to-one to articles
`C-1 … C-9`: `I1` implements C-1, `I2` implements C-2, and so on. A check named `In` that
does not correspond to `C-n` is a naming defect, not a new article.

| Article | Predicate | Test | Spec |
| --- | --- | --- | --- |
| C-1 | `identity_preserved` | `test_digest_stable_across_rebuild` | S-02 |
| C-2 | `kernel_pure` | `test_kernel_is_pure`, `test_deterministic_replay` | S-01 |
| C-3 | `no_balance_authority` | `test_no_balance_weighted_authority` | S-03, S-07 |
| C-4 | `no_destruction` | `test_fee_is_redistribution`, `test_no_decay` | S-07 |
| C-5 | `supply_conserved` | `test_supply_conserved_under_all_actions` | S-07 |
| C-6 | `accept(P)` | `test_proof_gate_rejects_undecidable` | S-04 |
| C-7 | `D(N) ≥ 0.60` | `test_independence_detects_collusion` | S-12 |
| C-8 | `offline_verification` | `test_verification_is_offline` | S-01, S-03 |
| C-9 | `rights_monotone`, `history_reproducible` | `test_replay_reproduces_all_historical_roots` | S-09 |

This map is itself normative: a test that disappears from this table is a deleted article, and a
deleted article requires C-10.
