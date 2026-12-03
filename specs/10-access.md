# S-10 — Universal Access (Normative)

Status: Normative. Implements the inclusivity priority of the founding brief.

---

## 1. What inclusivity has to mean

Not "anyone may create a wallet". That is table stakes. It means: the network does not
require a powerful device, a stable connection, a single provider, fluency in English, or
knowledge of blockchain internals in order to hold, verify, or move value.

## 2. Five access levels

| Level | Who | Needs | Does not need |
| --- | --- | --- | --- |
| Basic | holder | phone, 2G, ~50 MB storage | understanding gas, DAGs, or graphs |
| Standard | app user | contracts, apps | running a node |
| Advanced | heavy user | storage, compute | operating infrastructure |
| Infrastructure | operator | server, stable link | protocol expertise |
| Substrate | researcher | alternative medium | permission of the core team |

A user at Basic level must be able to: hold, send, receive, verify their own balance, and
recover from a lost device. Anything above that is optional.

## 3. Interface requirements

- **Small screens.** One screen, one action, no hover-only affordances. Numeric entry
  uses an integer-safe parser; decimals are display sugar, atoms are the truth.
- **Low bandwidth.** State proofs, not full history, for light clients.
- **Intermittent connectivity.** Queue locally, reconcile on reconnect, never show
  "confirmed" before finality.
- **Multiple languages.** Right-to-left layouts are a requirement, not a plugin.
- **Assistive technology.** Semantic elements, keyboard access, text alternatives.
- **No silent upgrade.** Every confirmation shows the amount, the fee, and the recipient
  in full. Truncated addresses are a category of loss.

## 4. Accessibility is a security property

An interface that hides the fee is a fee attack. One that truncates an address is a
phishing channel. One that says "done" before finality is a lie that costs money. Usability
work here is not cosmetic; it is the human-facing part of the threat model.

## 5. Inclusivity without identity capture

Universal access must never be implemented as "verify your identity to participate". The
protocol needs no personal data to verify state (C-8, S-09 §3). Access tiers are about
resources and interfaces, not about who the person is.

## 6. v1.0 scope

The reference build is a CLI, and a CLI is a developer tool. It does not satisfy §2 by
itself. What v1.0 delivers is:

- a stable, scriptable contract (`S-13`) that a wallet can be built against;
- canonical JSON so that a small client can compute the same roots;
- error codes that are safe to display verbatim;
- an explicit list of what is missing: no GUI wallet, no light client, no mobile app,
  no localisation. Those are Phase 2–6 deliverables and are named as gaps, not shipped
  as claims.
