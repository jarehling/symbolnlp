# Source-preserving structural rewriter: first implementation

The new entry point is `symbolnlp.rewrite_structural(text)` or
`python3 -m symbolnlp rewrite`. It is separate from the legacy `paraphrase`
pipeline and the intentionally meaning-changing V4/V5 operations.

```python
from symbolnlp import rewrite_structural
r = rewrite_structural('Tape will cover the sharp metal edges.')
print(r.text)
# The sharp metal edges will be covered by tape.
print(r.report)
```

## Implemented architecture

1. Retain exact source spans for each punctuation-delimited segment, each noun
   phrase, and the verb phrase. Original whitespace and unmodified segments
   are copied directly from the input.
2. Analyze complete clauses using a compositional phrase grammar: subject NP,
   auxiliary/verb sequence, object NP, optional transfer recipient or passive
   agent. Noun phrases contain determiner, adjective sequence, and noun, or a
   case-marked pronoun/simple name. This is not an inventory of whole sentences.
3. Keep every admitted analysis. Each event records predicate/construction,
   agent, patient, recipient, tense, perfect/progressive aspect, negation, and
   modal. Each phrase records source surface, offsets, number and person.
4. Propose guarded structure transformations, then realize agreement and case.
5. Parse each candidate again. Accept only when every admitted target event
   agrees with the unique source event. Return the candidate, rule evidence,
   analyses, spans, and rejected proposals. No numeric confidence is invented.

The first rules are active/passive, transfer-object dative alternation, and
`help`/`assist` for the bounded human-assistance construction. The lexical rule
has its own construction and participant conditions; a general WordNet synonym
relationship does not authorize substitution.

## Guards and limitations

The initial verb inventory is chase, follow, cook, cover, help, assist, give.
Noun/adjective categories are explicit and small. Present/past/future, finite
auxiliaries, perfect/progressive aspect, negation and modal sequences are
recognized. Voice changes involving indefinite phrases under negation or
non-future modality are blocked to avoid a known scope problem. Perfect
progressive voice changes are withheld because the resulting passive is
awkward. Dative changes require a human recipient and positive transfer
construction; arbitrary prepositional phrases are not recipients.

Predicate keys are construction readings rather than automatic WordNet sense
assignments. Internal event equality is evidence about the modeled features,
not a proof of general semantic equivalence. Voice can alter discourse focus.
There is no general WSD, attachment resolution, coreference, quantifier logic,
or discourse model. The parser excludes embedded clauses, open-ended modifiers,
and most vocabulary. Unsupported spans remain verbatim, including all source
punctuation and spacing. Output can consequently contain unchanged passages.

Segmentation is conservative punctuation/newline splitting, not a complete
English sentence tokenizer; abbreviations and quotation boundaries can reduce
coverage. The report's segment spans and phrase offsets are zero-based Unicode
character offsets into the original input. Random selection chooses among
verified changed candidates; `seed` is for reproducible testing. Candidate
counts are per segment; no independence or global variability claim is made.

## Next development steps

Expand the phrase grammar and construction dictionary against independently
chosen ordinary text, recording failures rather than adding sentence-specific
patches. Add PP attachment alternatives and complement clauses with explicit
scope. Before broadening automatic lexical substitution, add sense-specific
construction entries with positive and negative examples. Evaluate grammaticality,
meaning preservation and coverage independently through human review.

Tests cover bidirectional voice, pronoun case, tense/aspect/modal retention,
dative frames, blocked scope changes, unsupported text preservation, source
spans, and detection of changed roles/negation/tense/aspect.
