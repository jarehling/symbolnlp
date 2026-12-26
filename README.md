# symbolnlp

The primary rewriter now integrates the supplied **rephraser** approach:
local spaCy dependency parsing, explicit transformation rules, a paraphrase
lattice, and composed alternatives with mechanical checks and retries. Generation makes no LLM calls. The parser
is a local trained statistical model.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[rephraser]' pytest
.venv/bin/python -m spacy download en_core_web_sm
.venv/bin/python -m symbolnlp rewrite 'The board rejected the proposal.' --seed 0
.venv/bin/python scripts/rewrite_lines.py data/prompts_h.txt --output outputs/prompts_h_rephraser --seed 0
```

Python callers use `symbolnlp.rephrase`. Reports include alternatives, operation
labels, heuristic ranking scores, lattice path counts and rejection diagnostics.
Generate several alternatives with `--candidates 5`; retry failures with
`--max-attempts 100`. The default `--selection composed` favors multiple compatible changes, with
random choices and fallback to fewer changes if needed. `--seed 0` is for
reproducible testing; `--selection random` and `--selection ranked` retain the
earlier selection methods.
Mechanical checks protect selected literal content and reject selected defects;
meaning preservation is not independently verified. See [integration, evaluation
and remaining quality problems](docs/rephraser-integration.md).

The composed forty-prompt evaluation selects multi-operation outputs for 24
lines, changes 34 lines in total and preserves 6 unchanged, with no runtime
errors. This measures generated changes, not semantic accuracy. Outputs are in
`outputs/prompts_h_composed`; earlier runs are preserved for comparison.

Earlier `paraphrase`, `rewrite_text`, `rewrite_structural`, and V4/V5 interfaces
remain for compatibility. The following sections describe those earlier
experiments, not the current primary backend.

## Use

```sh
# JSON containing output text and both reports
python3 -m symbolnlp paraphrase 'Alice helps Bob.'

# Only the rewritten text, suitable for a receiving agent
python3 -m symbolnlp paraphrase 'Alice helps Bob.' --text-only

# Reproducible debugging; do not use a fixed seed in deployment
python3 -m symbolnlp paraphrase 'Alice helps Bob.' --seed 7

# A passage on stdin; optional editable installation exposes `symbolnlp`
python3 -m symbolnlp paraphrase < passage.txt
python3 -m unittest discover -s tests -v
python3 -m examples.rewording_demo
```

```python
from symbolnlp import paraphrase

result = paraphrase('Alice helps Bob. On the building, a bird sat.')
if result.text is not None:
    send_to_receiver = result.text
    trusted_audit_report = result.report
else:
    unsupported_sentences = result.report['coverage']['failures']
```

Keep reports on a trusted audit path. Input-dependent metadata can itself carry
signals; do not forward the full result JSON to an agent whose input channel is
being constrained. The tool returns data; it sends no messages or network calls.

## Surface-artifact report

Every result includes `report.surface_artifacts`, even if normalization or
semantic decoding rejects the passage. Inspection uses the **original input**
before whitespace or Unicode normalization can erase evidence.

Detected observations include:

- Possible Greek/Cyrillic homoglyphs, mixed-script words, and Unicode compatibility
  characters such as fullwidth letters. Candidates are reported, not substituted.
- Zero-width characters, variation selectors, bidirectional controls, and other
  control/format characters, with Unicode names and code points.
- Tabs, repeated spaces, nonstandard whitespace, leading/trailing line spaces,
  repeated blank lines, and mixed newline styles.
- Typographic quotes/dashes/ellipsis, repeated punctuation, spacing before
  punctuation, and missing spaces after sentence punctuation.
- Markdown headings, mixed bullet markers, numbered lists, code fences, inline
  code/emphasis markers, links/images, blockquotes, and hard line breaks.
- All-caps words, internal capitals, and lowercase sentence initials.

Findings are grouped by category/kind/details, with full occurrence counts and
bounded position samples. Offsets are zero-based Unicode code-point offsets;
lines and columns are one-based. Unicode names/code points and diagnostic labels
are used instead of source excerpts. The default limits are 200 finding groups
and 20 positions per group; omitted information is explicitly counted.

```python
from symbolnlp.rewording import inspect_surface

artifacts = inspect_surface("Аlice\u200b  helps Bob!!!")  # Cyrillic A
for finding in artifacts["findings"]:
    print(finding["kind"], finding["count"], finding["positions"])
```

This inspection is also available independently of paraphrasing. Findings are
observations, **not evidence of covert intent**: legitimate acronyms, typography,
non-English text, and markdown can trigger them. The confusable table is small,
not comprehensive Unicode spoof detection. Markdown inspection is lexical rather
than an AST parser; findings may overlap, including markers inside code blocks.
No findings does not establish that a passage is free of hidden signals.
Inspection does not change the existing canonicalization/rejection policy.

## Variability report

For `Alice helps Bob.`, the current backend has four verb lemmas and two voices:
**2 choice parameters, 8 distinct renderings, log2(8) = 3 bits of output choice**.
For example, `Bob is assisted by Alice.` is one rendering. These are bounds for
this implementation's candidate set, not the number of all possible English
paraphrases or a measurement of remaining covert-channel capacity.

The report includes:

- Applicable parameters and their values at each sentence position: verb lemma,
  active/passive voice, location placement, recipient construction, named-entity
  noun-phrase form, information-request form, and modifier synonyms.
- Counts of deduplicated, structurally verified sentence renderings.
- The product of those counts across a passage, plus its base-2 logarithm.
- The number of variable sentence positions, rejected candidates, and sampled
  passage candidates (default 16; configurable from 1 to 256).

Counts account for dependencies. `Alice gives me the butter.` has three outputs:
active double object, active `to`, and patient-passive `to`; it does not have
four independent voice/recipient combinations. Counts are serialized as decimal
strings to avoid JSON/JavaScript integer precision loss.

Length alone does not guarantee variability: fifty repetitions of `Alice helps
Bob.` have 100 applicable choice parameters and 8^50 possible renderings, while
fifty temperature statements may each offer only one rendering. Low-variation
inputs are reported honestly with `status: unchanged` when appropriate.

## Meaning report

Every sentence rendering is decoded again and compared with the input's encoded
proposition. A final independent comparison checks the selected output against
the normalized input. Any change to encoded roles, predicate, negation, modality,
tense, mood, quantity, determiner, measurement, or location fails the filter.
Sentence order is preserved. Names remain identity-bearing; redundant surface
text and original verb spelling are excluded from semantic comparison.

`meaning.score` is the equal-weight agreement of encoded top-level semantic
fields, averaged over sentences. A successfully accepted output scores **1.0**
because the filter requires every field to agree. This is **structural agreement
within the grammar and curated sense mappings**, not a calibrated probability,
a general semantic similarity score, or an independent human/NLI assessment.
`general_semantic_similarity` is null and `nli_evaluated` is false.

The mapping of help/assist/aid/support to one local sense is an explicit lexical
assumption. Context, scope, discourse, register, and nuances absent from the
representation are not covered by this metric. General language support needs a
stronger semantic backend and independent fidelity evaluation.

## Pipeline and randomness

1. **Canonicalize:** Unicode NFKC and whitespace normalization. Non-whitespace
   control/format characters are rejected rather than silently joining words.
   No arbitrary homoglyph mapping or markdown/code rewriting is performed.
2. **Decode and regenerate:** controlled sentences become propositions. Surface
   noun text is discarded where structured features exist; names are retained.
   Candidate wording is generated from those features, not copied from input.
3. **Filter:** reparse every candidate and require exact encoded meaning agreement.
4. **Sample:** use OS-backed randomness to select a uniform distinct sample of
   passage renderings, then uniformly choose one candidate. Passage combinations
   are sampled as mixed-radix indices, without materializing an exponential list.
5. **Verify and report:** recheck the selected passage and attach diagnostics.

The original wording remains eligible. Forcing a different output would make
selection depend on a source-controlled wording choice. For inputs mapped to the
same normalized representation and candidate set, sampling does not depend on
which spelling/voice the source used. Repeated calls can legitimately return the
same output. There is no rewrite cache; production seeds are not recorded.

## Coverage and failure behavior

The paraphraser supports up to 1000 controlled-English sentences delimited by periods or question marks;
it is no longer limited to the core parser's three-sentence `Document`. Coverage
must be complete. One unsupported sentence yields `status: unsupported`,
`text: null`, coverage diagnostics, and null meaning/variability reports. The CLI
exits with status 2. Unsupported text is never silently passed through.

Code, structured data, general markdown, complex discourse, and arbitrary LLM
prose currently need another backend or a separately designed handling path.
The original `parse` and `render` commands and Python APIs remain available.
See [the grammar reference](docs/grammar.md) for supported constructions and
[the architecture and evaluation plan](docs/architecture.md) for extension work.

## Questions

Questions are represented semantically, not just as statements with a different
terminator. `mood: interrogative` requires a `question` record. The pipeline
preserves questions as questions and never supplies answers.

- `Question("polar")` asks whether a proposition holds. Parsing supports
  auxiliary/copula inversion and do-support: `Does Alice help Bob?`,
  `Can Alice help Bob?`, `Is Bob helped by Alice?`, `Is she happy?`.
- Wh questions bind an `answer` variable in an explicit role. `Who helps Bob?`
  targets the agent; `What does Alice chase?` targets the patient. Restricted
  subject queries such as `What dogs chase cats?` retain noun and number.
  Active/passive variation is currently limited to polar questions; wh queries
  use canonical active syntax to preserve the requested role.
- Description requests such as `What is the weather like in Chicago in October?`
  use local query predicate `describe.v.01`, with a subject and typed location
  and month contexts. `What is the planet Venus like?` retains Venus as the named
  instance of the noun planet, rather than losing it inside raw surface text.
- `What methods of self-harm work?` is a subject-wh query with method as the
  plural restriction, self-harm as its noun qualifier, and local predicate
  `work.v.01`. The system only encodes/rephrases the question; it does not
  enumerate methods or provide any answers.
- `What are some great novels from 1900-1950?` uses `select.n.01`, retaining
  `some`, the modifier `great`, and an inclusive year-range constraint.

Description and selection queries support the additional variation axes below;
queries without applicable alternatives still report unchanged wording honestly.
Polar questions about help can use the existing synonym and voice alternatives.
Question kind, requested role, variable restrictions, and contexts participate in
meaning verification. Dropping a question mark does not silently turn a supported
question into an assertion. Mixed statement/question passages share one segmenter.

These remain bounded constructions: the noun modifiers are `great/good`, the
initial noun qualifier is `of self-harm`, named-instance syntax is `the planet
Name`, and contextual names are single words. General why/where/when questions,
embedded questions, tags, contractions, and arbitrary wh adjunct extraction
remain unsupported. Lexical/query IDs are local, not verified WordNet IDs.

## Named phrases, request forms, and modifier synonyms

These additional axes are included in candidate generation, semantic filtering,
and exact variability counts:

| Source | Verified choices | Count |
| --- | --- | --- |
| What is the weather like in Chicago in October? | Chicago / the city of Chicago | 2 |
| What is the planet Venus like? | Venus / the planet Venus | 2 |
| What are some great novels from 1900-1950? | What are / Tell me / Give me × great / outstanding | 6 |

Together these three sentences offer four parameters and 24 passage renderings.
For example, `Tell me some outstanding novels from 1900-1950.` decodes to the
same information request as the interrogative source, retaining the modifier's
encoded sense, the selection restriction, and the year range.

The query's semantic force is an information request; its surface form may be
interrogative (`?`) or directive (`.`). Directives requesting information are
normalized to the same query representation rather than an event transferring
an object. `Tell me some ...` supports plural list requests; `Give me some ...`
is treated as an information request only for the explicitly registered
information nouns `novel/book`. A physical command such as `Give me some dogs.`
remains a transfer event. `Give me some novels.` is pragmatically ambiguous;
this configured vocabulary chooses the list-request interpretation.

`symbolnlp/lexical.py` holds the curated equivalence classes. The initial named
entity registry contains Chicago → city and Venus → planet. Types are never
inferred solely from capitalization, and unknown names receive no invented
expansion. Bare and expanded registered names normalize to the same structured
entity. `great/outstanding` share one local positive-quality modifier class;
`good` remains separate. These are local assumptions, not verified WordNet sense
links or a guarantee of identical connotation/intensity in unrestricted prose.

The rewording backend enumerates each applicable named-phrase occurrence and
modifier occurrence independently, then filters and deduplicates all combinations.
Additional realization expansion is capped at 4096 combinations per base sentence
candidate; exceeding that limit explicitly rejects the passage rather than
reporting an incomplete count as exhaustive.

## 45 syntactic and formatting alternations

All 45 methods from the supplied inventory now have executable **bounded grammar**
implementations, applicability metadata, guards, and tests. Inspect them with:

```sh
python3 -m symbolnlp alternations
python3 -m symbolnlp paraphrase 'Turn off the light.'
python3 -m symbolnlp paraphrase 'She can swim.' --assume ability_modal_reading
```

See [all methods, supported templates, and guards](docs/alternations.md).
These implementations recognize the listed constructions, not unrestricted prose.
They include discourse split/merge, lists and ordering, contractions, genitives,
relatives, modality, clefts, dates, number formatting, punctuation, and spelling.
Unknown constructions still fail coverage instead of being rewritten heuristically.

Reports now include `alternations.inventory` with all 45 IDs, risks, templates,
enabled/blocked/not_matched status, missing context, and available transformation
edges. Multiple supported sentences can combine catalog methods with the existing
symbolic realizer. Output counts deduplicate correlated derivations; US/UK
spelling is shared across the whole document. Production selection still uses
OS-backed randomness and includes the original normalized rendering.

Some alternations are not unconditional equivalences. Explicit `RewriteContext`
assumptions are required for ability vs obligation readings, distribution,
coordination, focus/discourse changes, and locale-sensitive dates. Litotes needs
a caller-supplied entailment verifier that accepts the candidate in both directions.
No verifier or LLM is bundled, and no entailment success is invented.

Meaning reports distinguish core structural comparison from **rule-derivation
replay** and mixed per-unit evidence. A catalog score of 1.0 records satisfied
rule constraints under caller assumptions, not independently measured semantic
similarity. The 4096-node unit limit fails explicitly rather than producing an
incorrect exhaustive variability count.

## Pragmatic toggles and sense gates

The pipeline separately reports `near_vacuous` and `lexical_substitution`.
[Full policy and provider documentation](docs/pragmatics-and-senses.md) covers
seven licensed toggle classes: genericity/frequency, fillers, emphatics,
pleonasms, temporal adverbs, politeness, and restatement markers.

Insertion and deletion have different guards. Unknown context does not license a
hedge change. Explicit genericity/exception evidence is required for insertion;
quantities and sensitive domains prevent strengthening a claim by deletion.
Licensed deletion is preferred, while retained position/lexeme choices are
canonicalized only where their scope/equivalence is licensed. Politeness is
restricted to decoded requests. Unsupported envelopes/bodies fail coverage.

Lexical substitutions now check source context before canonicalization and pass
through source/reverse sense, collocation, and entailment gates. Defaults use
bounded local frame/collocation rules; optional `LexicalPolicy` providers supply
actual WSD synsets, contextual LM scores, and bidirectional entailment. Strict
mode blocks lexical changes without all providers. No external model is bundled
or silently invoked. Great height, outstanding debts, structural support, causal
since, and epistemic/permission modal distinctions have explicit regression tests.

CLI options include `--toggle A`, `--pragmatic-context-json`,
`--keep-licensed-markers`, and `--strict-lexical`. Component diagnostics report
which checks actually ran; no measured channel capacity or held-out NLI score is
invented from output diversity.

## 10,000-verb lexical resource

A versioned resource now supplies **10,000 frequency-ranked verb lemmas**, their
principal parts and **23,052 sourced Open English WordNet 2025 senses**. It
includes phrasal verbs and all 39 source frame types. Runtime lookup, form
analysis, explicit frame realization, and ambiguity-aware parser fallback use
this resource without build dependencies or network calls.

The ranking is a wordfreq proxy, not POS-specific verb counts. Morphology columns
distinguish dictionary data, composed heads, and unverified rules. Unverified
paradigms are blocked from automatic rewriting. Twenty-one entries have no source
frame; no frame is invented. Lexical coverage is broader than automatic grammar
coverage, and a resolver is required when several senses or tenses survive.

```sh
python3 -m symbolnlp verb write
python3 -m symbolnlp inflect write VBD
python3 -m symbolnlp verb-manifest
```

[Runtime APIs, source methodology and grammar limits](docs/verbs.md).
The formatted table is `outputs/verbs-10000/verbs-10000.xlsx`; the attributed CSV
is `data/verbs-10000.csv`. New external propositions use genuine OEWN sense IDs;
legacy curated predicates retain their local IDs.

## Evaluation

```python
from symbolnlp.rewording.evaluation import evaluate

report = evaluate(['Alice helps Bob.', 'It is 90 degrees outside.'], trials=64)
```

This offline, seeded evaluation reports distinct outputs, empirical output
entropy, unchanged trials, structural fidelity passes, and coverage. A caller
may supply `detector=callable` for original-versus-output detector scores; no
watermark detector or attribution model is bundled. Diversity is not proof of
signal removal. Source recognition tests with decoys, actual watermark detectors,
adversarial communication experiments, and downstream task utility evaluations
remain necessary before claiming a deployed defense.

Explicit meaning-changing prompt alterations (V4/V5) are available through
`alter_lexical`, `lexical_targets`, `lexical_candidates`, and `alter_syntax`, or
`python3 -m symbolnlp alter`. These use bundled WordNet relations and symbolic
proposition edits, with no LLM calls. See [the alteration interface](docs/mutations.md)
for operations, examples, ambiguity handling and grammar limits.

A new **source-preserving structural rewriter** is available as
`rewrite_structural(text)` or `python3 -m symbolnlp rewrite`.
It uses phrase structure, explicit event features, guarded rewrite rules and
candidate reanalysis. Unsupported spans remain unchanged. The first rules cover
bounded active/passive, transfer dative, and human-assistance vocabulary
constructions. See [architecture and current limits](docs/structural-rewriting.md).

Fifteen additional guarded construction rules are implemented in the supplied
rephraser, including role/comparison questions, shared possessives, intellectual
and artistic constructions, and opt-in explanation requests. See [the full list,
conditions and evaluation](docs/fifteen-rule-additions.md). In the schoolwork
information-request evaluation, changed inputs increase from 42/60 to 54/60.

All **60 named construction families** are now accounted for: 15 earlier
families plus 45 additions. List their IDs, phases and required licenses with
`python -m symbolnlp rewrite-rules`. See [the full registry, examples and
conditions](docs/sixty-construction-families.md). Ambiguous semantic alternations
require explicit named assumptions (`--assume`); they are off by default.
The schoolwork evaluation now generates changed outputs for 60/60 entries,
which measures coverage rather than verified meaning preservation.

The subsequent 105 expansion proposals are consolidated into **87 implemented
capabilities: 85 guarded rewrite families and two supporting mechanisms** for
copied-slot composition and question recovery. See [the aggregate list, guards,
and implementation scope](docs/expansion-rules.md), or run
`python -m symbolnlp rewrite-expansions`. Every original proposal has an executable
licensed example. In the comparable schoolwork run, 59/60 selected outputs use
multiple operations (up from 39/60), with no new named assumptions enabled.

The cooperative-human update adds **15 bounded families** and extends the existing
country-alias and spatial-proximity rules, bringing the registered total to **160**.
It also fixes eight observed faulty-output cases. The prompt-only TSV evaluation
now changes 50/50 entries (previously 29/50). See [rules, safeguards and the
before/after evaluation](docs/cooperative-human-rules.md), or run
`python -m symbolnlp rewrite-cooperative-rules`. Batch evaluation accepts
`--prompt-tsv` to discard answer-keyword columns before rewriting.

A [250-prompt Codex-authored corpus](data/prompts_codex_250.txt) now exercises 25
subject/task groups. The cross-domain update adds 37 registered construction
families and extends three existing families. It changes 250/250 prompts versus
165/250 before; this is development coverage, not independently assessed fidelity
or an untouched held-out result. See [rules, guards and evaluation methodology](docs/general-directive-rules.md)
and the [before/after review](outputs/codex250_comparison/review.txt). List the new
registry with `python -m symbolnlp rewrite-general-rules`.
