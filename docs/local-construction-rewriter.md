# Restart: local construction transduction

The new implementation is `symbolnlp/textrewrite`. It does not import the old
parser, event representation, WordNet substitution engine or full-sentence
rules. The `rewrite` CLI now uses this implementation. Python callers use
`symbolnlp.rewrite_text` or `symbolnlp.textrewrite.rewrite`.

The design change is to analyze the smallest construction necessary to license
an edit. A clause can contain unrecognized material without preventing a rewrite
of a different, recognized local construction. Unchanged intervals are copied
from the source, including whitespace, punctuation, names and technical content.
This is a local rewrite system; it is not yet a general English semantic parser.

## Pipeline

1. Lossless token spans. Quoted strings, code, URLs, identifiers and numeric
   tokens are opaque. Unclosed double quotes/backticks protect the remaining
   text instead of exposing it for rewriting.
2. Local construction recognition. Rules identify typed complements, clause
   boundaries, finite governors, and selected lexical heads. A question about a
   definite informational value can be rendered as an information request;
   definitional questions such as “What is a star?” are left unchanged.
3. Span edits with construction features and explicit conditions. Every edit
   retains its original substring, replacement, rule, level and assumptions.
   No complete parse is fabricated for surrounding text.
4. Select nonoverlapping edits. Alternatives at a single site are sampled with
   OS randomness (or a caller seed for debugging). Apply edits once, without
   recursive rewriting or repeatedly reversing the same construction.
5. Check exact preservation of protected literals, identifiers and numbers, in
   sequence. If this invariant fails, return the original text. Unedited source
   intervals are copied directly, not regenerated.

The report distinguishes lexical, syntactic, construction and optional
orthographic changes. It reports local sites and candidate edits; it does not
multiply them into an unsupported global variability estimate. It explicitly
states that meaning preservation has not been independently established.

## Initial construction inventory

- Definite informational-value questions ↔ information request phrasing
  (question-to-request direction currently implemented; request framing varies).
- `tell me` / `provide me with`, with a typed informational NP complement.
- Imperative/infinitival `write` / `compose`, with an authored-text genre object.
- Purpose `in order to + base verb` → `to + base verb`.
- Modal `be careful not to` / `take care not to`, keeping the infinitive intact.
- Restrictive `that` / `which`, with explicit nonhuman nominal antecedent,
  determiner, and subject-relative finite predicate.
- `for example` / `for instance` and `in response to` → `in reply to`.
- Unambiguous auxiliary contractions, **off by default**. These are reported as
  orthography and do not inflate substantive coverage.

Questions and commands have different surface force. The question-to-request
rule assumes a conventional information-request reading, and records that
assumption. These local equivalences require evaluation in context. The engine
makes no general entailment claim and has no statistical WSD, parser, NLI model,
or LLM calls. No answers to input prompts are generated.

## Run and review

```sh
python3 -m symbolnlp rewrite 'Tell me the title of the book.'
PYTHONPATH=. python3 scripts/rewrite_lines.py data/prompts_h.txt --output outputs/prompts_h_restart
```

The batch produces original/output pairs and edit evidence in `results.jsonl`,
plain outputs in `rewrites.txt`, and coverage in `summary.json`. Unchanged lines
are failures of rewrite coverage, not successes of semantic preservation.

Tests use neutral examples outside the 40-prompt file, plus negative examples
for each class. They check observable behavior, invalid contexts, literal
protection, edit replay, whitespace preservation and orthography accounting.
The 40 prompts are a development set, not a held-out quality evaluation.

Next: add independently annotated source/paraphrase evaluation data and review
candidate edits for meaning and grammaticality before expanding the inventory.
Local NP/relative/complement analyses should grow into shared typed structures;
new vocabulary should enter through construction-specific entries. A large
POS or synonym dictionary alone does not authorize replacements.
