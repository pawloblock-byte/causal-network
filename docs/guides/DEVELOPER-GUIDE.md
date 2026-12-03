# Developer Guide

This guide is for people changing the reference implementation
without changing what the network is. Read `CONSTITUTION.md`
first; it is short, and every rule below traces back to an article
in it.

## 1. Ground rules

- The Constitution is normative in the same sense as code. Each
  article maps to a predicate, an executable test and a spec
  section (C-0, appendix). A change that cannot be mapped that
  way does not enter the kernel.
- `specs/00-CONSTANTS.md` wins every disagreement (S-00
  preamble). If your patch needs a different constant, you are
  proposing a constitutional change, not a fix.
- The CLI is a contract, not a convenience layer (S-13). You may
  add commands. You may not change the meaning of an existing one,
  and you may not change its exit code.
- v1.0 has no transport, no database, no RPC and no mainnet
  (S-13 §4). Do not grow those in a patch and call it a detail.

## 2. Repository layout

The tree is deliberately small. What the contract requires, and
what this checkout currently contains:

| Path | Contents | In this checkout |
| --- | --- | --- |
| `CONSTITUTION.md` | Articles C-0…C-10, normative | Present |
| `specs/` | Numbered specifications, S-00…S-13 | All present |
| `reference/causal/` | Kernel, gate, CSTP, benchmarks, CLI | Present |
| `reference/tests/` | Conformance suite (34 tests) | Present |
| `formal/tla/` | TLA+ model of quorum safety | Present, not machine-checked |
| `whitepaper/` | The v1.0 paper | Present |
| `docs/guides/` | This guide set | Present |
| `SECURITY.md` | Referenced by the stderr banner | Present |
| `site/` | Static project site | Present, no external requests |

Module names inside `reference/` are **not** fixed by the
contract. Only three things are: the package installs with
`pip install -e reference/`, it runs as `python3 -m causal`, and
the command surface is exactly S-13 §1. Keep that mapping true
even if you reorganise files.

## 3. The kernel is a pure function

The kernel is `apply(state, event)`. It is specified as a total
function `apply : S × E → State ∪ {⊥}`, where `⊥` means the event
is rejected and the state does not move (C-2).

Non-negotiable properties, each with an enforcing test:

| Property | Rule | Test |
| --- | --- | --- |
| No I/O | Kernel imports no networking, time, filesystem or randomness module | `test_kernel_is_pure` |
| Deterministic | Same event log twice yields byte-identical `state_root` | `test_deterministic_replay` |
| No clock | Wall-clock delay cannot change any balance | `test_no_decay` (monotonicity) |
| Total | Every event in the domain either produces a state or `⊥` | Replay conformance |

Practical consequences when you write an event handler:

1. Take everything you need from the event and the state. If it
   needs a timestamp, the timestamp is an event field signed by
   its producer, not `time.time()`.
2. Iterate over sorted keys. Hash ordering that varies between
   processes will fail determinism tests intermittently, which is
   the worst kind of failure.
3. Put metering in the handler, not in a decorator that reads the
   clock. Gas is an integer count of abstract steps (S-00 §1).
4. Return a refusal with a rule id, not an exception. The CLI
   layer turns rule ids into exit codes (S-13 §2).

## 4. Adding an event type

Do these in order. Skipping one is how a protocol grows a second,
incompatible definition of "valid".

1. **Write the rule first.** State the transition in prose, map it
   to the article it must not break, and name the test you will
   add. If this paragraph is hard to write, stop.
2. **Add the variant to the action enum.** Check that it does not
   smuggle in a vote, proposal, burn, freeze or decay variant
   (C-3, C-4). `test_no_governance_opcode` and
   `test_no_burn_opcode` exist to catch exactly this.
3. **Add the event arm to `apply`.** Pure, total, sorted, no I/O.
4. **Extend the identifier.** `event_id` is
   `sha256("event:" || parent_ids || payload_digest)` (S-00 §7).
   New payload fields must enter the digest; an unsigned field is
   a field an attacker chooses.
5. **Extend the state.** New state fields must not create
   balance-dependent authority (C-3) and must keep
   `released + locked = 10^15` (C-5, I5).
6. **Add the invariant.** One test asserting the property the
   event promises, plus one asserting it refuses when it cannot
   deliver. Both must name the rule id.
7. **Prove replay.** Add the event to a fixture and assert that
   every historical `state_root` still reproduces (C-9a).
8. **Decide the layer.** If the behaviour is normative — it
   changes what a valid chain is — it needs a change package
   (§5). If it is an implementation detail, `kind` is
   `implementation` and the gate is still applied.
9. **Document it.** A spec section, a CLI line if the contract
   changed, and a paragraph in the guides. Undocumented behaviour
   becomes folklore within one release.

## 5. Writing a change package

The gate is mechanical (C-6, S-04). A package is admissible iff:

```
Accept(P) = Verify(Q) ∧ Preserve(H) ∧ Compatible(C)
```

Fields, as fixed by S-13 §3.8:

| Field | Meaning |
| --- | --- |
| `change_id` | `sha256("change:" || canonical(package))`, S-00 §7 |
| `target_layer` | Which layer the change touches: kernel, CLI, or docs |
| `assumptions` | What must be true for the proof to mean anything |
| `claims` | Which invariants the change preserves, and how, one entry per claim |
| `proof` | Artefact digest plus an independent verifier result |
| `compatibility` | Certificate replaying historical state roots |
| `kind` | `implementation` or `core-rule` |

A minimal package:

```json
{
  "change_id": "sha256:...",
  "target_layer": "kernel",
  "assumptions": ["total event order"],
  "claims": [{"article": "C-4",
              "how": "no opcode touches balances"}],
  "proof": {"artefact": "sha256:...",
            "verifier": "impl-b", "result": "ok"},
  "compatibility": {"certificate": "sha256:..."},
  "kind": "core-rule"
}
```

Exactly which keys live inside `proof` and `compatibility` is not
fixed by S-13 §3.8; what is fixed is that both must be present
and verifiable by someone who does not trust you.

Three outcomes, from C-6:

| Class | Result |
| --- | --- |
| Contradicts an article | Deterministic refusal, `refused_by` names the rule |
| Proves preservation of every article | Admissible under the declared transition rules |
| Cannot be proven safe | May not enter the kernel; out-of-kernel only |

Check it:

```
$ causal change --package pkg.json --json
{"accepted": false,
 "change_id": "sha256:...",
 "refused_by": "G2-compatibility-missing",
 "reasons": ["no certificate replaying historical state roots"]}
```

Exit code 3 means a rule refused you (S-13 §2). Fix the package,
not the gate. Note what the gate does not do: it ignores your
balance, your validator count and your reputation
(`test_gate_ignores_balance_and_operator_count`), and it cannot
save you from a bad specification or a broken verifier — which is
why S-04 requires independent verifier implementations and a
specification audit.

## 6. Running the tests

The suite is the executable form of the Constitution. Run it
before every commit:

```
$ python3 -m pytest -q
```

The tests you must never delete, because each one is an article
with a name (C-0 appendix):

| Test | Article |
| --- | --- |
| `test_kernel_is_pure` | C-2 |
| `test_deterministic_replay` | C-2 |
| `test_digest_stable_across_rebuild` | C-1 |
| `test_no_balance_weighted_authority` | C-3 |
| `test_no_governance_opcode` | C-3 |
| `test_no_burn_opcode` | C-4 |
| `test_fee_is_redistribution` | C-4 |
| `test_no_decay` | C-4 |
| `test_supply_conserved_under_all_actions` | C-5 |
| `test_issuance_requires_time_attestation` | C-5 |
| `test_proof_gate_rejects_undecidable` | C-6 |
| `test_gate_ignores_balance_and_operator_count` | C-6 |
| `test_independence_detects_collusion` | C-7 |
| `test_verification_is_offline` | C-8 |
| `test_replay_reproduces_all_historical_roots` | C-9 |
| `test_migration_cannot_drop_rights` | C-9 |
| `test_no_retroactive_edit` | C-9 |

CI also verifies a published fixture chain on every run (C-8). A
test that disappears from this table is a deleted article, and a
deleted article requires C-10.

## 7. Running the benchmarks

```
$ causal bench --out reports/ --json
```

One JSON report and one Markdown report per test, plus
`index.json` (S-13 §3.11). Each report carries the attack model,
assumptions, measured results, evidence artefacts, limits,
discovered failure points and proposed fixes. Write failure
points down as you find them; a benchmark edit that removes one
is a regression, not a cleanup.

## 8. Code style

- **Integers only for value.** No floats anywhere near a balance
  or a fee (S-00 §1). Atoms are integers; CU is a display
  division with an explicit, tested rounding rule.
- **Deterministic everything.** Sorted iteration, no unordered
  set differences in hashed output, no locale-dependent
  formatting.
- **Hash behind the interface.** All hashing goes through the
  `HashFunction` interface so SHA-256 can be replaced without
  touching call sites (I6). Always use domain tags: `"state:"`,
  `"event:"`, `"change:"`, `"cert:"` (S-00 §7).
- **Errors as rule ids.** `G2-compatibility-missing`,
  `S08-time-uncertain` and friends are the vocabulary of refusal.
  Never map a rule refusal onto exit 0 (S-13 §2).
- **Exit codes belong to the CLI layer.** The kernel knows
  nothing about process exit status.
- **Standard library only** in `reference/`. S-13 §3.3 chose the
  demonstrator specifically so the repository runs without
  third-party pins; if you truly need a dependency, justify it in
  the change package.
- **Narrow output.** Human-readable output should stay inside 80
  columns; readers run this on phones.
- **No silent additions.** A new flag, a new JSON field or a new
  warning is a contract change. Add it to S-13 first.

## 9. The line you must not cross

Anything that cannot be proven inside the kernel stays outside
it. C-6's third class is explicit: a change that cannot be shown
safe may not enter the kernel, and may exist only as an
out-of-kernel extension.

That gives you a real and useful place to build. An extension may
read verified state, produce new events through the public
surface, and make promises of its own — but it may not:

- add a state transition the kernel did not authorise;
- claim that an article is preserved because the extension says
  so;
- relabel unprovable behaviour as an implementation detail of the
  kernel.

If you find yourself arguing that a rule is "obviously safe", you
have found the boundary. Write the proof or stay outside.

## 10. Before you open a pull request

1. `python3 -m pytest -q` passes, including the fixture replay.
2. `causal verify` on your fixture returns `valid: true` and no
   new warnings.
3. New behaviour is in a spec section, the CLI contract, and the
   guides.
4. A change package exists if the change is normative, with
   `claims` covering every article it touches and a `compatibility`
   certificate.
5. The diff contains no unrelated edits, no formatting churn, and
   no file outside the layer you declared in `target_layer`.

C-10 lists the full release procedure: publish the diff, publish
the package, run the conformance suite locally and publish the
transcript, then publish `protocol_id` and the migration
certificate. Only then may a network call itself v1.x.

Sibling documents: [GETTING-STARTED.md](GETTING-STARTED.md),
[USER-GUIDE.md](USER-GUIDE.md), [OPERATOR-GUIDE.md](OPERATOR-GUIDE.md),
[GLOSSARY.md](GLOSSARY.md), [FAQ.md](FAQ.md). Normative:
[the Constitution](../../CONSTITUTION.md),
[S-00](../../specs/00-CONSTANTS.md),
[S-13](../../specs/13-cli-reference.md).
