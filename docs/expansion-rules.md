# Consolidated expansion plan and implementation

The 105 proposals for the 21 single-rule schoolwork inputs consolidate into
**87 capabilities: 85 bounded rewrite families and two supporting mechanisms**.
Every proposal maps to an implementation ID; repeated suggestions share IDs.
Several entries extend existing constructions rather than introduce unrelated
linguistic laws. The machine-readable ledger is `expansion-proposals.json`.

```sh
.venv/bin/python -m symbolnlp rewrite-expansions
```

## Supporting mechanisms

- `slot_composition`: unchanged copied token runs in a structural rewrite become
  editable source slots. Compatible contained edits and existing word-level
  choices can remain available inside those slots. Competing edits do not overlap.
- `question_recovery`: explicit do-support, nominal-subject and registered-verb
  frames can recover mis-tagged verbal slots without changing the spaCy Doc.
  This enables typed inflection and excludes noun synonyms in those slots.

These mechanisms contribute **no artificial operation labels**. Copied-slot
compilation never reparses or recursively rewrites generated text. Every nested
rewrite is smaller than its parent source span; generated or case-changed tokens
are not treated as unchanged source slots. Cached sub-lattices avoid enumerating
all combinations. Existing legacy plan rewrites are not automatically converted
into source edits; composition applies to registered source-span edits and the
word alternatives available in copied slots.

Explicit incompatibilities protect shared ownership and speech-act constraints.
For example, possessor distribution is not stacked inside shared-possessor
factoring, and a question slot is not converted into an imperative beneath a
question wrapper. Context-dependent attachment must be resolved before a rewrite
can restructure it. In the poster example, an explicit attachment license is
required to move the event-purpose frame and retain the poster's relative clause.

## Implemented rewrite list

Every row has a generated-output test, a disable-rule test and original-input
proposal coverage. Context-gated rows also have tests showing their licenses are
off by default. Examples show a minimal rule application; composed generation
can apply additional compatible changes.

| ID | Consolidated rule or extension | Example output | Context requirement |
|---|---|---|---|
| `bound_reference` | Typed bound-reference expansion | What happens to an atom's atomic number when the atom undergoes alpha decay? | resolved_reference |
| `possessor_distribution` | Shared-possessor distribution | What happens to an atom's atomic number and that same atom's mass number? | resolved_reference |
| `paired_correlative` | Paired-property/patient correlative | What happens to both an atom's atomic number and mass number? | distributive_pair |
| `participant_event` | Physical participant-to-event realization | What happens to an atom's atomic number when alpha decay occurs in the atom? | physical_process |
| `base_order` | Linear base-arrangement vocabulary | How does the order of bases in DNA matter? | Local construction conditions |
| `dna_sequence` | Registered DNA sequence compound | How does the DNA base sequence matter? | Local construction conditions |
| `embedded_selection_passive` | Embedded selection-query passive | How does DNA determine which proteins are made by a cell? | Local construction conditions |
| `protein_production` | Biological protein-production vocabulary | How does DNA determine which proteins a cell produces? | Local construction conditions |
| `selection_identity` | Selection-query identity nominalization | How does DNA determine the identity of the proteins that a cell makes? | selection_set |
| `vertical_direction` | Vertical launch-direction normalization | A ball was thrown vertically upward. | Local construction conditions |
| `trajectory` | Physical motion-path vocabulary | What is the acceleration of a ball at the top of its trajectory? | Local construction conditions |
| `apex_location` | Trajectory endpoint/extremum realization | What is the acceleration of a ball at the highest point of its path? | Local construction conditions |
| `launch_scenario` | Launch-scenario framing | For a ball thrown straight up, what happens? | launch_condition |
| `why_ellipsis` | Bound elliptical explanation expansion | When a ball is thrown straight up, what is its acceleration, and what explains that acceleration? | Local construction conditions |
| `political_governance` | Political governance sense selection | What grievances against British governance mattered? | Local construction conditions |
| `motivational_prompt` | Motivational causative frame | The grievances prompted the colonies to declare independence. | Local construction conditions |
| `independence_declaration` | Performative declaration light verb | The colonies made a declaration of independence. | Local construction conditions |
| `year_unit` | Explicit year-unit realization | They acted in the year 1776. | Local construction conditions |
| `wh_subject_identification` | Wh-subject identification frame | What were the grievances against British rule that led the colonies to declare independence? | Local construction conditions |
| `significance_nominal` | Historical significance nominalization | The proclamation was of significance. | Local construction conditions |
| `declare_copula` | Declaration object-complement copula | Which people did it declare to be free? | Local construction conditions |
| `wh_np_passive` | Wh-NP predicative passive | Which enslaved people were actually declared free by it? | Local construction conditions |
| `wh_np_splitting` | Wh-NP coordinated-question splitting | Why was the proclamation significant? Which people did it declare free? | Local construction conditions |
| `driving_factors` | Driving-factor nominalization | What were the driving factors behind the industrialization of the country? | Local construction conditions |
| `process_head` | Industrialization process-head expansion | The rapid process of industrialization continued. | Local construction conditions |
| `causal_factor_passive` | Causal-factor interrogative passive | By what factors was the industrialization of the country driven? | Local construction conditions |
| `late_period` | Vague late-period realization | It mattered in the latter part of the 1800s. | Local construction conditions |
| `complex_temporal_fronting` | Complex date-period fronting | In the late 1800s, what happened? | event_time_scope |
| `institutional_possessive` | Institutional-event possessive alternation | How did the decision of the Supreme Court matter? | Local construction conditions |
| `event_year_modifier` | Named-event/year modifier alternation | The 1789 French Revolution mattered. | Local construction conditions |
| `legal_case_relation` | Legal-case relation expansion | The decision in the case of Brown v. Board of Education mattered. | Local construction conditions |
| `resolved_court_alias` | Resolved institutional alias | The U.S. Supreme Court decided. | us_supreme_court |
| `policy_compound` | Containment-policy noun compound | What was the containment policy? | Local construction conditions |
| `copular_embedding` | Coordinated/copular information-request embedding | Explain what the policy of containment was. | information_requests=True |
| `figurative_shape` | Figurative shaping light verb | How did it give shape to foreign policy? | Local construction conditions |
| `named_period` | Named historical-period realization | It mattered in the Cold War period. | Local construction conditions |
| `named_event_century` | Named-event century modifier | The 14th-century Black Death mattered. | Local construction conditions |
| `economy_reference` | Bound economy of-phrase | They studied European society and the economy of that society. | resolved_reference |
| `coordinated_passive` | Coordinated-patient interrogative passive | How were society and its economy reshaped by the event? | Local construction conditions |
| `importance_degree` | Importance-degree expansion | What were the most important causes? | Local construction conditions |
| `chief_cause` | Primary-cause question realization | What chiefly caused the revolution? | Local construction conditions |
| `causal_existential` | Past causal existential question | What main causes were there for the revolution? | Local construction conditions |
| `barrier_fall` | Barrier-collapse phrasal vocabulary | The Berlin Wall came down. | Local construction conditions |
| `collapse_significance` | Resolved significance-query nominalization | What was the significance of its collapse for the Soviet bloc? | significance_reading |
| `causal_bring_about` | Abstract causal lead-to frame | Ambition brings about downfall. | Local construction conditions |
| `title_character` | Literary role-description expansion | It caused the downfall of the character named in the title. | Local construction conditions |
| `author_work` | Validated author/work attribution | In Macbeth by Shakespeare, ambition matters. | authorship_relation |
| `scoped_literary_placement` | Clause-scoped literary-frame placement | How does Alice, in The Crucible, use irony? | Local construction conditions |
| `prefixed_embedding` | Prefixed literary-question embedding | In Shakespeare's Macbeth, explain how ambition leads to failure. | information_requests=True |
| `located_light` | Explicit physical-light location | The light located at the dock mattered. | Local construction conditions |
| `endpoint_location` | Spatial endpoint relative construction | The light where Daisy's dock ends mattered. | Local construction conditions |
| `wh_patient_passive` | Symbolic wh-patient passive | What is symbolized by the flag? | Local construction conditions |
| `symbolic_representation` | Symbolic representation verb/adverb frame | What does the flag represent symbolically? | Local construction conditions |
| `make_use_of` | Instrumental use light verb | How does Alice make use of examples? | Local construction conditions |
| `commentary_means` | Commentary-purpose means frame | How does Alice comment on politics using a story? | Local construction conditions |
| `purpose_fronting` | Controlled purpose fronting in questions | To comment on politics, how does Alice use a story? | Local construction conditions |
| `commentary_nominal` | Literary commentary nominalization | She wanted to provide commentary on politics. | Local construction conditions |
| `event_place` | Registered event/place name decomposition | The witch trials in Salem mattered. | event_location |
| `modified_uniqueness` | Modifier-aware numerical noun phrase | Draw at one vanishing point. | Local construction conditions |
| `participial_distributive` | Participially modified distributive noun phrase | Each receding line meets there. | Local construction conditions |
| `geometric_convergence` | Finite geometric convergence vocabulary | Draw in perspective, with lines converging at a point. | Local construction conditions |
| `drawing_light` | Drawing-event light verb | Make a drawing of a street. | Local construction conditions |
| `disjunctive_article` | Shared article distribution in disjunction | Draw a street or a hallway. | Local construction conditions |
| `hand_lettering` | Hand-lettering production-method expansion | Use lettering done by hand. | Local construction conditions |
| `combine_coordination` | Combine-with/coordinated argument alternation | It combines lettering and illustration. | Local construction conditions |
| `event_adjective_relative` | Coordinated event adjective-relative expansion | Design a poster for an event that is real or imagined. | event_classification; poster_relative_attachment when a following relative clause needs resolution |
| `design_light` | Design-event light verb | Create a design for a poster. | Local construction conditions |
| `poster_purpose` | Purpose-for poster expansion | Design a poster intended for an event. | poster_purpose |
| `cardinal_rendering` | Value-preserving cardinal rendering | Paint it 3 times. | Local construction conditions |
| `palette_medium` | Palette-medium construction | Paint it using warm colors. | Local construction conditions |
| `gray_tones` | Registered grayscale terminology | Paint it in gray tones. | Local construction conditions |
| `palette_ellipsis` | Palette-list verb ellipsis expansion | Paint the same still life three times: paint it once in warm colors, paint it once in cool colors and paint it once in shades of gray. | exhaustive_palette_list |
| `palette_category` | Palette-category expansion | Paint it in colors classified as warm. | palette_classification |
| `spatial_proximity` | Spatial proximity construction | Choose a tree close to your home. | Local construction conditions |
| `take_note` | Attention note-taking light verb | Choose a tree, taking note of any signs of life. | Local construction conditions |
| `sketch_means` | Sketching-to-depiction means frame | Choose a tree and depict its shape by sketching. | Local construction conditions |
| `imperative_splitting` | Controlled imperative coordination splitting | Choose a tree. Sketch its shape. | instruction_context |
| `tracking_light` | Observational tracking light verb | Keep track of the Moon every night. | Local construction conditions |
| `night_frequency` | Distributive night-frequency realization | Track the Moon on each night. | Local construction conditions |
| `coordinate_wh_expansion` | Shared-event coordinate-wh expansion | Track the Moon, noting when you saw it and where in the sky you saw it. | shared_observation_event |
| `adjunct_instructions` | Controlled observation-adjunct instructions | Track the Moon; while doing so, draw its shape and note when you saw it. | simultaneous_adjunct |
| `container_partition` | Complete two-container partition expansion | Plant bean seeds in two pots, one pot in sunlight and the other pot in shade. | two_container_partition |
| `measurement_light` | Measurement light verb | Plant bean seeds and take measurements of their growth every few days. | Local construction conditions |
| `vague_interval` | Vague measurement-interval realization | Measure it at intervals of a few days. | Local construction conditions |
| `measurement_duration` | Measurement-clause duration fronting | Plant bean seeds. Over three weeks, measure their growth every few days. | Local construction conditions |

## Proposal accounting

The JSON ledger includes all 105 `(schoolwork line, proposal position)` entries
and the capability implementing each one. To inspect one original case, find
its source line and the corresponding proposal position. No deferred or
unimplemented rows are counted as implemented.

A separate controlled audit produces one diagnostic witness per proposal. It
uses only the licenses required for that proposal (plus any explicitly required
attachment license), rather than globally enabling every assumption. The
schoolwork information-request setting is explicit.

```sh
.venv/bin/python scripts/audit_expansion_proposals.py \
  --output outputs/expansion_proposal_audit --example-licenses
```

All 105 examples have a reachable construction witness; generated witnesses
pass the current mechanical checks. The two kinds of support witness are marked
as support, not fictitious output edits. These are reachability and mechanical
checks, **not independent verification of meaning**. The audit's licenses are
for the original examples; do not apply them indiscriminately to arbitrary text.

## Quantity and sense safeguards

Written cardinals can alternate with digits only in the registered counted
constructions. If raw digit signatures differ, acceptance compares them after
that limited spelling normalization. Changed values remain rejected, as do
unsupported numeric-format changes. This is not a general numerical-reasoning
or unit-conversion system. Conservative false rejections can occur when several
quantity/ellipsis transformations interact.

The lexical layer now blocks the unvalidated political `rule → regulation`,
`growth → expansion`, and nonquantitative `rise → increase` substitutions.
Quantitative price/rate rises retain the increase alternative. Intransitive
phrasal alternatives are withheld in passive argument frames. Registered
biological selection clauses are preserved as interrogatives rather than
misread as restrictive relatives. Unresolved elliptical `and why?` is not
embedded into a malformed indirect question.

## Evaluation and limitations

```sh
.venv/bin/python -m pytest -q rephraser/tests tests
.venv/bin/python scripts/rewrite_lines.py data/prompts_schoolwork.txt \
  --output outputs/prompts_schoolwork_expanded --seed 0 --max-attempts 100 \
  --candidates 5 --skip-blank-lines --information-requests
```

The comparable seeded run retains the schoolwork information-request setting
and enables **no new named assumptions**. It changes all 60 entries, with 59
selected outputs using multiple recorded rule applications (previously 39).
Twenty of the 21 formerly single-rule outputs now use multiple applications.
The remaining default single-rule entry is line 7; its additional transformations
are reference/generic-process dependent and remain gated.

The earlier baseline and new outputs are retained separately. Coverage and
operation counts are not semantic accuracy. The rule families are deliberately
bounded, parser mistakes and lexical ambiguity remain possible, and the
mechanical checks are incomplete. There is no general WSD, NLI, equivalence
proof or LLM generation. More edits do not automatically mean better prose.
