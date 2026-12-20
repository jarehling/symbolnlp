# 10,000 frequency-ranked verb entries

## Scope and ranking

The resource contains 10,000 eligible Open English WordNet 2025 verb lemmas,
including phrasal verbs, ranked by wordfreq 3.1.1 Zipf frequency of the lemma.
Alphabetical order resolves frequency ties. This is a reproducible frequency
proxy, not a claim about POS-specific verb-token counts in a defined corpus.
Homographs include nonverb uses, and multiword frequencies are estimates. The
ranking universe and hashes are recorded in the packaged manifest.

The table provides base, third-person singular, past, past participle, present
participle, variants, morphology provenance, and all source senses/definitions. Additional AGID dictionary coverage is supplied by
pyInflect 0.5.1.
The Excel workbook has 10,000 lemma rows and 23,052 sense rows. Data licenses and
attribution accompany the resource and appear in the workbook and CSV.

## Runtime APIs

```python
from symbolnlp import lookup_verb, analyze_verb_form, inflect_verb

entry = lookup_verb("write")          # principal parts + every sourced sense
assert inflect_verb("write", "VBD") == ("wrote",)
analyses = analyze_verb_form("saw")   # see + saw, multiple possible tags
```

No build packages, model downloads, network calls, or LLMs are required at
runtime. The compressed resource is bundled as package data. All 10,000 entries
support lexical lookup and form analysis; 362 uncertain paradigms (68 regular-rule entries and 294 ambiguous-head entries) require
explicit `allow_unverified=True` for morphological realization. Dictionary-head
and compound-head forms are compositions, not whole-phrase attestations.

Some inflection variants depend on the sense. Lie/lied and lie/lay/lain, and
hang/hung vs hanged, have explicit source-gloss-conditioned bindings. Other
variant lists remain lemma-wide; they are not automatically claimed to be valid
for every sense. The table's notes and provenance make this distinction visible.

```sh
python3 -m symbolnlp verb write
python3 -m symbolnlp inflect write VBN
python3 -m symbolnlp verb-manifest
```

## All source frame types

`frame_slots(sense_id, frame_id)` exposes the required arguments for any of the
39 sourced subcategorization patterns. `realize_verb_frame` renders an explicitly
selected sense and frame from those arguments, with present/past/future, polarity,
agreement and supported modal features. Progressive source frames are preserved.

```python
from symbolnlp import lookup_verb, realize_verb_frame
entry = lookup_verb("amputate")
sense = entry["senses"][0]  # in this example the resource has one sense
text = realize_verb_frame(sense["id"], "vtai",
                          {"subject": "Alice", "object": "the leg"}, tense="past")
assert text == "Alice amputated the leg."
```

The API checks frame membership and exact slot keys, refuses unsupported forms,
and prevents extra sentence terminators in arguments. Arguments are literal NP
or complement strings, not independently validated compositional meanings.
WordNet's somebody/something labels are retained in metadata; noun animacy and
selectional restrictions are not inferred. Source frames themselves may be broad
or imperfect for a given phrasal expression. Explicit realization is not proof
that an arbitrary filled sentence is semantically plausible.

Twenty-one selected entries have no source frame. They still have forms and
senses, but no frame is invented for them. Lookup and inflection remain available.

## Decoding and pipeline integration

The existing parser first tries its curated grammar, then a data-driven lexical
frame decoder for a bounded set of finite declarative patterns. The fallback can
recognize new single- and multiword verbs, but **does not choose the first sense**.
If several senses or tenses survive, it fails with an ambiguity diagnostic. Use
`parse(text, sense_resolver=...)` or `decode_verb_frame(text, sense_resolver=...)`
with a trusted contextual resolver returning one of the candidate sense IDs.
An invalid resolver choice does not silently fall back to another sense.

New propositions carry real OEWN lexical sense IDs, `external_frame`,
`external_slots`, and `external_subject_number`. The existing parser/renderer,
JSON round trip, structural fidelity comparison, and paraphrasing pipeline all
recognize these fields. Legacy curated IDs remain local; no false WordNet
crosswalk has been assigned to them.

Automatic decoding currently handles simple intransitives, transitives and
selected fixed-preposition frames. It uses bounded noun phrases, preserves literal
argument text, and does not infer arbitrary clauses, auxiliaries, interrogatives,
particles separated from a verb, scope, or discourse structure from the dictionary.
Explicit frame realization has broader coverage than automatic sentence parsing.

The original biographical example has a bounded contextual construction:

```text
Virginia Woolf died of a cerebral hemorrhage on 2 March 1941 at the age of 56.
```

Here `die` resolves to the physical-death synset using the explicit cause-of-death
construction; the date is calendar-validated and normalized, and age/cause are
preserved. This is representation of the supplied claim, not factual verification
of its historical accuracy. Its current paraphrase space has one rendering.

## Limits and verification

Having a verb in a lexicon is not universal English grammar coverage. Unknown
frames, senses, ambiguous surface forms, and uncertain morphology must remain
visible. No automatic synonym resampling is introduced across all OEWN senses;
that would require the source/reverse WSD, collocation, and entailment gates.

Tests traverse all 10,000 entries and principal parts, realize a sourced frame
where one exists, exercise all 39 source frame types, verify hashes and unique
sense IDs, check irregulars/ambiguity/unverified-form blocks, and round-trip the
original biographical sentence. Runtime resources and table intermediates can be
rebuilt with `scripts/build_verb_lexicon.py`; the Excel builder is
`scripts/build_verb_workbook.mjs` and uses the bundled artifact-tool runtime.
