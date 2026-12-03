# S-01 — The Causal Kernel (Normative)

Status: Normative. Implements CONSTITUTION C-1, C-2, C-8. Reference code:
`reference/causal/kernel.py`, `reference/causal/invariants.py`.

---

## 1. Definition

The kernel is a total function over states and events:

```
K = (S, R, T, I, V)
```

| Symbol | Meaning | Where it lives |
| --- | --- | --- |
| `S` | set of reachable states | `State` |
| `R` | causal relation over events | `Event.parents` |
| `T` | transition rules | `apply(state, event)` |
| `I` | invariants that must hold in every state | `invariants.check_all` |
| `V` | verification procedure | `verify` = fold + `check_all` |

`apply : S × E → S ∪ {⊥}`. The bottom element `⊥` is represented as a raised
`KernelError` carrying a rule id. A refused transition leaves the state byte-identical:
refusal is not a partial write.

## 2. Purity contract

The kernel MUST NOT:

- read the wall clock, monotonic clock, or any timer;
- open files, sockets, devices, or environment variables;
- use randomness or process/host identity;
- depend on dictionary insertion order, locale, or floating point.

The kernel MAY use integers, strings, and ordered byte comparisons. Every hash is
defined over canonical JSON with sorted keys (S-00 §7).

**Enforcement:** `test_kernel_is_pure` greps the module for banned imports and calls.
This is a weak but cheap structural check; the strong check is `test_deterministic_replay`,
which replays the same log in two fresh processes and compares state roots.

## 3. State

A state `s` is the tuple:

```
s = (accounts, nonces, released, locked, escrow, epoch, base_fee,
     genesis_time, last_attested, substrate, protocol_id, rights,
     changes, network_manifest, events)
```

`escrow` holds fees that have not yet been routed to a resource provider. It is
value that exists but is not spendable by a user, and it stays inside `released`.

### 3.1 State root

```
leaves      = [ "addr:balance:nonce" for addr in sorted(accounts) ]
accounts_m  = merkle_root(leaves)                # odd node promoted unchanged
state_root  = sha256("state:" || canonical({
                  accounts_merkle, released, locked, escrow,
                  epoch, base_fee, rights, protocol_id }))
```

The substrate name is **not** part of the state root. This is deliberate: if it were,
a substrate migration could never preserve identity (C-1) — the very thing S-05 has to
prove. Substrate is metadata, and it is bound elsewhere (migration certificate).

## 4. Events

An event is `(height, kind, payload, parents, logical_time)`; its digest is
`sha256("event:" || canonical(body))`. `height` is the index in the log.
`parents` is a non-empty set of earlier event digests, with `"genesis"` as the
sentinel parent of height 0. `logical_time` is `1 + max(parents' logical_time)`.

`R` is the transitive closure of `parents`. Two events are concurrent iff neither
reaches the other. Concurrency is a first-class notion: without it, a network with
no shared clock cannot distinguish "later" from "unrelated".

### 4.1 The four event kinds of v1.0

| Kind | Payload | Effect |
| --- | --- | --- |
| `transfer` | sender, recipient, amount, gas, nonce | moves value, pays fee, bumps base fee |
| `epoch` | attested_unix, attestations[], validators | releases schedule tranche |
| `change` | change_id, claims, proof, authority, kind | records an admitted proof-gated change |
| `migration` | to_substrate, target_root, certificate_id | records a completed CSTP transition |

Unknown kinds MUST be refused with `E-unknown-kind`. A node that skips an unknown
event silently forks itself; that is why skipping is forbidden rather than discouraged.

### 4.2 Transfer arithmetic

```
fee        = gas × base_fee
cost       = amount + fee
require    nonce(sender) == expected
require    balance(sender) >= cost
sender    -= cost
recipient += amount
escrow    += fee
```

`fee` is never subtracted from total value. `base_fee` moves by at most `1/8` per event,
towards the target of 20 000 gas, clamped to `[1, 1000]` atoms per gas (S-07 §3).

### 4.3 Epoch arithmetic

```
idx       = epoch + 1
require   idx < 7
require   validators >= 4
require   |attestations| > 2·validators/3
median    = median(attestations)
require   |attested_unix − median| <= 120 s
require   attested_unix >= genesis_time + year(idx)·31 556 952
delta     = cap(idx) − released
require   delta > 0
released  = cap(idx);  locked -= delta;  epoch = idx
continuity_account += delta
```

Issuance is all-or-nothing (S-08 §5). A failed `epoch` event changes nothing.

## 5. Verification

```
verify(chain):
    s0  = genesis_from_constants()
    for e in chain.events:
        s  = apply(s, e)                 # refusal ⇒ invalid
        check e.height == index
        check e digest recomputes
        check e.parents ⊆ prior digests ∪ {"genesis"}
    check all nine invariants on s
    recompute roots and compare to stored roots
```

The verifier needs no network, no peer, no API key and no trusted operator.
It is the whole of C-8: verification is a pure function of public bytes.

## 6. Limits

- The kernel proves transition correctness, not liveness. A perfectly valid chain can
  stop growing.
- The kernel cannot prove that the *specification* is the right one; it can only prove
  that an implementation matches it.
- `apply` validates structure, not signatures in v1.0 (see S-06 §4 on the demonstration
  algorithm). Signature binding is a Phase-1 requirement and is named as a gap, not
  hidden as a feature.
- Gas is metered by declared `gas` per event in v1.0, not measured by an interpreter.
  A production VM must measure, and the economic layer is written so that only the
  measurement source changes.
