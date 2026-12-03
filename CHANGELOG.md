# Changelog

All notable changes are recorded here. Format follows Keep a Changelog; versions follow
the protocol's `protocol_id` discipline rather than semver alone: any change to a normative
constant yields a new `protocol_id`.

## [1.0.0] — 2026-12-03

### Added
- Multi-page documentation site: portal plus a 26-document library generated from the
  repository Markdown, offline search, sitemap, 404, GitHub Pages deployment.
- Constitutional text C-0 … C-10 with predicates, tests, and non-claims.
- Normative specifications S-00 … S-13.
- Whitepaper: *A Substrate-Agnostic, Self-Replicating Causal Lattice*.
- Reference implementation: pure causal kernel, invariant checker, proof gate, CSTP
  simulator, independence index, eight survival benchmarks, CLI.
- 34 conformance tests, all passing.
- Static website with no external requests.
- User, operator, developer, glossary, and FAQ documentation.

### Known gaps
- No P2P transport, consensus daemon, persistence layer, RPC, or wallet GUI.
- No post-quantum signature; HMAC demonstrator only, clearly labelled.
- No machine-checked proofs (Lean/TLA+ port is Phase 1).
- No external audit, no deployment, no mainnet.
