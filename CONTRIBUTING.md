# Contributing

## The one rule

An unproven change can be discussed, tested, documented, and published as an external
extension. It cannot enter the kernel. That is the whole design.

## Ways to contribute

- **Specification review.** Find a sentence that cannot be tested, or a test that cannot
  fail. Both are bugs.
- **Independent implementation.** A second implementation in another language is the most
  valuable artefact this project can receive; S-04 requires two independent verifiers.
- **Benchmarks.** A benchmark that breaks a claim is worth more than one that confirms it.
- **Documentation.** Especially: places where the docs claim more than the code does.
- **Translations.** The protocol text is English; guides should not be.

## Change packages

Core changes go through Proof-Gated Evolution (`specs/04-proof-gated-evolution.md`). A
package needs:

1. `change_id` — hash of the package body;
2. `claims` — every one of I1…I9, with evidence;
3. `proof` — two independent verifiers, transcripts published;
4. `compatibility` — a replay over historical state roots;
5. `authority` — `grants_new_authority: false`.

Run `causal change --package your.json --chain chain.json` before opening a pull request.

## Code

- Python 3.10+, standard library only for the reference build.
- The kernel stays pure: no I/O, no clock, no randomness, no global state.
- Every normative behaviour needs a test whose name appears in the Constitution appendix.
- Keep lines under 100 characters; keep functions small enough to read on a phone.
- Do not add a dependency to the reference package. If you need one, it belongs in a
  separate tool.

## Tests

```bash
cd reference
python3 -m pytest -q
causal bench --out /tmp/reports
```

A pull request that changes behaviour without a test is incomplete. A pull request that
adds a claim without a benchmark is rejected.

## Writing style

- State the claim, then the limit of the claim.
- No superlatives. "Immortal", "unhackable", "guaranteed", "trustless" are banned words.
- Numbers come from `specs/00-constants.md`; never restate them from memory.
- Say "not implemented" when it is not implemented.

## Commits

Conventional-ish prefixes: `spec:`, `kernel:`, `test:`, `docs:`, `site:`, `fix:`.
One logical change per commit. Sign-off (`git commit -s`) is appreciated.

## Licence

By contributing you agree that your contribution is licensed under the MIT licence in
`LICENSE`.
