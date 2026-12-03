# T5 — Substrate migration

**Status:** pass

## Attack model

Move the execution environment to a different substrate model and check identity, state and rights.

## Assumptions

- target substrate can represent the state and execute the transition

## Results

```json
{
  "admissible": true,
  "new_authority": false,
  "rights_preserved": true,
  "roots_equal": true
}
```

## Evidence

```json
{
  "certificate_id": "166138d38e2748ca28687a6e6369dbb88c706cf08c7d26e16ba7e1245034e895",
  "source": "e671485fb5670b1e5774bccded74da8544fa7737ab7396a68b6c073c512bac2a",
  "target": "e671485fb5670b1e5774bccded74da8544fa7737ab7396a68b6c073c512bac2a"
}
```

## Limits

- models the substrate as a pure function, not as real optical hardware

## Failures discovered

- none

## Proposed fixes

- issuance stops if the target cannot attest time
- source substrate stays live
