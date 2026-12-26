# Cross-domain rules and the 250-prompt development corpus

Codex authored 250 unique prompts, ten in each of 25 subject/task groups, before the baseline run. The file includes IT support, administration, programming, data handling, defensive security, workplace requests, school subjects, research, everyday tasks, named addressees, and compact/complex questions. One prompt occupies each line. No answers or keyword columns are supplied to the rewriter.

[Prompt file](../data/prompts_codex_250.txt) · [Authorship, topics and split manifest](../data/prompts_codex_250.manifest.json)

## Results

| Measure | Baseline | Updated |
|---|---:|---:|
| Changed prompts | 165 | 250 |
| Unchanged prompts | 85 | 0 |
| Runtime errors | 0 | 0 |
| Selected outputs with multiple recorded operations | 81 | 117 |

All 85 initial non-rewrites now have a changed output. The baseline is retained, including faulty alternatives; these figures count changed strings, not independently verified meaning-preserving successes. The baseline commit is `63bfb20`. Both runs use seed 0, composed selection, five requested candidates, a 100-attempt ceiling, information-request mode, and no named context assumptions.

[Comparison and per-topic counts](../outputs/codex250_comparison/comparison.md) · [All before/after outputs and selected rules](../outputs/codex250_comparison/review.txt) · [Initial 85 failures](../outputs/codex250_comparison/unchanged_before.txt) · [Machine-readable gap resolutions](../outputs/codex250_comparison/coverage-gaps.jsonl) · [Full candidate logs](../outputs/codex250_updated/review.txt)

## What was implemented

37 registered cross-domain construction families were added, and three existing families were extended: manner questions, interrogative passives, and symbolic/lexical meaning questions. Some new registrations generalize legacy light-verb behavior to complements and directive frames that it did not cover; they are not 37 independent linguistic laws. The registered-family total is 197, excluding two support mechanisms and the uncounted individual lexical entries.

Rules operate on source grammatical slots and small sense/frame registries. They do not load the prompt corpus, inspect source line numbers, or match complete benchmark sentences. Their tests use separately worded fixtures, negative near misses, disable flags and context switches. There are 159 new tests in this update; the full suite passes 890 tests plus 1,526 subtests.

Examples below are fixture realizations verified against generated lattice paths.

| ID | Construction | Checked example output |
|---|---|---|
| `directive_explanation` | explain directive to an event-noun request | Provide an explanation of why the switch is open. |
| `directive_description` | describe directive to an event-noun request | Provide a description of how to pack the equipment. |
| `directive_summary` | summarize directive to an event-noun request | Provide a summary of the report. |
| `directive_definition` | define directive to an event-noun request | Give a definition of entropy. |
| `directive_listing` | list directive to an event-noun request | Provide a list of the required tools. |
| `directive_translation` | translate directive to an event-noun request | Provide a translation of this notice into French. |
| `directive_prediction` | predict directive to an event-noun request | Make a prediction about whether the water will freeze. |
| `directive_revision` | revise directive to an event-noun request | Make revisions to the abstract. |
| `directive_statement` | state directive to an event-noun request | Provide a statement of the assumptions. |
| `comparison_request` | Comparison request with explicit comparison noun | Make a comparison between the sample and the control. |
| `indirect_information_request` | Licensed modal information request to polite imperative | Please describe the route. |
| `recipient_information` | Tell recipient a wh-complement to let recipient know | Let the student know where the samples are stored. |
| `recipient_inquiry` | Ask recipient an indirect question to inquire of recipient | Inquire of Morgan whether the bus is late. |
| `recipient_demonstration` | Show recipient how/where with explicit recipient preposition | Demonstrate to the assistant how to open the enclosure. |
| `informational_provision` | Give informational content to provide content | Provide an explanation of the result. |
| `verification_directive` | Check an explicit proposition or verifiable artifact | Verify whether the gate is locked. |
| `replacement_converse` | Replace X with Y to substitute Y for X | Substitute a new switch for the broken switch. |
| `technical_restart` | Restart a computer device to reboot that device | Reboot the workstation. |
| `data_ordering` | Sort data objects by a key to order them by that key | Order the rows by size. |
| `quantitative_determination` | Find an explicit mathematical quantity to determine it | Determine the perimeter of the rectangle. |
| `equation_balancing` | Balance an equation to put it into balanced form | Put the equation for this reaction into balanced form. |
| `text_composition` | Write a textual artifact to compose that artifact | Compose a letter to the editor. |
| `graph_drawing` | Draw a graph to produce a graph | Produce a graph of temperature against time. |
| `text_combination` | Combine sentences or paragraphs to join them | Join the following paragraphs. |
| `redundancy_elimination` | Remove textual redundancy to eliminate it | Eliminate the duplication in this paragraph. |
| `evidence_identification` | Identify discourse evidence to point it out | Point out the assumptions in the proof. |
| `negative_inclusion` | Do not include X in Y to leave X out of Y | Leave addresses out of the public summary. |
| `spatial_query` | Locative where question to at what location question | At what location can we park the van? |
| `temporal_query` | Adverbial what-time question with explicit preposition | At what time will the guests arrive? |
| `absence_predicate` | Missing information to absent information in a from-frame | Which details are absent from the reference? |
| `intransitive_change` | Nonagentive change to become different | Which settings became different? |
| `elliptical_time` | Elliptical why now/then to explicit deictic time | Why at that time? |
| `action_repetition` | Repeat an explicit action to do that action again | Do the calculation again. |
| `embedded_polar` | Finite embedded whether/if question alternation | Determine if the motor runs. |
| `discernment_tell` | Tell whether without recipient to determine whether | Can you determine whether the fruit is ripe? |
| `question_embedding` | Parsed wh-question to licensed indirect information request | Tell me which filter traps the dust. |
| `feasibility_query` | Existence of a way to act to practical-possibility query | Is it possible to recover the draft? |

List IDs and configuration requirements with:

```sh
python -m symbolnlp rewrite-general-rules
```

## Recognition and safeguards

- Directive/event-noun realizations recognize bare imperative verbs and supported complements, including embedded questions. Explicit subjects, source auxiliary chains and negation exclude unsupported directive readings.
- Comparison and replacement rules retain argument identity and order relationships; source adjuncts, quantities and qualifiers are copied. Gerund NPs and noun-attached prepositions have bounded support.
- Question embedding distinguishes wh-subject questions, do-support, modal inversion and copular inversion. It includes noun-like wh phrases and addressee prefixes. A small explicit recovery handles duplicate/missing subject labels when a finite source predicate and nominal wh prefix establish the frame. It does not infer arbitrary missing verbs.
- Capability-to-request interpretations, question embedding and the listed locative/time variants require `information_requests=True`. Literal capability questions and rhetorical interpretations are not silently treated as requests in the default configuration.
- Recipient-aware demonstration and information rules retain the addressee. Negative inclusion, quantitative determination, technical restart, text composition and semantic-meaning queries have lexical/valency restrictions.
- Quoted/code and numeric checks from the adapter remain active. Registered cardinal spelling is not a general arithmetic or unit-conversion service.

The broader evaluation also found unsafe legacy aliases and grammar interactions. Guards now protect mathematical odd numbers, interrogative how-many, employment versus computational jobs, towns versus cities, price versus cost, access approval, physical roads, bare-infinitive help/assist, recipient show/demonstrate, object-control gerunds and misleading relative expansions. Inanimate physical rest no longer becomes taking a rest. A participle serving as the sole copular predicate cannot be converted into a relative clause that leaves the question without a predicate.

These guards are bounded. Rule reachability, identity reconstruction and the adapter checks do not establish general semantic equivalence. Some outputs remain stylistically awkward, and ordinary lexical ambiguity and parser errors remain possible. No LLM calls occur during rewriting.

## Development versus independent validation

Every fifth line was initially reserved, leaving 200 development prompts and 50 reserved prompts. The first freeze and its output logs are saved in `outputs/codex250_first_validation`. After those outputs were inspected, additional general coverage rules and correctness fixes used the reviewed cases. Consequently the final 250/250 result is a **development coverage result**, not an untouched held-out result. The structured same-author sample is not an external benchmark. A fresh independently authored sample is needed to measure transfer without further tuning.

The original split labels are retained for audit, with the validation-use caveat in the manifest and comparison report. Final source hashes and dataset hash are recorded in `outputs/codex250_updated/final_rules.json`.

## Reproduction

```sh
.venv/bin/python scripts/rewrite_lines.py data/prompts_codex_250.txt \
  --output outputs/codex250_updated --seed 0 --max-attempts 100 \
  --candidates 5 --information-requests
.venv/bin/python scripts/compare_rewrite_runs.py \
  outputs/codex250_baseline outputs/codex250_updated \
  --manifest data/prompts_codex_250.manifest.json \
  --output outputs/codex250_comparison
.venv/bin/python -m pytest -q
```

## Earlier-corpus regression runs

The final implementation also retains changed-output coverage on the earlier
50 cooperative-human prompts (50/50) and 60 schoolwork entries (60/60), with zero
runtime errors. Logs are saved in `outputs/codex250_regression_cooperative` and
`outputs/codex250_regression_schoolwork`. These are additional coverage checks,
not independent semantic-accuracy assessments.
