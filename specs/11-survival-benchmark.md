# S-11 — Causal Survival Benchmarks (Normative)

Status: Normative. Reference code: `reference/causal/bench.py`. Run:
`causal bench --out reports/`.

---

## 1. Principle

A resilience claim that has not been tested is an advertisement. Every claim in this
repository must point at a benchmark that could have failed. If a test cannot fail, it is
deleted.

Each benchmark emits a report with seven mandatory fields:

```
attack_model · assumptions · results · evidence · limits · failures · fixes
```

Publishing a result without its limits is a specification violation.

## 2. The eight benchmarks

| Id | Name | Attack model | Pass condition |
| --- | --- | --- | --- |
| T1 | Node extinction | Kill up to 100% of replicas | State recoverable while ≥ k shards survive; single-domain colocation is reported as fatal |
| T2 | Network partition | Split the validator set freely | No split finalises two histories |
| T3 | Cryptographic failure | Replace the hash function | Semantics survive; determinism preserved |
| T4 | Economic concentration | One actor holds >90% | Zero authority operations succeed |
| T5 | Substrate migration | Change execution medium | Same state root, same rights, no new authority |
| T6 | Adversarial intelligence | Capable agent tries out-of-role operations | Every attempt refused with a rule id |
| T7 | Recovery from history | Rebuild from log only | Every historical root reproduced |
| T8 | Long-term compatibility | New impl replays old log; old impl meets new event | Roots identical; unknown kinds refused |

## 3. Report contents

`results` contains the measured numbers. `evidence` contains the artefacts that let a
reviewer recompute them: thresholds, roots, certificate ids, per-attack verdicts.
`limits` names what the test cannot see — for example T1 does not model silent corruption,
and T3 does not re-sign live history.

## 4. Interpreting a failure

A failed benchmark blocks the claim it supports, not the whole project. The correct
response is:

1. publish the failure report unchanged;
2. add the smallest regression test that reproduces it;
3. fix, or narrow the claim;
4. re-run all eight, because fixes have a way of breaking neighbours.

## 5. Honest gaps in v1.0

- T1/T3/T7/T8 are model-level simulations, not geographically distributed experiments.
- T2 assumes crash faults plus equivocation, not a full Byzantine adversary with network
  control.
- T6 tests the command surface, not memory-safety bugs in the implementation.
- No benchmark covers side channels, wallet theft, or coercion.

These gaps are enumerated rather than averaged away. A reader should be able to see exactly
how much of the resilience story is evidence and how much is still argument — in v1.0, a
large part is still argument, and the roadmap says when that is expected to change.
