# S-02 — Causal Identity (Normative)

Status: Normative. Implements CONSTITUTION C-1 and C-9a.

---

## 1. What identity is

Identity is not a domain name, a genesis file, a chain id chosen by an operator, or a
ticker. It is the digest of the normative rule set:

```
protocol_id = sha256("protocol:" || canonical(constant_block))
genesis_id  = sha256("genesis:"  || canonical(protocol_id, allocation, schedule))
```

`constant_block` is S-00 §1–§7 in structured form. Any edit to a constitutional
constant changes `protocol_id`, which is the point: a fork must be visible as a fork.

## 2. Identity preservation under transition

A transition `a → b` (implementation upgrade, substrate migration, chain export) preserves
identity iff all three hold:

```
protocol_id(a) = protocol_id(b)
state_root(a)  = state_root(b)
rights(a)      ⊆ rights(b)
```

The third condition is one-directional on purpose: a transition may *add* a right
(for example a new recovery path) but may never remove one. Removal requires an explicit
C-10 amendment and a new `protocol_id`.

## 3. Continuity certificate

Every published state transition carries:

```
cert = sha256("cert:" || canonical({
    protocol_id, genesis_id, from_substrate, to_substrate,
    source_root, target_root, height, rights_preserved,
    rights_identical, history_reproduced, new_authority:false }))
```

The certificate is a claim, not a proof: it says "these two roots were computed and they
matched". Anyone can recompute it from the published log, which is what makes it
checkable. Certificates are chained: `cert_n` includes `cert_{n-1}` in its history hash.

## 4. Identity of a user vs. identity of the network

Three things are kept separate (S-09):

| Object | Identifier | Survives |
| --- | --- | --- |
| Protocol | `protocol_id` | every upgrade that preserves C-1…C-9 |
| Account | `cn1…` address derived from a public key | key rotation only with an explicit delegation |
| Asset | balance entry under an address | substrate migration, implementation change |

Losing a device MUST NOT by itself constitute a transfer of the asset. Recovery is a
multi-path process (S-09 §4), never a central "restore my account" button.

## 5. Attack surface

- **Digest substitution.** A fork publishes the same version string with different
  constants. Mitigation: `verify` recomputes `protocol_id` and rejects mismatches; the
  version string is decorative, the digest is not.
- **Silent parameter drift.** An implementation hard-codes 3/4 quorum instead of 2/3+1.
  Mitigation: quorum arithmetic is normative and tested (`test_supply_…`,
  `test_network_partition`), and `protocol_id` covers the numbers.
- **History rewrite.** An operator ships a "cleaned" chain. Mitigation: append-only hash
  links and root replay (S-01 §5); the clean chain simply fails `verify`.
- **Identity squatting.** A fork claims continuity without a certificate. Mitigation:
  continuity certificates must be reproducible from the public log, and a claim without
  a verifiable certificate is not a claim but marketing.

## 6. Non-claims

- Identity preservation does not imply availability, adoption, or legitimacy.
- A valid `protocol_id` does not make an implementation correct; it only makes it the
  same *rules*.
- Two networks with the same `protocol_id` are not automatically one network. They are
  two networks with the same rules; merging them requires CSTP, not a name.
