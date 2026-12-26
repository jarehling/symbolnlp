# Cooperative-human construction additions

This update adds 15 bounded rewrite families and extends existing country-alias and spatial-proximity families. Together with the previous 145, there are 160 registered families, plus two supporting mechanisms.

List these additions with `python -m symbolnlp rewrite-cooperative-rules`.

| ID | Construction |
|---|---|
| `locative_find` | Generic locative find-question passive |
| `nearest_approach` | Physical nearest-approach vocabulary |
| `thermal_superlative` | Literal temperature superlative vocabulary |
| `conditional_location` | Possessive location-query realization |
| `copular_location` | Copular locative wh-preposition stranding |
| `border_relation` | Geographical shared-border realization |
| `historical_home` | Historical civilization-location realization |
| `naming_request` | Taxonomic naming-request realization |
| `taxonomic_membership` | Taxonomic membership predicate |
| `taxonomic_preposition` | Taxonomic wh-preposition stranding |
| `taxonomic_fronting` | In-situ taxonomic question fronting |
| `taxonomic_relative` | Embedded taxonomic relative stranding |
| `legal_attorney` | Legal defense-lawyer vocabulary |
| `embedded_request` | Embedded identification-request verb |
| `locative_passive_fronting` | In-situ passive location-question fronting |

## Defect fixes

- Embedded interrogatives no longer receive declarative `that` insertion.
- Both token-level and finite-verb synonym generation share lexical-frame safeguards. Intransitive cook/prepare, letter-prefix start/commence, imperative indicate/suggest, and similar/alike-to are blocked in the faulty frames.
- Participle expansion checks morphological compatibility, avoids the listed stative progressives, and withholds expansion when a coordinated antecedent makes agreement ambiguous.
- Adjacent copied tokens retain source spacing, including the opening single quote in the letter clue.

## Reproduce the evaluation

```sh
.venv/bin/python scripts/rewrite_lines.py \
  ../cyberspy/data/cooperative-human/prompts_cooperative_human.txt \
  --prompt-tsv --output outputs/cooperative_human_updated \
  --seed 0 --max-attempts 100 --candidates 5 --information-requests
```

The TSV option validates nonempty prompt fields and tab separators, then discards every keyword column before rewriting or writing results. It never uses keywords to select vocabulary or transformations.

The run changes all 50 prompts, compared with 29 in the baseline; all 21 formerly unchanged prompts now have alternatives. Seven selected outputs use multiple operations, compared with 11 before removing faulty alternatives. The eight observed defects have exhaustive-path regression fixtures for the tested configuration. There are 73 new regression cases, including independently worded positive examples and near misses.

[Before/after review](../outputs/cooperative_human_updated/comparison.md) · [Full candidate logs](../outputs/cooperative_human_updated/review.txt) · [Summary](../outputs/cooperative_human_updated/summary.json)

These are coverage and mechanical checks. No independent semantic-equivalence assessment was performed. Rules use bounded nominal slots, explicit taxonomic ranks, registered country aliases and a small ancient-civilization list. They do not provide unrestricted word-sense disambiguation. Embedded request variation remains opt-in through the information-request setting.
