# User Guide

This guide explains what a Causal Unit is, what the word "wallet"
means in v1.0, what a transfer actually does to a file, why there
is no staking or voting, what happens when you are offline, and
what recovery can and cannot do.

Read [GETTING-STARTED.md](GETTING-STARTED.md) first if you have
not run a transfer yet.

## 1. What v1.0 is, in one paragraph

The v1.0 reference build is a deterministic, offline program. It
creates a chain file, appends signed events to it, replays those
events through a pure kernel, and can prove that the result obeys
nine invariants. It has no peers, no database, no RPC interface
and no mainnet (S-13 §4). Everything you do happens on your own
disk, and every claim you can make about it is a claim about that
file.

## 2. The Causal Unit

A Causal Unit (CU) is the displayed denomination. The only unit
the protocol stores is the atom (S-00 §1):

| Unit | Atoms | Note |
| --- | --- | --- |
| atom | 1 | Smallest indivisible amount |
| CU | 100 000 000 | Displayed unit, 10^8 atoms |

Amounts are integers end to end. No implementation may hold a
balance in binary floating point, and the kernel has no rounding
step anywhere for you to exploit or be surprised by.

Total supply is fixed at **10 000 000 CU**, which is
`10^15` atoms. It never grows past the schedule and never
shrinks. Issuance follows a frozen seven-entry table of
cumulative caps (S-00 §2.1), measured in years from genesis:

| Epoch (year) | Released then (CU) | Cumulative (CU) |
| --- | --- | --- |
| 0 | 1 000 000 | 1 000 000 |
| 4 | 2 000 000 | 3 000 000 |
| 8 | 2 000 000 | 5 000 000 |
| 16 | 1 500 000 | 6 500 000 |
| 32 | 1 500 000 | 8 000 000 |
| 64 | 1 000 000 | 9 000 000 |
| 128 | 1 000 000 | 10 000 000 |

Release happens when an epoch advances, never because of
transaction volume, block count or gas burned (S-00 §2.1,
S-08). At genesis, 1 000 000 CU is released across four buckets —
infrastructure 30 %, liquidity 25 %, continuity 25 %, contributors
20 % (S-00 §2.2). Holding any bucket grants no vote, no veto and
no priority anywhere (C-3).

A CU has **no price**. It is not listed, not traded, and not
convertible in v1.0. Numbers in your chain file are accounting
entries, not money you can spend at a shop.

## 3. What a "wallet file" is here

v1.0 has no wallet GUI. When this documentation says wallet, it
means the file produced by:

```
$ causal keygen --out alice.key
```

That file holds a demonstration keypair and an address
(S-13 §3.3). Three consequences follow, and all three are
uncomfortable on purpose:

1. **The file is the credential.** It is not encrypted by the
   protocol, there is no passphrase flag, and there is no command
   that changes a key or rescues one. Whoever reads the file can
   sign as you.
2. **The file is not your balance.** Balances live in the chain
   file. A key with no chain beside it proves ownership of
   nothing you can display; a chain with no key cannot spend.
   Back up both, separately.
3. **The demonstration scheme is not secure.** Artefacts carry
   `"alg": "hmac-sha256-demo"`, and `verify` lists
   `demo-cryptography` under `warnings` (S-13 §3.3). Production
   deployments must bind a post-quantum adapter (ML-DSA-65 or
   later, S-06). Until then, treat key material as a placeholder
   that anyone technical could forge.

A useful habit: keep `alice.key` somewhere a backup can reach but
a screenshot cannot, and never paste it into a chat, a ticket or
a terminal history you do not clear.

## 4. What a transfer does

```
$ causal transfer --chain chain.json \
    --from alice.key --to BOB_ADDR \
    --amount 1.5 --gas 1000
```

The command appends **one** event and returns (S-13 §3.4). For an
amount of 1.5 CU and a fee of 1000 atoms — 1000 gas at a base fee
of 1 atom per gas:

| Entry | Atoms | CU |
| --- | --- | --- |
| Debit from sender | 150 001 000 | 1.50001 |
| Credit to recipient | 150 000 000 | 1.5 |
| Credit to providers | 1 000 | 0.00001 |
| Sum before and after | unchanged | unchanged |

Four properties you can rely on:

- The event is atomic. It applies completely or not at all; a
  refusal leaves the chain untouched.
- Insufficient balance is a refusal with exit code 1, not a
  partial transfer.
- The recipient is an address, not a name. Address encoding is
  implementation-defined (S-00 §8), so copy addresses; never
  type one from memory.
- Nothing about the transfer depends on the clock. Replay it
  tomorrow and you get the same state root.

## 5. Fees are redistribution, never destruction

This is the most important economic rule in the system, and it is
enforced by test, not by intention.

- Every fee is routed to resource providers pro rata to metered
  work: `FEE_ROUTING` is 100 % to providers, `BURN_ALLOWED` is 0
  (S-00 §3).
- If no provider can be credited, the fee waits in `escrow_fees`
  and stays inside `released` (S-00 §3). It is not deleted.
- The identity `sum(balances) + escrow = constant` holds under
  every fee operation (C-4, I4, `test_fee_is_redistribution`).

There is no burn address to send value to, no demurrage, no
inactivity tax and no expiry (C-4). A balance you do not touch is
worth the same number of atoms next year. `test_no_burn_opcode`
and `test_no_decay` exist precisely so that this cannot quietly
become false in a later revision.

Base fee mechanics: the fee is `gas × base_fee`, where the base
fee is bounded by 1 atom per gas at the floor and 1000 atoms per
gas at the ceiling, adjusted by a factor of 8 toward a target
block fullness of 50 % (S-00 §3). Congestion raises the price of
inclusion; it never destroys the proceeds.

## 6. Why there is no staking, governance or voting

Because none of those three can be added without breaking the
Constitution, and the protocol would rather be small than
contradict itself.

| Mechanism | Why it is absent |
| --- | --- |
| Staking / bonded weight | `VALIDATOR_WEIGHT` is the constant 1 for every validator (S-00 §4). Weight cannot be bought, so there is nothing to stake for. |
| Holder voting | The action enum has no vote, proposal or override variant (C-3, `test_no_governance_opcode`). |
| Operator or founder override | There is no founder key and no emergency path (C-10). |
| Rule changes by quorum | Changes pass a proof gate, not a poll (C-6, S-04). |

What replaces them is narrower and duller: a change package must
carry an independently verifiable proof that the nine articles
still hold (C-6). People who want to influence the rules can
write such a package or fork; they cannot buy the text of the
Constitution with CU, compute or validator count.

Be clear about the limit: C-3 removes *protocol* authority only.
Wealth still buys market influence, lobbying and service prices
(C-3, non-claim). Removing governance removes a lever; it does
not remove power.

## 7. What happens when you are offline

In v1.0, "offline" is the normal condition, because there are no
peers to be online with. What matters is what still works and
what refuses:

| Situation | Behaviour |
| --- | --- |
| No internet | Nothing changes. `init`, `keygen`, `transfer`, `state`, `verify` are local and deterministic. |
| Verification | `verify` works with networking disabled and produces identical results (C-8, `test_verification_is_offline`). |
| Epoch advance | Refused without a quorum of time attestations: exit 3, `refused: S08-time-uncertain` (S-13 §3.5). No issuance occurs. |
| Global finality | You must not claim it. Local ordering may continue; global finality may not be asserted (S-00 §5, S-03 §5). |
| Clock drift beyond 120 s | Epoch advancement and release stop (S-00 §5). The rest keeps working. |

The design principle is halt-on-uncertainty:
`ISSUANCE_HALT_ON_NO_TIME` is true. A network that cannot
establish time stops issuing rather than estimating. Estimating
would be a permanent, unrecoverable error in the supply record;
stopping is merely inconvenient.

## 8. Recovery, and its real risks

You have four options, in descending order of reliability.

**Option A — restore the key file.** Copy `alice.key` back from
your backup. This is the only option that restores the ability to
sign. The key file has no passphrase, so a backup is exactly as
sensitive as the original.

**Option B — rebuild the chain from genesis.** Keep your chain
file, or your exported event log, and replay it. Because the log
is append-only and hash-linked, a rebuilt chain reproduces every
historical state root byte for byte (C-9a,
`test_replay_reproduces_all_historical_roots`). If you kept only
the key, this option is unavailable: the key signs, it does not
remember.

**Option C — distribute copies.** Store the key and the chain in
different places, on different media, under different failure
modes. Ten copies in one drawer is one copy. The same logic as
the independence index applies to your own backups.

**Option D — nothing.** There is no custodian to call, no support
desk that can reset a key, no social recovery and no "forgot
password" flow in v1.0. If every copy is gone, the balance is
unspendable by anyone, and that is a feature of non-custodial
ownership, not a bug to be escalated.

| Risk | What it actually means |
| --- | --- |
| Key theft | Whoever holds the file can sign. There is no revocation command in the v1.0 contract. |
| Backup leak | Unencrypted copies are as good as the original to an attacker. |
| Demo cryptography | The HMAC demonstrator is forgeable in principle; it is a placeholder, not a boundary (S-13 §3.3, S-06). |
| Lost chain, kept key | Ownership exists but cannot be proven or displayed without the log. |
| No key rotation | A compromised key stays compromised for that address in v1.0. |
| Disk failure | Recovery is replay plus key restore, not a service call. |

C-9 states the intent honestly: losing a device must not mean
losing ownership *by default*, and recovery is designed to be
multi-path and non-custodial. It does not claim recovery is
always possible. Keep that sentence in mind before you hold
anything you would miss.

## 9. Troubleshooting

| Symptom | Likely cause | Do this | Exit |
| --- | --- | --- | --- |
| Transfer refuses, balance unchanged | Amount plus fee exceeds balance | Check `state`, lower `--amount` or `--gas` | 1 |
| `verify` returns `valid: false` | Tampered file, or a truncated write | Restore from backup; do not "fix" the file | 1 |
| `state_root` differs between two copies | One copy was edited or partially written | Compare heights, keep the longer valid chain | 1 |
| `epoch` refuses | Not enough attestations, or cap not reached | Recompute `K > 2M/3`; wait for the cap | 3 |
| `refused: G2-compatibility-missing` | Change package has no historical state-root certificate | Add the `compatibility` field (S-13 §3.8) | 3 |
| `causal` reports an unknown command | You asked for a capability v1.0 excludes, such as RPC | Read S-13 §4; do not script around it | 4 or 2 |
| `demo-cryptography` warning | Expected in every reference build | Nothing; it blocks a mainnet claim, not a local run | 0 |
| `--json` output will not parse | Progress text went to stdout without `--json`, or you piped stderr in | Re-run with `--json`; keep streams separate | 2 |
| Key file works, no balances appear | You are reading a different chain file | Point `--chain` at the file that holds your history | 0 |

Codes are defined in S-13 §2. A refusal always prints its rule
id; a refusal never exits 0. When a guide and a spec disagree,
the spec wins (S-00 preamble).

## 10. Where to read more

[FAQ.md](FAQ.md) answers the blunt questions.
[OPERATOR-GUIDE.md](OPERATOR-GUIDE.md) covers quorum and
independence. [GLOSSARY.md](GLOSSARY.md) defines every term used
above. Normative sources: the
[Constitution](../../CONSTITUTION.md),
[S-00](../../specs/00-CONSTANTS.md) and
[S-13](../../specs/13-cli-reference.md).
