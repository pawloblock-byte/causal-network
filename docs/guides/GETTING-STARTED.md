# Getting Started

Fifteen minutes, from an empty directory to a verified chain you
can read by hand. Every command below is part of the normative CLI
contract (S-13 §1). Nothing here needs a network connection, an
account, or a coin.

## Read this box first

- You are running a **reference build**. Every `causal` invocation
  prints one line to stderr:
  `reference build: not for production; see SECURITY.md`.
  That line is expected on every run.
- Keys produced here are **demonstration** keys
  (`"alg": "hmac-sha256-demo"`, S-13 §3.3). They are explicitly
  insecure and must be replaced by a post-quantum adapter
  (ML-DSA-65 or later, S-06) before any real value exists.
- Causal Units in this chain are integers in a file. They are not
  listed on any venue, have no price, and cannot be sold.
- v1.0 has no networking, no database, no RPC, no wallet GUI and
  no mainnet (S-13 §4). "Transfer" means appending an event to
  your local chain file.

Time budget: about 12 minutes of typing, 3 minutes of reading.

## Step 1 — Check the toolchain (1 min)

You need Python 3 with the `venv` module. Confirm both exist:

```
$ python3 --version
$ python3 -m venv --help
```

If either fails, install Python 3 from your distribution before
continuing. Do not install into a system interpreter; the next
step isolates everything.

## Step 2 — Create a virtual environment (2 min)

```
$ mkdir causal-work && cd causal-work
$ python3 -m venv .venv
$ . .venv/bin/activate
$ python3 -m pip install -e reference/
```

The `-e` install is editable: editing files under `reference/`
changes the installed package immediately, which matters in
[DEVELOPER-GUIDE.md](DEVELOPER-GUIDE.md). Your prompt should show
`(.venv)`; if `causal` is not found later, you skipped the
activation line.

## Step 3 — Confirm the install (1 min)

```
$ causal digest
protocol_id  sha256:...
genesis_id   sha256:...
```

This is the exact output shape of `digest` (S-13 §3.1): two
labelled lines. The hashes are derived from the normative files
via S-00 §7. If you edit `CONSTITUTION.md` or any file in
`specs/`, `protocol_id` changes — that is deliberate, so a fork
cannot pose as the same protocol. A trailing stderr line about
the reference build is normal.

## Step 4 — Make two keys (1 min)

```
$ causal keygen --out alice.key
$ causal keygen --out bob.key
```

Each run writes a demonstration keypair and prints the address
that goes with it. Copy both addresses; alice's address funds the
next step and bob's is your `--to`.

Two things to understand now:

1. The key file **is** the secret. There is no passphrase flag in
   the v1.0 contract, and no command that rotates or recovers a
   key. Anyone holding the file can spend.
2. The address format is implementation-defined (S-00 §8), so do
   not hand-construct one. Copy what `keygen` prints.

## Step 5 — Create the genesis chain (1 min)

Fresh keys hold nothing: the supply starts in four genesis
buckets (S-00 §2.2). For a local experiment, move a little from
the contributors bucket to alice at genesis:

```
$ causal init --out chain.json --fund ADDR_FROM_ALICE=10
$ echo $?
0
```

`--fund` is an explicitly experimental convenience for local
chains (S-13 §3.2): it debits the contributors bucket and credits
your address in the genesis state itself, so no privileged
command exists afterwards. Drop the flag for a pristine chain.

`init` is deterministic (S-13 §3.2): the same arguments always
produce a byte-identical genesis state, with no timestamps and no
randomness. The file contains the seven-entry issuance schedule
from S-00 §2.1, the four genesis buckets from S-00 §2.2,
`released = 1 000 000 CU`, `locked = 9 000 000 CU`, and an empty
event log (genesis itself is implicit, not an event).

Treat `chain.json` as a document, not a database. Open it, look
at it, keep a copy.

## Step 6 — Move value between the two keys (2 min)

```
$ causal transfer --chain chain.json \
    --from alice.key \
    --to ADDR_FROM_BOB \
    --amount 1.5 \
    --gas 1000
```

`--amount` is in CU; `--gas` is the metered work you are willing
to pay for. The event debits `amount + fee`, credits `amount` and
holds `fee` in escrow until a resource provider is paid
(S-13 §3.4). At the base-fee floor of 1 atom per gas (S-00 §3),
1000 gas costs 1000 atoms, which is 0.00001 CU. Fees are
transfers: `sum(balances) + escrow` never changes.

The command refuses with exit code 1 if the balance is short or
if the resulting state would break an invariant. It does not
partially apply. If you see exit 1, run `causal verify
--chain chain.json` before retrying anything.

## Step 7 — Inspect the state (1 min)

```
$ causal state --chain chain.json
```

The human-readable form reports height, released, locked, the
top accounts, escrow, the current epoch and the base fee
(S-13 §3.6). Add `--json` for machine reading; the object schema
of `state` is not fixed by the contract, so parse `verify` instead
when you need a stable shape.

Run it again ten minutes later. Nothing will have changed: there
is no wall-clock dependence anywhere in the kernel (C-2).

## Step 8 — Verify the chain (2 min)

```
$ causal verify --chain chain.json --json
```

`verify` replays every event from genesis through the kernel,
recomputes `state_root` and evaluates the nine invariants
(S-13 §3.7). The stable output object looks like this — the
`invariants` array is truncated to one entry for width:

```json
{
  "valid": true,
  "protocol_id": "sha256:...",
  "genesis_id": "sha256:...",
  "height": 42,
  "state_root": "sha256:...",
  "released_atoms": 100000000000000,
  "locked_atoms": 900000000000000,
  "invariants": [{"id": "I5", "ok": true,
    "detail": "released+locked == MAX_SUPPLY"}],
  "warnings": [],
  "errors": []
}
```

## Step 9 — Read that object field by field (2 min)

| Field | What it means |
| --- | --- |
| `valid` | True only when every invariant is `ok` and `errors` is empty. Warnings do not clear this flag. |
| `protocol_id` | Digest of the normative files (S-00 §7). Must equal the `digest` output. |
| `genesis_id` | That digest plus the genesis allocation and issuance schedule. Pins your chain to one genesis. |
| `height` | Events replayed after genesis. Your number will be small, not 42. |
| `state_root` | Merkle root over sorted `(address, balance)` pairs, domain-tagged `"state:"` (S-00 §7). Two chains with the same root have the same balances. |
| `released_atoms` | Issued supply in atoms. At genesis this is `1e14` atoms = 1 000 000 CU. |
| `locked_atoms` | Unissued supply. `released + locked` is always `1e15` atoms (I5). |
| `invariants` | One result per invariant I1–I9, with a human `detail` string. |
| `warnings` | Non-fatal findings. `demo-cryptography` appears here; it blocks any mainnet claim but not `valid`. |
| `errors` | Fatal findings. Non-empty `errors` means exit code 1, regardless of `valid`. |

Check two arithmetic facts against your own file: the two
`*_atoms` fields add to `1000000000000000`, and the account
balances add up to the transfer you made. If both hold, you have
understood the schema.

## Step 10 — Try to break it (2 min)

Make a copy, edit one balance by hand, and verify:

```
$ cp chain.json tampered.json
# edit any balance digit in tampered.json
$ causal verify --chain tampered.json --json
$ echo $?
1
```

The state root no longer matches the recomputed one and `verify`
reports an error. This is the property C-9a rests on: the log is
append-only and hash-linked, so a retroactive edit is detectable
rather than invisible.

## Exit codes you will meet today

| Code | Meaning | Typical cause here |
| --- | --- | --- |
| 0 | Success, all invariants hold | Normal path |
| 1 | Artefact invalid | Tampering, short balance, broken invariant |
| 2 | Usage error | Typo in a flag, missing file argument |
| 3 | Refused by a protocol rule | `epoch` without enough time attestations |
| 4 | Capability absent in v1.0 | Asking for something S-13 §4 excludes |

Codes 3 and 4 always print the refusing rule id, for example
`refused: S08-time-uncertain` (S-13 §2). A refusal never exits 0.

## Where to go next

- [USER-GUIDE.md](USER-GUIDE.md) — units, wallets, fees, recovery.
- [OPERATOR-GUIDE.md](OPERATOR-GUIDE.md) — the simulator, quorum,
  time attestation, independence.
- [DEVELOPER-GUIDE.md](DEVELOPER-GUIDE.md) — kernel, events,
  change packages, tests.
- [GLOSSARY.md](GLOSSARY.md) and [FAQ.md](FAQ.md).
- [S-13, the CLI contract](../../specs/13-cli-reference.md) is the
  authority for every flag you typed above; when a guide and a
  spec disagree, the spec wins (S-00 preamble).
- [S-00, canonical constants](../../specs/00-CONSTANTS.md) and the
  [Constitution](../../CONSTITUTION.md) explain the numbers and
  the rules behind them.
