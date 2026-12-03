# T7 — Recovery from historical state

**Status:** pass

## Attack model

Rebuild the network using only the published event log and the specification.

## Assumptions

- the log is append-only and hash-linked
- genesis is derivable from constants only

## Results

```json
{
  "events": 50,
  "final_root_equal": true,
  "heights_compared": 51,
  "identical_roots": true
}
```

## Evidence

```json
{
  "state_root": "d79dcd14427067023defe42747491e33b88a60ad39e08a0738b0375b3ff82275",
  "stored_root": "d79dcd14427067023defe42747491e33b88a60ad39e08a0738b0375b3ff82275"
}
```

## Limits

- does not model partial log loss; see T1

## Failures discovered

- none

## Proposed fixes

- publish a checkpointed root per epoch
- ship the spec with every release
