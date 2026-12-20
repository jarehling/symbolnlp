# Supplied rephraser integration

The new primary `rewrite` command uses the code supplied in
`rephraser/rephraser`, with an adapter in `symbolnlp/rephraser_backend.py`.
The old sentence grammar and local transducer are not used by this command.
The supplied implementation files are retained; a small outer package bridge
makes its imports work in the source checkout as well as installed wheels.

## Setup

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[rephraser]' pytest
.venv/bin/python -m spacy download en_core_web_sm
.venv/bin/python -m symbolnlp rewrite 'The board rejected the proposal.' --seed 0
```

`spacy` is an optional project dependency. The supplied rephraser package is
included in built symbolnlp wheels. The English model must be installed
separately. There are no LLM/API calls: a local trained statistical dependency
parser supplies analyses, and explicit rules generate a paraphrase lattice.

Python API:

```python
from symbolnlp import rephrase
result = rephrase('The board rejected the proposal.', candidates=5, max_attempts=100, seed=0)
print(result.text)
print(result.report['candidates'])
```

Uniform random selection remains available with `selection="random"`. It draws nonidentity
lattice paths uniformly without replacement and checks each distinct rendered
text. If a candidate fails the mechanical checks, it draws another. Duplicate
texts and identity outputs consume attempts but are not rechecked or returned.
In uniform random mode the first passing candidate becomes `result.text`; up to `candidates` distinct
passing alternatives are returned in `result.report['candidates']`.

`max_attempts` (default 100) bounds the entire request, including rejected,
duplicate and identity-producing paths. It stops earlier when enough candidates
are accepted or the finite path space is exhausted. It can return fewer than
requested. If no candidate passes, it returns the exact original input.
A failed source-identity reconstruction prevents generation altogether;
retrying alternatives from that broken analysis would not resolve the problem.

A sparse Fisher–Yates sampler avoids allocating a list of lattice paths, even
for a very large lattice. Distinct rendered texts are **not necessarily uniform**,
since several paths can render the same output. `seed=None` uses OS-backed
randomness; a fixed seed makes generation and retry order reproducible.
`selection='ranked'` retains the previous heuristic ordering; `pool` only affects
that mode. Costs/scores are not used to choose random-mode outputs; composed mode uses operation counts, not ranking costs.

Every attempted path is recorded with its index, text, operations and accepted,
rejected, duplicate or identity status. Reports include rejection reasons,
attempt counters and a stop reason. These audit records explain why a second
(or later) candidate was used. No additional parser or LLM calls occur between
attempts: candidates are decoded from the already-built lattice.

```sh
.venv/bin/python -m symbolnlp rewrite 'The board rejected the proposal.' \
  --selection random --candidates 5 --max-attempts 100 --seed 0
```

Lattice paths are an **upper bound on distinct text variants**. Costs and
ranking scores are **not semantic-similarity measurements**; meaning similarity
is explicitly null, with independent verification false.

## Prefer composed changes (new default)

`selection='composed'` is now the default in the Python API, CLI and batch runner.
It groups lattice paths by the number of recorded operation labels and tries
higher-count paths first, choosing randomly within each group. Candidates are
still subject to the same mechanical checks. Passing alternatives collected
are ordered by decreasing operation count, with randomized order among ties.

`ChangeProfile` in the supplied lattice module computes exact path counts by
operation count using dynamic programming on Seq/Alt nodes. A Seq composes
its children; an Alt chooses one branch. This never combines mutually exclusive
structural alternatives or rewrites the rewritten text again. Paths can be
sampled by change count without enumerating the full lattice.

Attempts are allocated across descending operation-count groups so that an
immense group of failing high-change candidates does not consume every retry.
Unused budget is spent on unexplored higher-change paths. Paths are sampled
without replacement. It remains a bounded search, not a guarantee of finding
all passing maximal-change texts. If only a one-change candidate passes, that
candidate can be returned. If none pass, the source is returned unchanged.

Per-candidate `operation_count` counts logged rule applications, including
repeated applications of the same rule. `distinct_operation_labels` counts
unique label strings. These are not proven independent linguistic sites;
some supplied labels summarize more than one action. The report also gives
the maximum encoded count and whether the selected candidate reaches it.
That encoded maximum can include candidates that fail mechanical checks.

```sh
.venv/bin/python -m symbolnlp rewrite 'The manager quickly reviewed the report.' \
  --selection composed --candidates 5 --max-attempts 100 --seed 0
```

On the same 40 prompts and seed, the previous random run selected 14 outputs
with at least two operation labels (mean 1.77 labels per changed output).
The composed run selects **24 outputs with at least two labels** (mean **2.68**,
maximum **8**). It changes 34 lines, retaining six unchanged. The additional
unchanged line has only an unlabelled surface change and no positive-operation
path. These count changes, not semantic accuracy. Results and full retry logs
are in `outputs/prompts_h_composed`.

## Acceptance checks

The adapter rejects candidate rewrites when quoted/code text, identifiers or
numeric sequences change; or when selected detectable relative-clause defects
appear. If path zero fails to reconstruct the source token sequence (ignoring
case and whitespace), all candidates are withheld. If no candidate passes, the
exact input is returned unchanged. The retry loop replaces rejected candidates without modifying the supplied rules.

These are mechanical checks, not general syntactic/semantic verification.
Reparsing has its own errors; identity reconstruction does not prove the other
lattice paths preserve meaning. Finite word lists/defect patterns are incomplete.
Quoted-text extraction currently recognizes double/curly-double and backtick
spans, not every possible quotation convention.

## Forty-prompt evaluation

```sh
.venv/bin/python scripts/rewrite_lines.py data/prompts_h.txt \
  --output outputs/prompts_h_rephraser --seed 0
.venv/bin/python -m pytest -q rephraser/tests tests
```

The batch runner defaults to `rephraser`. It supports `--style`, `--model`,
`--candidates`, `--max-attempts`, `--selection`, `--pool`, `--no-synonyms`; the earlier local engine is available
only with `--engine local`. Each input line has its own analysis/report.

The first unfiltered run is retained at `outputs/prompts_h_rephraser_raw`:
39/40 lines changed. The integrated run with acceptance checks is at
`outputs/prompts_h_rephraser`: **35 changed, 5 unchanged, zero runtime errors**.
The unchanged lines are 4, 11, 22, 24 and 30.

- `rewrites.txt`: one selected output per original line.
- `review.txt`: input, selected output, alternatives and operation labels.
- `results.jsonl`: full reports, identity diagnostics and rejected candidates.
- `summary.json`: configuration and coverage counts.

These are coverage results, not 35 certified equivalent paraphrases. Manual
inspection still finds defects: line 14 misclassifies an argument as a movable
adjunct; line 34 moves an adjunct within a complex coordinated object
incorrectly. Lines with quoted exclamations can acquire unwanted capitalization
after the closing quote. Dative rendering can be awkward. These limitations
remain visible rather than being hidden by the passing regression suite.

The next quality work should focus on argument/adjunct attachment, relative
clauses with fronted prepositions, quoted-text rendering, and ranking grammar
before rewarding surface difference. Keep the raw outputs and rejection
records when comparing rule changes.

## Random retry evaluation

`outputs/prompts_h_random_retry` contains a separate reproducible 40-line run
with `--selection random --seed 0 --candidates 5 --max-attempts 100`. It retains
per-attempt logs, accepted alternatives and rejected texts. The earlier ranked
and raw runs are preserved for comparison. The test suite explicitly exercises
first-candidate rejection followed by success, duplicate outputs, exhaustion,
budget limits, seeded repeatability, OS randomness selection, and huge lattices.
Random retries address detectable mechanical failures; undetected grammar or
meaning errors can still pass and are not certified by repeated generation.
