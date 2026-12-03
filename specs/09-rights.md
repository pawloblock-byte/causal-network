# S-09 — Rights and Privacy (Normative)

Status: Normative. Implements CONSTITUTION C-9b. Reference code:
`reference/causal/kernel.py` (`rights`, `nonces`), `reference/causal/cstp.py`.

---

## 1. Rights are a separate layer

Ownership of a unit and ownership of a right are different objects. The rights set is
carried in state and is monotone under transition:

```
rights(genesis) = {
  ownership, data-ownership, access, delegation,
  responsibility-transfer, continuity, proof-of-ownership }
```

A transition may add a right; removing one requires a C-10 amendment. The check is
mechanical (`rights(a) ⊆ rights(b)`) and is asserted in `test_migration_cannot_drop_rights`.

## 2. What each right means

| Right | Meaning | Not a promise of |
| --- | --- | --- |
| ownership | you control the balance at your address | price stability |
| data-ownership | you control the payloads you publish | confidentiality of a public chain |
| access | you can read and verify state without permission | bandwidth availability |
| delegation | you can authorise another key to act for you | unlimited scope by default |
| responsibility-transfer | liability for an action can move with an explicit signed act | anonymity |
| continuity | your assets survive a provider disappearing | survival if every key is lost |
| proof-of-ownership | you can prove control without revealing the secret | legal identity verification |

## 3. Separation of identities

Three identifiers never collapse into one:

- **protocol identity** — the rule set (`protocol_id`);
- **user identity** — optional and never required for verification;
- **asset identity** — balance entries under an address.

No verification path may require personal data. `verify` takes bytes, not people. The
protocol stores no names, no email addresses, no IP addresses and no device identifiers;
if a future implementation adds metadata, it does so off-chain and outside the kernel.

## 4. Recovery

Key loss is real, and pretending otherwise is a design flaw disguised as purity. Recovery
is multi-path and non-custodial:

1. **Pre-declared delegates** — `k-of-n` keys you chose in advance, with a delay window.
2. **Social recovery** — a set of independent guardians who cannot move funds alone.
3. **Hardware redundancy** — the boring, effective option.
4. **Succession** — a time-locked, pre-signed transfer that activates only after a declared
   silence period.

Each has a failure mode that must be stated: delegates can collude, guardians can be
tricked, hardware burns, succession can trigger too early. There is no fifth option in
which a central party restores your account, because that option is custody.

## 5. Privacy boundary

The protocol is **not** a privacy chain. Balances and transfers are public by construction,
because independent verification is a constitutional article (C-8). Privacy features that
exist are:

- separation of protocol/user/asset identity;
- proof-of-ownership without revealing the secret;
- optional zero-knowledge statements at the application layer (L8), not in the kernel.

Anyone who needs confidentiality should not put plaintext in a globally replicated public
log. The documentation says this plainly rather than implying privacy it cannot deliver.

## 6. Retention

The log is append-only (C-9a), so data cannot be deleted by design. A user who publishes a
payload must assume it is permanent. Tools for encrypting payloads belong to L8 and are
outside the kernel; the kernel cannot un-publish anything, and pretending otherwise would
be a false promise in the most literal sense.
