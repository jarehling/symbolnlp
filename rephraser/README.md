# rephraser: a symbolic English paraphraser

`rephraser` rewrites English sentences in many different ways while keeping their meaning. It doesn't
use a neural text generator or a language model to write the output. Every rewrite comes from an
explicit, inspectable rule, and the system can tell you which rules produced each sentence.

```
$ python -m rephraser --explain -n 6 "John left because he was tired."

John left because he was tired.
  ≈ 15 rewrites encoded

  1. Since he was tired, John left.
       └ moved 'because he was tired' to front; because→since
  2. John was tired, so he left.
       └ 'because' clause → ', so'
  3. John was tired. As a result, he departed.
       └ 'because' clause → '. As a result,'; leave→depart
  ...
```

In output 2, the system moved the name "John" into the first clause and turned the other mention into
"he". Writing "He was tired, so John left" would have made the pronoun point forward. Complex
sentences reach thousands of options. The three-sentence paragraph used as the performance check
encodes about 5.3 million rewrites, and the run takes 1.6 s including model loading.

## How it works

```
text ─► spaCy dependency parse ─► clause analysis ─► transformation rules ─► paraphrase lattice ─► rank / sample ─► text
        (the only statistical     (zones + abstract     (voice, linking,       (AND/OR graph;         (cost, amount of
         component)                verb group)           datives, …)            path 0 = input)        change, diversity)
```

1. **Analysis** (`builder.py`). Each clause becomes a *plan*: ordered zones (front, subject, pre-verb,
   verb group, post-verb) around an abstract **verb group**. The verb group records tense, modal,
   perfect, progressive, passive, negation, contraction and finiteness, so it can be regenerated in
   any form ("had been carefully reviewed", "doesn't rain", "is being considered").
2. **Rules** (`rules.py`) rewrite plans. They compose, so a clause's variants are the cross-product of
   every rule that applies. Restructuring rules build whole-clause alternatives from sub-clauses, such
   as `because`→`so`, `but`→`although`, and reported speech.
3. **Realization** regenerates the surface form. It handles verb inflection, subject–verb agreement
   with the *new* subject, pronoun case (he→by him), a/an, comma placement and capitalization
   (`morphology.py`, `render.py`).
4. **Lattice** (`lattice.py`). Alternatives are stored as a shared AND/OR graph, so millions of
   rewrites fit in kilobytes. Any rewrite can be addressed by an integer: you can count exactly,
   enumerate in order, or sample.

### Safety principle: the round-trip check

For every clause, the identity plan is realized and compared with the original words. If the analysis
can't reproduce its input exactly, for example because of a parse error or a construction the rules
don't model, that clause falls back to passthrough, where only word-level synonyms are offered. The
system rewrites only structure it has shown it understands. Path 0 of every lattice is the input
sentence, and the test suite checks this for every sentence in `examples/`.

## Install and run

```bash
pip install -e .                       # needs spacy>=3.5
python -m spacy download en_core_web_sm

python -m rephraser "The board rejected the proposal yesterday."
python -m rephraser -n 20 --explain --style creative "..."
python -m rephraser --all --limit 500 "..."    # every rewrite, in lattice order
python -m rephraser --sample -n 10 --seed 3 "..."
python -m rephraser                            # interactive mode
```

Useful options:

| option | effect |
|---|---|
| `--style conservative \| balanced \| creative` | how far rewrites may drift (see *Costs and styles*) |
| `--disable voice,linking,…` | turn individual rules off (names listed in `--help`) |
| `--no-synonyms` | structural rewrites only |
| `--lexicon my_rules.txt` | add your own synonym/phrase rules (see *Extending*) |
| `--model en_core_web_trf` | use a more accurate spaCy parser, which means more sentences get full analysis |

### Python API

```python
from rephraser import Paraphraser

p = Paraphraser(style="balanced")
r = p.analyze("Although the committee had carefully reviewed the proposal, "
              "the board rejected it because the costs were too high.")
r.count                     # 3455 rewrites encoded
for q in r.best(10):        # ranked + diversified
    print(q.text, q.operations, q.cost)
r.sample(5, seed=1)         # random rewrites
list(r.iter_all(limit=50))  # exhaustive, in lattice order
r.get(1234)                 # random access by path index
```

## Rule inventory

| rule | example |
|---|---|
| active → passive (incl. ditransitive, particle verbs, relative clauses) | *The board rejected the plan* → *The plan was rejected by the board* |
| passive → active | *The city was destroyed by an earthquake* → *An earthquake destroyed the city* |
| agentless passive for generic agents | *Someone stole my bike* → *My bike was stolen* |
| dative alternation | *gave Mary the book* ↔ *gave the book to Mary* |
| particle shift | *picked up the box* ↔ *picked the box up* |
| adjunct movement (front / mid / end) | *Yesterday, she left* ↔ *She left yesterday*; *She carefully read it* ↔ *She read it carefully* |
| clause linking | *Y because X* → *X, so Y* / *X. As a result, Y*; *Although X, Y* → *X, but Y* / *X. However, Y* |
| coordination | *X, but Y* → *Although X, Y*; *X, and Y* → *X. Y.*; *X, so Y* → *Y because X* |
| `unless` ↔ `if … not` | *Unless it rains* ↔ *If it does not rain* |
| connective synonyms | because/since/as, although/though/even though, but/yet |
| converse verbs | *She sold the car to him* → *He bought the car from her*; *Apple owns it* ↔ *It belongs to Apple* |
| comparative converse | *Tom is taller than Jerry* → *Jerry is shorter than Tom* |
| negation ↔ antonym | *is not possible* ↔ *is impossible* (only for contradictory pairs) |
| light verbs | *decided to* ↔ *made a decision to*; *analyzed the data* ↔ *conducted an analysis of the data* |
| phrasal / prepositional verbs | *carried out* ↔ *conducted*; *dealt with* ↔ *handled* |
| existential *there* | *There is a cat on the mat* ↔ *A cat is on the mat* |
| extraposition | *It is important to remember* ↔ *To remember is important* |
| reported speech | *He said that X* → *According to him, X* |
| relative clauses | *who/that/which* swaps, dropping object relativizers, reduction (*the man who is standing* ↔ *the man standing*) |
| complementizer | *I think (that) he left* |
| infinitive ↔ gerund | *started to work* ↔ *started working* |
| possessive ↔ *of* | *the company's profits* ↔ *the profits of the company* |
| contractions | *didn't* ↔ *did not* |
| cleft (creative only) | *John broke it* → *It was John who broke it* |
| synonyms and multiword phrases | ~500 curated, condition-checked entries (740 alternatives), with inflection |

### Meaning safeguards built into the rules

- **Quantifier scope.** "Many patients did not take X" doesn't become "X was not taken by many
  patients". No passive is produced when negation or two quantifiers interact.
- **Coreference.** Reordered clauses swap a name and its pronoun, and a reordering is refused if a
  pronoun would precede a possible antecedent.
- **Ellipsis.** "He can't swim, but his sister can" is never reordered.
- **Double negatives.** "not unimportant" is never produced.
- **Context-checked synonyms.** *start→begin* is used only with an infinitive or intransitively;
  *big→large* is blocked in fixed phrases like *big brother*.
- **Tense recovery.** For tense-ambiguous verbs ("the book I *read*"), tense is taken from the
  surrounding context before re-inflecting.

## Costs and styles

Every rule option has a cost that reflects how much it shifts register or emphasis. Synonyms cost
0.1–0.35, passives 0.25 (0.4 with a pronoun agent), clefts 0.45. A style is a cost ceiling:

- **conservative:** options ≤ 0.2 (synonyms, adjunct movement, contractions, connectives)
- **balanced** (default): options ≤ 0.36 (adds voice, linking, converses, light verbs, …)
- **creative:** options ≤ 0.55 (adds clefts, stilted-but-valid passives, rarer forms)

`Result.best()` ranks rewrites by `amount of change − cost` and then applies maximal-marginal-relevance
selection so that the list is varied rather than ten near-copies.

## Extending

**Lexicon.** Rules are written in a small DSL (`rephraser/lexicon_data.py`). Pass extra rules with
`--lexicon file` or `Paraphraser(extra_lexicon=text)`:

```
[verbs]
assist ~ help ~ aid*0.2            # symmetric group; *cost = penalty for choosing that word
start{xcomp} > begin               # one-way, only when the source has an infinitive complement
[adjs]
big{!brother|deal|mistake} > large # blocked when the head noun is one of these
[phrases]
in order to > so as to*0.2, to*0.15
```

Conditions available: `trans`, `intrans`, `xcomp`, `noxcomp`, `ccomp`, `comp`, `noiobj`,
`nooprd`, `prep:X`, `noprep:X`, `pred`, `attr`, `num`, `head=a|b`, `!a|b`, `nochild`,
`subjhuman`, `subjnonhuman`.

**New rules.** A plan step is a function `step(builder, plan, analysis) -> [Plan]`. Copy the plan,
rearrange its zones or change its verb group, call `q.add(label, cost)`, and add the function to
`STEPS` in `rules.py`. Realization, agreement, the lattice and ranking come for free.

## Limitations

- **Parser quality.** spaCy's dependency parser is the only statistical component, and its errors
  limit coverage. The round-trip check keeps parse errors from producing broken sentences, but
  affected clauses get only synonyms. `en_core_web_trf` parses noticeably better than the default
  small model. The analyzer reads a plain dependency tree, so a hand-written grammar could replace
  spaCy for a fully rule-based pipeline.
- **Synonym sense.** Synonym choice is condition-based, not true word-sense disambiguation. The
  lexicon is deliberately conservative as a result.
- **Unsupported constructions.** Questions, inverted sentences ("Not only did he…"), `get`-passives
  and similar constructions are passed through with word-level changes only.
- **Coreference.** Pronoun handling uses agreement heuristics, not a coreference model.
- **Language.** English only.

## Tests

```bash
pytest -q        # morphology, path-0 identity over all example corpora, expected and forbidden rewrites
python examples/evaluate.py examples/hard.txt 8    # eyeball ranked output for a corpus
```
