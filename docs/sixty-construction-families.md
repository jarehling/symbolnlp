# All sixty named construction families

The complete machine-readable inventory is `docs/construction-rule-inventory.json`
and is available through `python -m symbolnlp rewrite-rules`. It maps each of the
user's sixty names to one ID: fifteen previously implemented families and
forty-five additional families. Status `implemented_bounded` means a tested,
guarded construction is implemented, not unrestricted coverage of English.

The forty-five new implementations are in `rephraser/rephraser/remaining.py`;
registry accounting is in `coverage.py`. Tests in `tests/test_remaining_families.py`
exercise a real generated lattice path for each family, a counterexample, its
disable option, and the absence of any required license. Additional regressions
cover reference scope, causal attachment, question grammar, protected quotation,
causative versus creative make, and numeric comparisons.

## New families, examples and context requirements

Examples below illustrate one admitted construction, not the entire scope of
the family. The negative examples in the tests delimit important exclusions.
Names, tense, polarity, quantities and bindings are retained by copied token
slots and construction conditions. An assumption never disables those checks.

| Family / ID | Example output | Required assumption |
|---|---|---|

| Accompanying-condition expansion (`accompanying_condition`) | Draw a diagram, ensuring that every line meets at one point. | instruction_conditions |
| Art-production vocabulary substitution (`art_production`) | Create a series of drawings. | None; construction guards apply |
| Attachment-explicit construction (`pose_attachment`) | Make drawings of your hand with your hand in different poses. | pose_attachment |
| Conditional-frame fronting (`conditional_fronting`) | When water freezes, what happens? | None; construction guards apply |
| Contrastive connective substitution (`contrastive_when`) | Why does ice float although solids are denser than liquids? | contrastive_when |
| Controlled adjunct expansion (`controlled_adjunct`) | Sculpt an animal, while paying close attention to its texture. | simultaneous_adjunct |
| Coordinated-question splitting (`question_splitting`) | What is light? Why does it travel? | None; construction guards apply |
| Date-modifier restructuring (`date_modifier`) | The 18th-century architecture changed. | historical_period_modifier |
| Depiction-relation expansion (`depiction_relation`) | Drawings depicting your hand are useful. | None; construction guards apply |
| Distinguishing-feature question (`distinguishing_question`) | What distinguishes a cat from a dog? | None; construction guards apply |
| Distributive determiner substitution (`distributive_each`) | Each student passed. | None; construction guards apply |
| Event nominalization (`event_nominalization`) | What explains the collapse of the bridge in 1989? | None; construction guards apply |
| Event-effect question formation (`event_effect_question`) | What effects, if any, does alpha decay have on an atom's mass number? | generic_reference |
| Existential question formation (`existential_difference`) | What difference is there between a cat and a dog? | None; construction guards apply |
| Expletive question embedding (`expletive_question`) | Why was it that the rules were weak? | None; construction guards apply |
| Explicit antecedent realization (`explicit_antecedent`) | What was the policy, and how did the policy work? | unambiguous_reference |
| Explicit possessive reference (`explicit_possessive`) | They studied society and that society's economy. | unambiguous_reference |
| Generic-number alternation (`generic_plural`) | What is the difference between cats and dogs? | generic_comparison |
| Independent-question ordering (`question_order`) | Why do plants grow? What is light? | independent_questions |
| Instruction-frame realization (`instruction_frame`) | Your task is to draw a tree. | instruction_context |
| Interrogative passive formation (`interrogative_passive`) | How was the proposal rejected by the board? | None; construction guards apply |
| Light-verb reduction (`attention_reduction`) | She was attending closely to the birds. | None; construction guards apply |
| Literary-context fronting (`literary_fronting`) | In Macbeth, what does the light mean? | literary_context |
| Manner-question expansion (`manner_question`) | In what way did the board reject the proposal? | None; construction guards apply |
| Means-construction restructuring (`means_construction`) | How does Alice explain grammar using examples? | None; construction guards apply |
| Movement-membership construction (`movement_membership`) | Painters of the Impressionist movement experimented. | None; construction guards apply |
| Named-entity alias substitution (`country_alias`) | United States foreign policy changed. | None; construction guards apply |
| Narratological vocabulary substitution (`narrative_perspective`) | The narrator's perspective matters. | None; construction guards apply |
| Negative condition to maintained-state construction (`continuous_contact`) | Draw shapes while keeping your pencil on the paper. | continuous_contact |
| Negative-adjunct fronting (`negative_fronting`) | Without lifting your pencil from the paper, draw shapes. | None; construction guards apply |
| Numerical uniqueness construction (`numerical_one`) | Use one point. | None; construction guards apply |
| Physical-state construction (`physical_state`) | Materials are denser in solid form than as liquids. | None; construction guards apply |
| Property nominalization (`density_property`) | Solids have greater density than liquids. | None; construction guards apply |
| Reason-question framing (`reason_question`) | For what reason did the bridge fall? | None; construction guards apply |
| Registered technical-term alias (`perspective_alias`) | Draw in single-point perspective. | None; construction guards apply |
| Sense-specific verb substitution (`social_reshape`) | The plague transformed society. | None; construction guards apply |
| Shared-condition question splitting (`shared_condition_questions`) | What happens to an atom's atomic number when it undergoes alpha decay? What happens to an atom's mass number when it undergoes alpha decay? | generic_reference |
| Shared-head coordination expansion (`period_coordination`) | The Classical period and the Romantic period differed. | None; construction guards apply |
| Subordinate-clause fronting (`causal_fronting`) | Because the road was closed, we waited. | None; construction guards apply |
| Symbolic-meaning construction (`symbolic_meaning`) | What is the symbolic meaning of the flag? | None; construction guards apply |
| Symmetric comparison ordering (`comparison_order`) | What is the difference between a dog and a cat? | None; construction guards apply |
| Temporal adjective substitution (`temporal_prior`) | They challenged prior views. | None; construction guards apply |
| Temporal-adjunct fronting (`temporal_fronting`) | In 1989, why did the wall fall? | None; construction guards apply |
| Unordered feature coordination (`feature_order`) | Study its proportions and texture. | unordered_coordination |
| Unordered target coordination (`target_order`) | Compare mass number and atomic number. | unordered_coordination |

## API and controls

```python
from symbolnlp import rephrase
result = rephrase(
    'Draw shapes without lifting your pencil from the paper.',
    assumptions=['continuous_contact', 'instruction_context'],
    seed=0,
)
```

```sh
.venv/bin/python -m symbolnlp rewrite-rules
.venv/bin/python -m symbolnlp rewrite 'Compare atomic number and mass number.' \
  --assume unordered_coordination --seed 0
```

The Python `Paraphraser`, project adapter, main CLI, supplied CLI, and batch
runner all accept named assumptions. Repeat `--assume` for multiple licenses.
Unknown names are errors. None of the new assumptions is enabled by default.
Do not enable every assumption indiscriminately: a caller must establish it for
the actual passage. For example, contrastive `when` must not be a time condition;
generic comparison must not refer to two specific objects; question reordering
must not create an unresolved reference. These are caller-supplied semantic
licenses rather than automatic WSD or entailment results.

The earlier `--information-requests` flag remains separate and controls the
previously implemented direct-to-explanation request rule. A narrative
`point of view` can be recognized from local narrative vocabulary, or licensed
explicitly with `narrative_viewpoint`.

All families are individually disableable using their registry IDs. Lexical
families respect `synonyms=False`. Double-quoted and backtick/code spans are
protected by the common extension layer. Existing mechanical acceptance checks
and retries apply to generated candidates. Disjoint source edits compose;
overlapping edits and whole-question rewrites remain competing alternatives.
No rule is applied repeatedly to its own output.

## Coverage evaluation

```sh
.venv/bin/python -m pytest -q rephraser/tests tests
.venv/bin/python scripts/rewrite_lines.py data/prompts_schoolwork.txt \
  --output outputs/prompts_schoolwork_60_rules --seed 0 --max-attempts 100 \
  --candidates 5 --skip-blank-lines --information-requests
```

This run keeps all new assumptions off. All sixty schoolwork entries generate
a changed output (previously 54/60 after the initial fifteen additions), with
zero runtime errors. Full alternatives, operation labels, attempted paths,
configuration and rejection reports are in the output directory. The earlier
runs remain available for comparison.

These counts measure coverage. The supplied engine still has documented lexical
sense, attachment, POS and realization errors that the mechanical checks cannot
reliably detect. Passing regression cases and generation for 60/60 inputs do
not establish semantic correctness of every candidate. The additional families
are intentionally bounded; unsupported or ambiguous instances remain unchanged
unless another licensed rule applies.
