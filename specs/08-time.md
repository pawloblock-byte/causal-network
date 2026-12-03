# S-08 — Causal Time Protocol (Normative)

Status: Normative. Implements the time clauses of CONSTITUTION C-5 and C-8.

---

## 1. Three clocks, never confused

| Clock | Definition | Used for |
| --- | --- | --- |
| Logical | `1 + max(parent.logical_time)` over the causal DAG | ordering, conflict resolution |
| Physical | median of ≥ quorum substrate timestamps, drift ≤ 120 s | epoch gates, operator SLAs |
| Release | index into the frozen issuance schedule | tranche release |

Activity is not a clock. Ten thousand transactions in a minute do not advance a year, and
a quiet month does not delay one. This is the correction to every "event-density clock"
design that mistakes throughput for time.

## 2. Ordering rule

Two events are ordered iff one is an ancestor of the other in the causal DAG. Otherwise
they are concurrent, and concurrency is preserved rather than resolved by guesswork.
When a canonical order is required (for state diffs and certificates), concurrent events
are sorted by digest ascending. The rule is arbitrary but computable by everyone, which is
the only property that matters.

## 3. Physical time acquisition

```
attested = median(t_1 … t_k)     with k > 2M/3 and M ≥ 4
accept   iff |claimed − attested| ≤ 120 s
```

Attestations come from operators. An operator that reports a timestamp more than 120 s
from the median is outvoted, not punished. v1.0 takes attestations as an event payload; a
production network would collect them over the transport layer, which v1.0 does not have.

## 4. Release epoch

```
release_time(idx) = genesis_time + year(idx) × 31 556 952 seconds
require attested ≥ release_time(epoch+1)
require delta = cap(epoch+1) − released > 0
```

`31 556 952` is the mean Gregorian year (365.2425 days). The schedule stores **years**, not
timestamps, so a leap-second or timezone policy cannot silently shift a tranche.

## 5. Halt on uncertainty

If quorum time is unavailable, issuance stops. The network may keep ordering transfers in
local mode; it may not release units, and it may not claim global finality. This is a
deliberate preference for correctness over progress:

> A missed tranche is a delay. A tranche released on a guess is a permanent accounting
> error that nobody can undo, because burning is forbidden.

The CLI encodes this: `causal epoch` exits 3 with `refused: S08-time-uncertain` and writes
nothing.

## 6. Drift and partition

- Drift tolerance 120 s is generous enough for consumer hardware and tight enough that a
  compromised operator cannot move a tranche by a year.
- During a partition, neither side can reach a quorum of timestamps, so neither side
  releases. Both sides resume from the same `epoch` value after healing, which keeps the
  supply identity intact.
- Clock rollback below `genesis_time` is refused (`S08-too-early`).

## 7. Limits

- Physical time is social: it depends on operators reporting honestly in aggregate. The
  protocol bounds the damage of one liar; it cannot bound the damage of a coordinating
  majority, and says so.
- The protocol does not attempt to prove that a year has 31 556 952 seconds of real time.
  It defines an epoch of that length and requires attestation; anyone who prefers a
  different convention is free to fork, visibly, with a new `protocol_id`.
