# Explicit V4/V5 alterations

These operations intentionally permit meaning changes. They are separate from
`paraphrase`, and do not claim meaning equivalence or covert-signal removal.
All runtime processing is local symbolic code and bundled dictionary data;
there are no LLM, embedding, network, or model calls.

## V4: lexical relations

```python
from symbolnlp import lexical_targets, lexical_candidates, alter_lexical
lexical_targets('Is it hot?')  # spans, possible senses, and verb analyses
lexical_candidates('hot', 'antonym', pos='a')  # sense-labeled choices
alter_lexical('Is it hot?', target='hot', relation='antonym', pos='a',
              sense_id='oewn-hot__3.00.01..', replacement='cold')
# text: Is it cold?
```

Relations: `synonym` (same synset), `antonym` (direct lexical antonym),
`sibling` (different synset sharing a direct hypernym). The bundled resource
covers all lexical entries/POS in Open English WordNet 2025. Not every sense
has every relation. POS codes follow OEWN (`n`, `v`, `a`, `s`, `r`).

The caller chooses a sense when ambiguous. `replacement` optionally chooses a
specific related lemma; otherwise candidates are sampled with OS randomness
(or reproducibly with `seed`). Repeated targets require a zero-based
`occurrence`. Source spans and relation evidence are reported. Other input text
is retained verbatim. Verb inflection requires `pos='v'` and, when ambiguous,
a Penn `tag`; sourced principal parts preserve that tag. Unverified morphology
is blocked. Nonverb substitutions require lemma forms; inflected nouns and
comparative adjectives are not automatically analyzed. Case handling supports
lowercase, uppercase, and initial capitalization.

Dictionary relations do not establish contextual fit. Antonyms and siblings
usually change meaning; even synonyms can differ in register or construction.
The result explicitly leaves contextual fit for caller review. No statistical
WSD or semantic plausibility score is fabricated.

## V5: explicit syntax operations

```python
from symbolnlp import alter_syntax
alter_syntax('Dogs chase cats.', operation='negation', value='insert')
# Dogs do not chase cats.
alter_syntax('Dogs chase cats.', operation='voice', value='passive')
# Cats are chased by dogs.
```

| Operation | Values / arguments |
|---|---|
| `negation` | `insert`, `remove`, `toggle` (default) |
| `number` | `singular`, `plural`; entity `role` defaults to `agent` |
| `voice` | `active`, `passive`; supported explicit transitive roles |
| `tense` | `present`, `past`, `future`; unresolved modals rejected |
| `person` | `i`, `you`, `he`, `she`, `it`, `we`, `they`; selected entity role |
| `order` | `value='swap_roles'`, or `permutation=[1,0]` for two propositions |

`sentence` is a zero-based proposition index. Person uses pronoun lemmas so
number, grammatical person and case are explicit; renderer supplies agreement
and object case. Number updates determiners and explicit quantities (1 or 2)
and uses the existing bounded noun morphology. Ambiguous they-to-singular and
you number changes require explicit person selection. Role swaps intentionally
exchange agent and patient, rather than incorrectly labeling arbitrary word
permutations as grammatical. Proposition permutations may change discourse.

Syntax requires the existing bounded parser (one to three sentences), not
arbitrary English. Rendering can normalize punctuation and noun phrases.
Unsupported constructions, missing roles and unresolved senses return
`status='unsupported', text=None`; lexical ambiguity returns `ambiguous`.
No fallback invents an analysis. Syntax does not yet handle arbitrary embedded
clauses or freely inflected irregular nouns. The earlier five rejected sample
sentences are not made parseable by this interface alone.

## CLI

Pass keyword arguments as a JSON object on stdin:

```sh
printf '%s' '{"text":"Dogs chase cats.","operation":"tense","value":"past"}' | python3 -m symbolnlp alter syntax
printf '%s' '{"lemma":"dog","relation":"sibling","pos":"n"}' | python3 -m symbolnlp alter candidates
printf '%s' '{"text":"Dogs chase cats."}' | python3 -m symbolnlp alter targets
```

`alter lexical` accepts the `alter_lexical` arguments. Unsuccessful alterations
exit with status 2 and return a structured diagnostic. Candidate discovery
never silently chooses a sense.

## Resource provenance

`scripts/build_mutation_lexicon.py` extracts lemmas, lexical senses, direct
antonyms, synsets, definitions and direct hypernyms from the same downloaded
OEWN 2025 source used by the verb builder. Runtime needs only stdlib. Data are
CC BY 4.0; see `symbolnlp/data/DATA-NOTICE.md`. This extends lexical lookup, not
unrestricted grammatical coverage.
