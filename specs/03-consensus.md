# S-03 — Causal Consensus (Normative)

Status: Normative. Implements CONSTITUTION C-3, C-7, C-8. Reference code:
`reference/causal/kernel.py` (epoch/ordering), `reference/causal/bench.py` (partition).

---

## 1. What consensus has to decide here

Three separate questions, often conflated:

```
Valid(s') = P_state ∧ P_causal ∧ P_consensus
```

| Predicate | Question | Answered by |
| --- | --- | --- |
| `P_state` | Is the transition allowed by the rules? | the kernel (S-01) |
| `P_causal` | Is the ordering consistent with happens-before? | the causal DAG |
| `P_consensus` | Did the network agree on finality? | quorum certificate |

A validator that answers only the third question is unsafe. A validator that answers
only the first is a calculator. All three are required for a state to be final.

## 2. Validator set

- Every validator has weight `1`. There is no stake, no delegation, no balance input,
  and no way to buy membership. This is a constitutional constant (S-00 §4), not a
  tunable parameter — see C-3.
- Membership is an out-of-band social fact in v1.0: an operator set is published, and
  changing it is a constitutional act (C-10), not a state transition.
- Minimum size is 4. Below that the network may order and serve local state but MUST NOT
  claim finality.

## 3. Quorum and finality

```
quorum(M) = floor(2M/3) + 1
```

For `M = 10`, `quorum = 7`. For `M = 4`, `quorum = 3`.

A certificate is a set of signed statements over the same `(height, state_root)` from a
quorum of distinct validators. Finality is the existence of one certificate per height.

**Safety argument (informal).** Two certificates at the same height would require two
sets of 7 out of 10, which intersect in at least 4 validators. At least one of those must
have signed both. That validator is a provable equivocator, and the proof is a
`(height, rootA, rootB, sigA, sigB)` tuple that any observer can check. The protocol
treats equivocation as a fault that halts that validator's participation; it does not
slash balances, because C-4 forbids balance penalties as a class of operations.

**Liveness is not guaranteed.** This is stated, not hidden: enough validators offline and
the chain simply stops finalising. A network that promises liveness under arbitrary
failure is lying or is assuming synchrony it cannot enforce.

## 4. Three operating modes

| Mode | Trigger | Required behaviour |
| --- | --- | --- |
| Normal | quorum reachable, clocks healthy | order, finalise, release on schedule |
| Partition | two sides each below quorum | both sides keep local state, refuse finality; no conflicting certificates |
| Total outage | no quorum anywhere | local read-only + local operation queue; NO global finality claim |

Rule: it is always preferable to stop than to produce two final histories. `T2` in S-11
shows that the quorum arithmetic leaves no split that finalises twice: for 10 validators,
the largest finalising side is 7 and the other is 3.

## 5. Causal ordering

- Each event names its parents; `logical_time` is derived, never asserted by the sender.
- Two events with no ancestor relation are concurrent. Ordering them by wall clock is
  forbidden: there is no global clock to appeal to, and the protocol refuses to pretend.
- Conflicting events at the same height are resolved by the canonical rule in S-08 §2:
  the event whose digest sorts first wins, among those with a full certificate. This is
  arbitrary but *publically computable*, which is what matters.

## 6. Sybil resistance

Weight is equal, so Sybil resistance cannot come from stake. It comes from the admission
process for the validator set: operators must be independent per S-12 (distinct domain,
organisation, energy, software), and membership growth is a published, reviewable act.
This is the honest weak point of an equal-weight design, and it is named here rather than
papers over: a set of "10 validators" that are 10 processes on one laptop is one
validator wearing a costume. S-12's independence index exists precisely to measure that.

## 7. What v1.0 actually implements

The reference build implements the deterministic bookkeeping — equal weights, quorum
arithmetic, the three modes, the equivocation check, causal parents, and the partition
simulation. It does **not** implement message transport, signature aggregation over a
network, or a live validator daemon. Those are Phase 2 (S-11 roadmap in the whitepaper)
and the CLI refuses to pretend: there is no `node serve` command in v1.0.
