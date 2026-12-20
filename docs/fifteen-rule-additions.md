# Fifteen implemented rule additions

The registry and implementation are in `rephraser/rephraser/additions.py`.
Every rule has positive, negative and disable-flag regression coverage in
`tests/test_fifteen_additions.py`. These are reusable source-span constructions,
not matches for complete schoolwork sentences.

| ID | Addition | Example / required conditions |
|---|---|---|
| `role_question` | Role-question nominalization | “What role does sleep play in learning?” → “What is the role of sleep in learning?” Explicit do-support frame; past preserved. |
| `appearance_predicate` | Appearance look → appear | “Leaves look green” → “Leaves appear green.” Requires an appearance adjective complement from the color vocabulary; excludes looking at something. |
| `density_comparative` | Analytic density comparative | “denser” → “more dense.” Comparative POS, or explicit copular/material frame when the parser mislabels the comparative. |
| `difference_question` | Difference → differ question | “What is the difference between X and Y?” → “How do X and Y differ?” Exactly two nominal arguments, present copular frame. |
| `shared_possessive` | Shared coordinated possessor | “an atom’s atomic number and mass number” → “the atomic number and mass number of an atom.” No independently possessed conjunct or quantified owner. |
| `strength_threshold` | Complementary strength threshold | “too weak to govern” → “not strong enough to govern.” Positive source with an infinitive; already-negated contexts blocked. |
| `institutional_young` | Institutional age phrase | “the young republic” → “the republic in its early years.” Institutional nouns/named-country frame, not young people or animals. |
| `example_including` | Exemplification marker | “thinkers such as Galileo” → “thinkers including Galileo.” Nominal example complement; names copied. |
| `intellectual_views` | Intellectual-topic PP | “earlier views of the universe” → “earlier views about the universe.” Cognitive modifiers and registered intellectual topics; excludes clear views of a garden. |
| `alliance_system` | Relational noun compound | “system of alliances” → “alliance system.” Preserves determiners and subsequent qualifiers. |
| `resultative_transform` | Abstract resultative verb | “turn a conflict into a war” → “transform a conflict into a war.” Explicit abstract object/result vocabulary; excludes steering a car into a driveway. |
| `symbolic_stand_for` | Symbolic representation | “What does the flag symbolize?” → “What does the flag stand for?” Verb frame, or explicit do-question/symbolic-subject recovery. |
| `musical_bridge` | Figurative bridge construction | “music bridged the periods” → “music formed a bridge between the periods.” Music subject and period object, with finite inflection preserved. |
| `material_instruction` | Material/instruction restructuring | “Sculpt a small animal from clay” → “Use clay to sculpt a small animal.” Positive art imperative, registered material, nominal object. |
| `explanation_request` | Indirect explanation request | “How did the board reject the proposal?” → “Explain how the board rejected the proposal.” Explicit information-request license, supported subject/verb structure, no unresolved question coordination or negation. |

## Integration and composition

The supplied engine attaches an additional source-token lattice to each sentence
when applicable. The original branch is path zero. Local edits compose with
nonoverlapping new edits and existing token-level lexical alternatives. Edits
covering the same source tokens remain competing alternatives. Whole-question
alternations compete with edits within that question rather than being blindly
applied to already rewritten text. Each rule application carries an
`addition:<ID>` operation label and participates in composed selection, random
sampling, identity checks and mechanical rejection/retry.

The new local branch copies original token spans and does not depend on a
successful whole-sentence clause plan. Explicit surface frames handle several
observed parser errors (e.g. nominal tags for bare “bridge” or “symbolize” after
question do-support). This is restricted construction recovery, not permission
to replace arbitrary nouns with verbs. Double-quoted/code spans are excluded.
Names and numbers in copied slots retain their original token provenance.

The six lexical additions respect `synonyms=False`. Any of the fifteen can be
disabled through `Paraphraser(disabled=[ID])` or the supplied CLI's `--disable`.
The explanation-request rule is **off by default**: enable it through
`information_requests=True` or `--information-requests`. Schoolwork questions
are interpreted as information requests in the evaluation below; no such
pragmatic license is inferred for arbitrary writing.

## Reproduce the evaluation

```sh
.venv/bin/python -m pytest -q rephraser/tests tests
.venv/bin/python scripts/rewrite_lines.py data/prompts_schoolwork.txt \
  --output outputs/prompts_schoolwork_15_rules --seed 0 \
  --max-attempts 100 --candidates 5 --skip-blank-lines --information-requests
```

Initial evaluation: 54/60 inputs changed, versus 42/60 previously. Twelve of
the eighteen formerly unchanged lines now have outputs; six remain unchanged.
All fifteen additions appear among the returned alternatives. Some additions
appear only in alternatives because the selected output uses a competing
construction. Outputs, alternatives, configuration, operation labels and retry
reports are retained in the evaluation directory.

Coverage is not semantic accuracy. Existing lexical sense, POS, question and
attachment errors in the supplied engine can still affect other candidate
paths. The new tests establish the specified positive/negative behaviors,
not unrestricted English equivalence. More aggressive composition remains
subject to the existing incomplete mechanical checks.
