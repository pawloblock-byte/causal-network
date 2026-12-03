# S-07 — Economics (Normative)

Status: Normative. Implements CONSTITUTION C-4, C-5. Reference code:
`reference/causal/kernel.py`, `reference/causal/constants.py`.

---

## 1. One asset, three accounting concepts

| Concept | Role | Is it a token? |
| --- | --- | --- |
| Causal Unit (CU) | the only monetary asset | yes, and the only one |
| Causal Gas | a unit of metered work used to price an operation | no |
| Resource Credit | a receipt for resources supplied to the network | no |

Users hold CU. Gas is a price unit that appears in fee arithmetic and never in a wallet.
A resource provider is paid in CU for metered work; the credit is the receipt, not a
second currency.

## 2. Supply

```
MAX_SUPPLY = 10 000 000 CU = 10^15 atoms
released + locked = MAX_SUPPLY          at every state
```

Schedule (frozen, S-00 §2.1): years 0, 4, 8, 16, 32, 64, 128 with tranches
1M, 2M, 2M, 1.5M, 1.5M, 1M, 1M.

Three properties the implementation must keep:

1. `released` equals the cumulative cap of the current epoch, never a rounded approximation.
2. Release is gated by attested time (S-08), never by activity, gas consumed, block count,
   or the number of transfers.
3. No event increases `released` outside the schedule. There is no mint opcode.

## 3. Fees

```
fee = gas × base_fee
base_fee ∈ [1, 1000] atoms/gas
adjustment: ±1/8 of base_fee per event towards 20 000 gas target
```

Fees are **redistribution, never destruction**:

- the payer loses `fee`;
- the provider (or, in v1.0 with no providers, the escrow account) gains exactly `fee`;
- `sum(balances) + escrow` is invariant under every fee operation.

Why no burn: burning contradicts C-4 (no destruction of value) and C-5 (fixed supply is a
fixed *maximum*, and burning would make the effective supply a function of usage). A
deflationary fee market is a legitimate design; it is just not this one, and the spec says
which one it is.

## 4. Genesis allocation

| Bucket | CU | Rule |
| --- | --- | --- |
| infrastructure | 300 000 | to independent operators, per published bootstrapping agreement |
| liquidity | 250 000 | segregated custody; market-making inventory only |
| continuity | 250 000 | disbursed only by pre-committed, published rules |
| contributors | 200 000 | vested against verified contribution |

No bucket carries authority. Holding 100% of a bucket confers zero votes, zero vetoes and
zero priority. The genesis accounts are ordinary accounts: visible in the state, auditable
by anyone, indistinguishable in rights from any other account.

## 5. Resource pricing

Storage and compute are priced per metered unit. v1.0 declares `gas` per event rather than
measuring it; a production VM must measure, and the price formula is written so that only
the measurement source changes:

```
price(op) = gas(op) × base_fee        # atoms
```

Priority is by fee offered, not by balance held. There is no "whale lane".

## 6. Continuity fund rules

Disbursement must be:

- rule-based, with published triggers;
- bounded per period;
- verifiable on-chain or via a published signed statement;
- unable to grant protocol authority.

A continuity fund that can be spent at will is a treasury, and a treasury is a government
in waiting. The fund here is a *bounded maintenance budget*, and the rules are published
before the first unit moves.

## 7. Issuance and the continuity account

Released tranches are credited to a continuity account, not auctioned. Distribution from
that account follows §6. This keeps the supply identity trivially checkable while leaving
distribution policy explicit and auditable.

## 8. Concentration

The protocol cannot prevent one actor from buying 90% of the supply. It prevents that
actor from converting wealth into authority (`T4`). Anything stronger would require
ownership caps or transfer restrictions, both of which contradict C-4 and are therefore
out of scope by design, not by oversight.
