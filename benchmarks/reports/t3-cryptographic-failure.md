# T3 — Cryptographic failure

**Status:** pass

## Attack model

Assume the hash function is broken or deprecated and swap it without losing state or tokens.

## Assumptions

- hashes appear only as opaque commitments over canonical bytes
- algorithm choice sits behind the canonical.hash_bytes adapter
- domain tags prevent cross-type collisions

## Results

```json
{
  "alternative_is_deterministic": true,
  "sha256_root": "bdc97f9fce012009681a028889421511325106bd46939f6f8ce6cb428a71c53a",
  "sha512_root_same_state": "fe86fa5361954a73fd5002ef233a0213d13461ba17032de6bb677b6cb62f9aee",
  "state_semantics_changed": false
}
```

## Evidence

```json
{
  "sha256": "bdc97f9fce012009681a028889421511325106bd46939f6f8ce6cb428a71c53a",
  "sha512": "fe86fa5361954a73fd5002ef233a0213d13461ba17032de6bb677b6cb62f9aee"
}
```

## Limits

- a live network must re-sign history under the new algorithm; the test only proves semantics survive
- post-quantum signature migration is specified in S-06, not implemented in v1.0

## Failures discovered

- none

## Proposed fixes

- bind algorithm id into every signature envelope
- CSTP certificate records the algorithm set
