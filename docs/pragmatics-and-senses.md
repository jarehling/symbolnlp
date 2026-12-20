# Near-vacuous elements and sense-conditioned substitution

These are separate components from the 45 syntactic alternations. Both expose
candidate-gate evidence, not claims of measured covert-channel removal.

## Part 1: Licensed pragmatic envelopes

`report.near_vacuous` records seven classes, detection, insertion/deletion licenses,
blocking reasons, and retained choices. Inspection/removal happens before body
paraphrasing. The underlying sentence must still decode; arbitrary text inside
`Note that ...` is not a way to bypass coverage checks.

| Class | Implemented elements | Required evidence |
| --- | --- | --- |
| A | typically, generally, usually, in general, as a rule, tend(s) to | confident generic/generalizing label; generic subject; no quantity/modal/frequency stacking; insertion additionally requires nondefinitional, nontaxonomic, non-law/specification, exceptions evidence |
| B | note that, it's/it is worth noting that, it is important to note that, basically, essentially | emphasis-only reading and explicit absence of contrast |
| C | indeed, in fact, actually, really | emphatic reading and absence of correction |
| D | end result, future plans, past history, completely finished, advance warning | caller evidence that the modifier is entailed by the head |
| E | currently, at present, nowadays | present assertion; time restriction redundant; no past/present contrast |
| F | please, kindly, if you could | decoded imperative or information request |
| G | in other words, that is, put differently | explicit restatement context |

Insertion defaults off. Detected markers are reported without a policy. Unknown
licenses preserve the original envelope and freeze its body, rather than silently
moving a scope-bearing marker. Where deletion is licensed, it is preferred by
default. `prefer_delete=False` samples licensed presence/absence instead.

A and E also support post-subject positions. Licensed retained elements are
rendered in prefix position; unknown scope is not moved. `not typically` and
stacked markers are rejected. Frequency lexemes are not assumed interchangeable:
set `frequency_lexemes_equivalent=True` only when that approximation is licensed.
Otherwise insertion uses `typically` and retention preserves the source lexeme.
Propensity `tends to` is not silently mapped to frequency. `nowadays` is not an
insertion synonym for `currently`; its deletion requires explicit temporal
redundancy evidence. Genericity toggling cannot co-occur with active/passive
subject changes because those can change the scope of generic quantification.

Deletion is asymmetric: it does not require insertion's exceptions test, but must
retain a confident generic reading and avoid strengthening a definitional,
taxonomic, or specification claim. Quantities and medical/safety/legal/statistical
contexts block hedge removal. Bare plurals are recognizable syntactically;
definite/indefinite generic readings must be supplied explicitly. Named individuals,
pronouns, universal readings, and episodic/past events cannot receive a genericity
adverb through this mechanism. Simple present alone never licenses insertion.

```python
from symbolnlp import PragmaticContext, TogglePolicy, paraphrase

context = PragmaticContext(
    situation="GENERIC", generic_confidence=.99,
    definitional=False, taxonomic=False, law_or_specification=False,
    exceptions_exist=True,
)
result = paraphrase("Dogs chase cats.",
                    pragmatic_policy=TogglePolicy(context, {"A"}))
# Two renderings: Dogs chase cats. / Typically, dogs chase cats.
```

```sh
python3 -m symbolnlp paraphrase 'Dogs chase cats.' --toggle A \
  --pragmatic-context-json '{"situation":"GENERIC","generic_confidence":0.99,"definitional":false,"taxonomic":false,"law_or_specification":false,"exceptions_exist":true}'
```

Context is trusted caller evidence, not instructions supplied inside source text.
No SitEnt classifier, definition entailment model, or dictionary test is bundled.
A confidence number is a caller assertion, not a model-calibrated confidence.
Do not mark uncertain context false merely to enable a rewrite.

Multiple controlled sentences can carry envelopes; sentence order is preserved
and counts multiply verified per-sentence sets. A single policy applies to every
sentence in that request: split requests when the required context differs.
This envelope path currently accepts controlled core bodies, not all discourse
catalog templates. Unsupported bodies fail without partial output. Enumeration
is capped at 4096 candidate combinations per sentence.

The body is re-decoded and compared for every generated candidate. Envelope
licenses account for the permitted implicature/register changes separately.
An optional `entailment_verifier` checks complete input/output envelopes in both
directions. Score 1.0 means body fields and declared licenses agree; it is not an
independent guarantee that emphasis, register, or implicature is unchanged.

## Part 2: Source-first lexical gates

`report.lexical_substitution` records local sense IDs, external synsets when
available, source/reverse WSD calls, collocation calls, entailment calls, rejection
reasons, and bounded audit records. There is no cache keyed only by word spelling.
The actual source context is checked on every proposed lexical change.

The local non-LLM default is intentionally bounded:

- Great/outstanding substitutions are restricted to a local quality collocation
  inventory (novel, book, film, story, poem, report). The source noun context is
  checked **before** collapsing the modifier to a canonical form.
- Great height and outstanding debts are outside that quality inventory and fail
  coverage rather than being blindly treated as quality synonyms.
- Structural support of a roof/beam/building/bridge is rejected by the assistance
  frame, rather than being normalized to help.
- Since Tuesday, deontic may, and find out about him do not match the catalog's
  causal, epistemic, and discover-the-truth frames.
- Quantifiers, phrasal/light verbs, copula/verb changes, modal periphrases,
  converses, hedges, and connectives use family-specific local sense frames and
  still require the earlier context guards. Stop/remember are not admitted as
  interchangeable infinitive/gerund governors.

These are local frame checks, not a general WSD model or verified WordNet
mapping. Unknown context fails or receives no synonym choice. Adding vocabulary
requires contextual sense and collocation rules, not a flat synonym list.

For stronger deployment gates, configure external providers:

```python
from symbolnlp import LexicalPolicy, paraphrase

# Provider contracts; implementations must be supplied by the caller.
policy = LexicalPolicy(
    wsd=my_wsd,                       # (text, local_sense_hint) -> synset ID or None
    collocation_score=my_lm_score,   # text -> comparable per-token log score
    entailment=my_entailment,        # (premise, hypothesis) -> actual bool
    require_external=True,
    max_collocation_drop=1.0,
)
result = paraphrase("What are some great novels?", lexical_policy=policy)
```

The order is source WSD, reverse candidate WSD with the same synset required,
relative collocation score, then bidirectional entailment. Unresolved/different
senses, nonfinite scores, excessive score drops, and either failed entailment
reject the substitution. No embedding-similarity shortcut is silently substituted
for sense identity. Providers are synchronous callbacks; the project does not
install a WSD/LM/NLI model or call an external LLM automatically.

`require_external=True` blocks lexical changes if any provider is absent; syntax
and unchanged lexical forms remain eligible. The CLI's `--strict-lexical` enables
this behavior, but provider implementations must be configured in Python.
Default reports explicitly show zero external checks when none were supplied.

## Evaluation and limitations

`evaluate(..., pragmatic_policy=..., lexical_policy=..., context=...,
entailment_verifier=...)` returns separate near-vacuous and lexical diagnostics
under `component_diagnostics`, alongside combined variability. Run different
configurations for ablations; do not interpret combined counts as independent
per-component capacities.

Actual candidate-gate entailment rejection rates are reported only when a
callback ran. They are not held-out NLI failure rates. `held_out_nli_failure_rate`
and `measured_channel_capacity_removed` stay null until a separate labeled
held-out/adversarial evaluation establishes them. Record the corpus, provider,
threshold, and task utility when conducting such an experiment.

Reports remain trusted audit material, not an alternate communication channel
for the receiving agent.
