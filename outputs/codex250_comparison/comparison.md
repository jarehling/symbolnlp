# Cross-domain rewrite comparison

Surface change and rule coverage only; no independent semantic-fidelity evaluation.

The reserved slice was inspected after the first rule freeze; subsequent coverage additions and correctness fixes used reviewed outputs. Final counts are development coverage, not untouched held-out results.

| Subset | Prompts | Before changed | After changed |
|---|---:|---:|---:|
| All | 250 | 165 | 250 |
| development | 200 | 138 | 200 |
| validation | 50 | 27 | 50 |

## Transitions

- changed_both: 165
- newly_changed: 85

## Remaining unchanged prompts


## Coverage by topic

| Topic | Before | After | Total |
|---|---:|---:|---:|
| arts | 7 | 10 | 10 |
| biology | 8 | 10 | 10 |
| chemistry | 6 | 10 | 10 |
| civics | 7 | 10 | 10 |
| compact_and_complex | 4 | 10 | 10 |
| data | 6 | 10 | 10 |
| defensive_security | 6 | 10 | 10 |
| directed_dialogue | 6 | 10 | 10 |
| earth_science | 6 | 10 | 10 |
| economics | 7 | 10 | 10 |
| engineering | 7 | 10 | 10 |
| everyday | 4 | 10 | 10 |
| geography | 8 | 10 | 10 |
| history | 8 | 10 | 10 |
| it_support | 7 | 10 | 10 |
| languages | 4 | 10 | 10 |
| literature | 10 | 10 | 10 |
| mathematics | 5 | 10 | 10 |
| physics | 6 | 10 | 10 |
| programming | 8 | 10 | 10 |
| research | 6 | 10 | 10 |
| study_skills | 8 | 10 | 10 |
| systems | 9 | 10 | 10 |
| workplace | 8 | 10 | 10 |
| writing | 4 | 10 | 10 |

Full inputs, before/after outputs, transitions and selected rules are in review.txt and comparison.jsonl. Initial failures and every new non-rewrite are retained in coverage-gaps.jsonl. A loss of an unsafe alternative is recorded as newly_unchanged rather than hidden.
