# T8 — Long-term compatibility

**Status:** pass

## Attack model

A newer implementation replays an old log, and an old implementation meets an unknown event type.

## Assumptions

- unknown event kinds are refused, never guessed
- old logs must replay bit-for-bit

## Results

```json
{
  "reload_roots_identical": true,
  "state_root_stable": true,
  "unknown_kind_refused": true
}
```

## Evidence

```json
{
  "events": 6,
  "root": "c11d6083bc78d0986f6bc261d1dafbde335a15d7cbdd6e0a107a7e58832ca011"
}
```

## Limits

- does not prove that future changes preserve invariants; the proof gate does that

## Failures discovered

- none

## Proposed fixes

- version every event kind
- refuse unknown kinds instead of skipping them
