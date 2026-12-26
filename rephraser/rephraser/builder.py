"""Analysis (spaCy tree -> clause plans) and realisation (plans -> lattice).

The builder walks a dependency tree.  Every finite or non-finite clause is
analysed into a *plan*: ordered zones of constituents around an abstract verb
group (tense, aspect, voice, modality, negation).  Transformation rules
(``rules.py``) rewrite plans; the realiser regenerates surface text from
them, re-inflecting verbs and re-computing agreement and pronoun case.

Safety principle: the identity plan of every clause is realised and compared
with the original words.  If the analysis cannot reproduce the input exactly,
the clause falls back to "passthrough" (word-level synonyms only), so a parse
the rules do not understand never produces a mangled sentence.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from . import lexicon_data as D
from .lattice import EMPTY, Alt, Lit, Node, Seq, Tok, alt, decode, lit
from .lexicon import Lexicon, Rule
from .morphology import (PRONOUN_FEATS, REFLEXIVES, TAG_TO_FORM, finite, inflect_like,
                         pronoun_case, verb_form)

SUBJ_DEPS = {"nsubj", "nsubjpass", "csubj", "csubjpass", "expl"}
NAME_ENTS = {"PERSON", "ORG", "GPE", "LOC", "FAC", "PRODUCT", "WORK_OF_ART", "EVENT",
             "NORP", "LAW", "LANGUAGE"}
CLAUSE_DEPS = {"advcl", "ccomp", "relcl", "conj", "acl", "xcomp", "csubj", "pcomp", "ROOT"}
MODAL_NORM = {"'ll": "will", "wo": "will", "ca": "can", "'d": "would", "sha": "shall"}
AUX_EXPAND = {"'re": "are", "'m": "am", "'ve": "have", "'ll": "will"}
NEG_CONTRACT = {"will": "wo", "can": "ca", "shall": "sha"}
CONTRACTIBLE = {"do", "does", "did", "is", "are", "was", "were", "has", "have", "had",
                "will", "would", "can", "could", "should", "must", "shall"}
NEGATIVE_WORDS = {"never", "no", "nobody", "nothing", "none", "nowhere", "neither", "nor",
                  "hardly", "barely", "scarcely", "without"}
NOPASS_ALTS = {"lead to", "result in", "go into", "look like", "come back", "go on",
               "pass away", "rely on", "depend on", "get"}
ROLE_OF = {"nsubj": "subj", "nsubjpass": "subj", "csubj": "subj", "csubjpass": "subj",
           "expl": "subj", "dobj": "dobj", "prt": "prt", "attr": "attr", "acomp": "acomp",
           "oprd": "oprd", "xcomp": "xcomp", "ccomp": "ccomp", "agent": "agent",
           "prep": "prep", "advcl": "advcl", "advmod": "advmod", "npadvmod": "npadvmod",
           "cc": "cc", "conj": "conj", "punct": "punct", "neg": "neg"}
ARG_ROLES = {"dobj", "iobj", "dative", "prt", "attr", "acomp", "oprd", "agent"}


@dataclass
class Config:
    max_option_cost: float = 0.36       # rules costlier than this are not generated
    max_plan_cost: float = 0.9          # cap on combined structural cost per clause
    max_plans: int = 400                # per clause, to bound pathological sentences
    synonyms: bool = True
    disabled: frozenset = frozenset()   # names of rules to switch off
    information_requests: bool = False # explicit information-request conversion license
    assumptions: frozenset = frozenset()

    @classmethod
    def for_style(cls, style: str) -> "Config":
        if style == "conservative":
            return cls(max_option_cost=0.2, max_plan_cost=0.4)
        if style == "creative":
            return cls(max_option_cost=0.55, max_plan_cost=1.4)
        return cls()


@dataclass(eq=False)
class Item:
    role: str
    tok: object = None
    node: Optional[Node] = None
    zone: str = "post"
    mobility: frozenset = frozenset()
    kind: str = ""
    lead: bool = False
    trail: bool = False
    case: Optional[str] = None
    variant: dict = field(default_factory=dict)
    moved: bool = False


@dataclass
class VG:
    lemma: str
    main: object = None
    tense: Optional[str] = None
    modal: Optional[str] = None
    perfect: bool = False
    progressive: bool = False
    passive: bool = False
    negated: bool = False
    neg_tok: object = None
    emph_do: bool = False
    nonfinite: Optional[str] = None      # 'to' | 'ing' | 'en' | 'bare'
    to_tok: object = None
    orig_roles: tuple = ()
    orig_toks: tuple = ()
    choices: Optional[list] = None       # explicit main-verb lemma choices
    syn: bool = True


@dataclass
class Plan:
    mark: Optional[Item]
    rel: Optional[Item]
    front: list
    subj: Optional[Item]
    prevg: list
    vg: Optional[VG]
    mid: list
    post: list
    labels: list = field(default_factory=list)
    cost: float = 0.0
    feats: Optional[tuple] = None        # agreement features when subject changed
    agree_changed: bool = False
    tags: set = field(default_factory=set)

    def copy(self) -> "Plan":
        p = copy.copy(self)
        p.front, p.prevg, p.mid, p.post = list(self.front), list(self.prevg), list(self.mid), list(self.post)
        p.labels = list(self.labels)
        p.tags = set(self.tags)
        p.vg = copy.copy(self.vg) if self.vg else None
        return p

    def add(self, label: str, cost: float) -> "Plan":
        self.labels.append(label)
        self.cost += cost
        return self

    def find(self, role: str, zone: str = "post") -> Optional[Item]:
        for it in getattr(self, zone):
            if it.role == role:
                return it
        return None


@dataclass
class Analysis:
    v: object
    kind: str
    exclude: frozenset
    plan: Plan
    antecedent: object = None
    restrictive: bool = True
    rel_role: Optional[str] = None
    vp_conj: bool = False
    rigid: bool = False
    negative_polarity: bool = False
    variant: dict = field(default_factory=dict)


class Builder:
    def __init__(self, doc, lex: Lexicon, cfg: Config):
        self.doc = doc
        self.lex = lex
        self.cfg = cfg
        from .query_frames import recovered_verbs, embedded_selections
        self._recovered_verbs = recovered_verbs(doc)
        self._selection_ranges = embedded_selections(doc)
        self._clause_cache: Dict[tuple, Optional[Node]] = {}
        self._span_cache: Dict[tuple, Node] = {}
        self._analysis_cache: Dict[tuple, Optional[Analysis]] = {}
        self._verified: Dict[tuple, bool] = {}
        self.finals: set = set()   # sentence-final punctuation, emitted at sentence level
        from . import rules  # late import (rules uses Builder types)
        self.rules = rules

    # ================================================================== tokens
    def tok(self, t, text: Optional[str] = None) -> Tok:
        is_art = t.lower_ in ("a", "an") and t.dep_ == "det"
        return Tok(t.text if text is None else text, t.i, is_art)

    def ok(self, cost: float) -> bool:
        return cost <= self.cfg.max_option_cost + 1e-9

    def word(self, t, text: Optional[str] = None) -> Node:
        base = Lit([self.tok(t, text)])
        if text is not None or not self.cfg.synonyms:
            return base
        alts = self.lexical_alts(t)
        if not alts:
            return base
        opts = [(base, None, 0.0)]
        for s, c in alts:
            opts.append((lit(s), f"{t.text}→{s}", c))
        return Alt(opts, "lex")

    def blocked(self, t) -> bool:
        if t.ent_type_ in NAME_ENTS or t.tag_ in ("NNP", "NNPS"):
            return True
        if t.dep_ == "compound" or any(c.dep_ == "compound" for c in t.children):
            return True
        if t.is_punct or t.like_num:
            return True
        return False

    def lexical_alts(self, t, lemma: Optional[str] = None, tag: Optional[str] = None,
                     ctx=None) -> List[Tuple[str, float]]:
        """Inflected synonyms for token ``t`` (optionally re-targeted to another tag)."""
        if any(a<=t.i<z for a,z in self._selection_ranges):return []
        proof=self._recovered_verbs.get(t.i)
        if not proof and self.blocked(t):
            return []
        pos = 'VERB' if proof else t.pos_
        if pos == "AUX":
            return []
        if pos == "VERB" and any(c.dep_ == "prt" for c in t.children):
            return []
        table = self.lex.table_for_pos(pos)
        lem = (lemma or (proof[0] if proof else t.lemma_)).lower()
        tag = tag or (proof[1] if proof else t.tag_)
        if lemma is None and tag in ("JJ", "RB", "NN") and t.lower_ != lem:
            return []  # surface/lemma mismatch the tag doesn't explain ("sooner"/RB)
        out: List[Tuple[str, float]] = []
        seen = {t.lower_}
        for rule in table.get(lem, []):
            if not self._cond_ok(ctx or t, rule.conds):
                continue
            for a, c in rule.alts:
                if not self.ok(c):
                    continue
                form = self._inflect(a, tag, pos)
                if not self._lexical_allowed(t,lem,a):continue
                if form and form.lower() not in seen:
                    seen.add(form.lower())
                    out.append((form, c))
        return out

    def _lexical_allowed(self,t,lem,a):
        # These aliases have no validated equivalent sense in these frames.
        if (lem,a) in {('town','city'),('city','town'),('approve','accept'),('road','route'),('price','cost'),('cost','price')}:return False
        if lem=='odd' and t.head.lemma_.lower() in {'integer','number','digit'}:return False
        if lem=='many' and t.i>0 and self.doc[t.i-1].lower_ in {'how','so','too','as'}:return False
        if lem=='job' and a=='position' and not any(x.lemma_.lower() in {'employee','employer','salary','career','hiring','vacancy','employment'} for x in self.doc):return False
        if lem=='help' and a=='assist' and any(c.dep_=='dobj' and c.right_edge.i+1<len(self.doc) and self.doc[c.right_edge.i+1].tag_=='VB' for c in t.children):return False
        if lem=='help' and a=='assist' and any(c.dep_=='dobj' and any(x.dep_=='compound' for x in c.children) for c in t.children):return False
        if lem=='help' and a=='assistance' and t.i+1<len(self.doc) and self.doc[t.i+1].lower_=='desk':return False
        if lem=='help' and a=='assist' and any(c.dep_ in {'xcomp','ccomp'} and c.tag_=='VB' and not any(x.tag_=='TO' for x in c.children) for c in t.children):return False
        if lem=='show' and a=='demonstrate' and (any(c.dep_=='dative' for c in t.children) or (any(c.dep_=='dobj' for c in t.children) and any(c.tag_ in {'WP','WRB'} for c in t.subtree))):return False
        if t.lemma_.lower()=='growth' and a=='expansion':return False
        if lem=='similar' and a=='alike' and any(x.lower_=='to' for x in t.children):return False
        if lem=='cook' and a=='prepare':
            objects=[x for x in t.children if x.dep_=='dobj']
            if not any(x.lemma_.lower() in {'food','meal','dinner','lunch','breakfast','rice','pasta','soup','meat','fish','vegetable','egg','potato','chicken'} for x in objects):return False
        if lem=='start' and any(x.lower_=='with' for x in t.children):return False
        if lem=='indicate' and t.dep_=='ROOT' and t.tag_=='VB' and not any(x.dep_=='nsubj' for x in t.children):return False
        if a in NOPASS_ALTS and any(c.dep_ in {'auxpass','nsubjpass'} for c in t.children):return False
        if t.lower_=='rule' and a=='regulation' and any(x.lower_ in {'british','colonial','imperial','colonies'} for x in self.doc):return False
        if t.lemma_.lower()=='rise' and a=='increase':
            quantitative={'price','rate','temperature','population','number','level','cost','profit','output','quantity','salary','wage','degree'}
            anchors=[c for c in t.children if c.dep_ in {'nsubj','poss'}]
            anchors += [x for c in t.children if c.lower_ in {'in','of'} for x in c.children if x.dep_=='pobj']
            if not any(x.lemma_.lower() in quantitative for x in anchors):return False
        return True

    def _inflect(self, lemma: str, tag: str, pos: str) -> str:
        if pos == "VERB" and tag in TAG_TO_FORM:
            return verb_form(lemma, TAG_TO_FORM[tag])
        if pos == "NOUN" and tag in ("NNS",):
            return inflect_like(lemma, tag)
        if pos == "ADJ" and tag in ("JJR", "JJS"):
            if " " in lemma:
                return ""
            return inflect_like(lemma, tag)
        if pos == "ADV" and tag in ("RBR", "RBS"):
            return ""  # "sooner" has no single-word synonym we can inflect
        return lemma

    def _cond_ok(self, t, conds: Sequence[str]) -> bool:
        kids = list(t.children)
        deps = {c.dep_ for c in kids}
        for c in conds:
            if c == "trans" and "dobj" not in deps:
                return False
            if c == "intrans" and ({"dobj", "dative", "xcomp", "ccomp", "attr", "acomp", "oprd"} & deps):
                return False
            if c == "xcomp" and "xcomp" not in deps:
                return False
            if c == "noxcomp" and "xcomp" in deps:
                return False
            if c == "ccomp" and "ccomp" not in deps:
                return False
            if c == "comp" and not ({"acomp", "attr", "xcomp", "ccomp", "oprd"} & deps):
                return False
            if c == "noiobj" and "dative" in deps:
                return False
            if c == "nooprd" and "oprd" in deps:
                return False
            if c == "noprt" and "prt" in deps:
                return False
            if c.startswith("prep:") and not any(k.dep_ == "prep" and k.lower_ == c[5:] for k in kids):
                return False
            if c.startswith("noprep:") and any(k.dep_ == "prep" and k.lower_ == c[7:] for k in kids):
                return False
            if c == "pred" and not self._predicative(t):
                return False
            if c == "attr" and not (t.dep_ in ("amod", "det") or (t.dep_ == "conj" and t.head.dep_ == "amod")):
                return False
            if c == "num" and not (t.head.like_num or t.head.tag_ == "CD" or any(k.like_num for k in t.head.children if k.dep_ == "nummod")):
                return False
            if c == "nochild" and kids:
                return False
            if c in ("subjhuman", "subjnonhuman"):
                subj = next((k for k in kids if k.dep_ in ("nsubj", "nsubjpass")), None)
                human = subj is not None and (self.is_person(subj) or self.is_org(subj))
                if (c == "subjhuman") != human:
                    return False
            if c.startswith("head=") and t.head.lemma_.lower() not in c[5:].split("|"):
                return False
            if c.startswith("!"):
                bad = set(c[1:].split("|"))
                anchor = t.head if t.pos_ in ("ADJ", "ADV") else t
                words = {anchor.lemma_.lower(), anchor.lower_}
                if t.pos_ == "VERB":
                    words = {k.lemma_.lower() for k in kids if k.dep_ == "dobj"}
                if t.pos_ == "NOUN":
                    words = {k.lower_ for k in t.subtree}
                if words & bad:
                    return False
        return True

    def _predicative(self, t) -> bool:
        x = t
        while x.dep_ == "conj":
            x = x.head
        return x.dep_ in ("acomp", "attr", "oprd") or (x.dep_ == "ROOT" and x.pos_ == "ADJ")

    # ================================================================== spans
    def span(self, t, skip: frozenset = frozenset(), overrides: Optional[dict] = None) -> Node:
        key = (t.i, skip, tuple(sorted((overrides or {}).items())))
        if key in self._span_cache:
            return self._span_cache[key]
        items: list = []
        self._constituent(t, items, skip, overrides or {}, top=True)
        node = self._items_to_node(items, overrides or {})
        self._span_cache[key] = node
        return node

    def flat_node(self, t, skip: frozenset = frozenset(), overrides: Optional[dict] = None) -> Node:
        """Words of t's subtree in order, without treating t itself as a clause."""
        items: list = []
        self._flat(t, items, skip, overrides or {})
        return self._items_to_node(items, overrides or {})

    def _flat(self, t, out: list, skip, overrides):
        for c in t.lefts:
            if c.i not in skip and c.i not in self.finals:
                self._constituent(c, out, skip, overrides)
        out.append(t)
        for c in t.rights:
            if c.i not in skip and c.i not in self.finals:
                self._constituent(c, out, skip, overrides)

    def _constituent(self, t, out: list, skip, overrides, top: bool = False):
        if t.pos_ in ("VERB", "AUX") and t.dep_ in CLAUSE_DEPS and not overrides:
            node = self.clause(t)
            if node is not None:
                out.append(node)
                return
        if t.pos_ in ("NOUN", "PROPN") and not overrides:
            node = self.rules.np_variants(self, t, skip)
            if node is not None:
                out.append(node)
                return
        self._flat(t, out, skip, overrides)

    def _items_to_node(self, items: list, overrides: dict) -> Node:
        parts: List[Node] = []
        i = 0
        n = len(items)
        while i < n:
            x = items[i]
            if isinstance(x, Node):
                parts.append(x)
                i += 1
                continue
            # multiword phrase match over a run of plain tokens
            matched = False
            if self.cfg.synonyms and not overrides:
                for L in range(min(self.lex.max_phrase_len, n - i), 1, -1):
                    run = items[i:i + L]
                    if any(isinstance(r, Node) for r in run):
                        continue
                    key = " ".join(r.lower_ for r in run)
                    rules = self.lex.phrases.get(key)
                    if not rules:
                        continue
                    nxt = items[i + L] if i + L < n and not isinstance(items[i + L], Node) else None
                    opts = [(Lit([self.tok(r) for r in run]), None, 0.0)]
                    for rule in rules:
                        if not self._phrase_cond(rule.conds, nxt):
                            continue
                        for a, c in rule.alts:
                            if self.ok(c):
                                opts.append((lit(a), f"{key}→{a}", c))
                    if len(opts) > 1:
                        parts.append(Alt(opts, "lex"))
                        i += L
                        matched = True
                        break
            if matched:
                continue
            if x.i in overrides:
                parts.append(Lit([self.tok(x, overrides[x.i])]))
            elif x.pos_ in ("NOUN", "VERB", "ADJ", "ADV") and not overrides:
                parts.append(self.word(x))
            else:
                parts.append(Lit([self.tok(x)]))
            i += 1
        return Seq(parts)

    def _phrase_cond(self, conds, nxt) -> bool:
        for c in conds:
            if c.startswith("next:") and (nxt is None or nxt.tag_ != c[5:]):
                return False
            if c.startswith("nextpos:") and (nxt is None or nxt.pos_ != c[8:]):
                return False
            if c.startswith("notnext:") and nxt is not None and nxt.lower_ == c[8:]:
                return False
            if c.startswith("notnextpos:") and nxt is not None and nxt.pos_ in (c[11:], "AUX"):
                return False
        return True

    def np(self, t, case: Optional[str] = None) -> Node:
        """A noun phrase, with personal pronouns (and coordinated ones) in ``case``."""
        if case is None:
            return self.span(t)
        overrides = {}
        x_list = [t] + [c for c in t.subtree if c.dep_ == "conj" and c.tag_ == "PRP"]
        for x in x_list:
            if x.tag_ == "PRP":
                new = pronoun_case(x.text, case)
                if new.lower() != x.lower_:
                    overrides[x.i] = new
        if not overrides:
            return self.span(t)
        if len(list(t.subtree)) == 1:
            return Lit([self.tok(t, overrides[t.i])])
        return self.span(t, overrides=overrides)

    # ================================================================ features
    def features(self, t) -> Tuple[int, str]:
        """(person, number) of the NP headed by t."""
        low = t.lower_
        if t.tag_ in ("WDT", "WP") or (low == "that" and t.dep_ in ("nsubj", "nsubjpass")):
            ante = self.antecedent(t)
            if ante is not None:
                return self.features(ante)
        conj_and = [c for c in t.children if c.dep_ == "conj"]
        if conj_and and any(c.dep_ == "cc" and c.lower_ == "and" for c in t.children):
            persons = [PRONOUN_FEATS.get(x.lower_, (3, "sg"))[0] for x in [t] + conj_and]
            return (min(persons), "pl")
        if low in PRONOUN_FEATS and t.pos_ in ("PRON", "DET", "NOUN", "ADJ", "NUM"):
            p, n = PRONOUN_FEATS[low]
            if low in ("some", "most", "all") and any(c.dep_ == "prep" and c.lower_ == "of" for c in t.children):
                return self._of_feats(t) or (p, n)
            return (p, n)
        lem = t.lemma_.lower()
        if lem in ("lot", "lots", "majority", "plenty", "rest", "half", "number", "bunch", "couple", "percent", "percentage"):
            f = self._of_feats(t)
            if f and not (lem == "number" and any(c.lower_ == "the" for c in t.children)):
                return f
        if any(c.dep_ == "det" and c.lower_ in ("a", "an", "one", "each", "every", "this", "that", "another")
               for c in t.children):
            return (3, "sg")
        if t.tag_ in ("NNS", "NNPS"):
            return (3, "pl")
        if t.tag_ == "CD":
            return (3, "sg") if low in ("one", "1") else (3, "pl")
        if t.pos_ == "VERB":  # clausal subject
            return (3, "sg")
        return (3, "sg")

    def is_verified(self, v, exclude=frozenset()) -> bool:
        extra = {f for f in self.finals if self.doc[f].head.i == v.i}
        ex = frozenset(set(exclude) | extra)
        self.clause(v, ex)
        return bool(self._verified.get((v.i, ex)))

    def _of_feats(self, t):
        for c in t.children:
            if c.dep_ == "prep" and c.lower_ == "of":
                for g in c.children:
                    if g.dep_ == "pobj":
                        return self.features(g)
        return None

    def antecedent(self, rel_tok):
        v = rel_tok.head
        while v is not None and v.dep_ != "relcl" and v.head.i != v.i:
            v = v.head
        if v is not None and v.dep_ == "relcl":
            return v.head
        return None

    def is_person(self, t) -> bool:
        if t.ent_type_ == "PERSON":
            return True
        if t.tag_ == "PRP":
            return t.lower_ in ("he", "him", "she", "her", "i", "me", "we", "us", "you", "they", "them")
        return t.lemma_.lower() in D.PERSON_NOUNS

    def is_org(self, t) -> bool:
        return t.ent_type_ in ("ORG", "NORP") or t.lemma_.lower() in D.ORG_NOUNS

    def is_time(self, t) -> bool:
        if t.ent_type_ in ("DATE", "TIME"):
            return True
        if t.lemma_.lower() in D.TIME_NOUNS or t.lower_ in D.TIME_NOUNS:
            return bool(list(t.children)) or t.tag_ == "NNP" or t.lower_ in (
                "yesterday", "today", "tomorrow", "tonight", "noon", "midnight", "dawn", "dusk")
        return False

    # ================================================================ clauses
    def clause(self, v, exclude: frozenset = frozenset(), **variant) -> Optional[Node]:
        vkey = tuple(sorted((k, (x.i if hasattr(x, "i") else x)) for k, x in variant.items()))
        extra = {f for f in self.finals if self.doc[f].head.i == v.i}
        if extra - set(exclude):
            exclude = frozenset(set(exclude) | extra)
        key = (v.i, exclude, vkey)
        if key in self._clause_cache:
            return self._clause_cache[key]
        self._clause_cache[key] = None  # recursion guard
        node = self._build_clause(v, exclude, variant)
        self._clause_cache[key] = node
        return node

    def _passthrough(self, v, exclude) -> Node:
        items: list = []
        self._flat(v, items, exclude, {})
        return self._items_to_node(items, {})

    def _build_clause(self, v, exclude, variant) -> Optional[Node]:
        if any(a<=v.i<z for a,z in self._selection_ranges):
            return None if variant else self._passthrough(v, exclude)
        if variant:
            self.clause(v, exclude)
            if not self._verified.get((v.i, exclude)):
                return None
        a = self.analyze(v, exclude)
        if a is None:
            return None if variant else self._passthrough(v, exclude)
        if variant:
            a = self._apply_variant(a, variant)
            if a is None:
                return None
        plans = self.rules.generate_plans(self, a)
        opts = []
        for i, p in enumerate(plans):
            node = self.realize(p, a)
            if node is None:
                if i == 0:
                    return None if variant else self._passthrough(v, exclude)
                continue
            label = "; ".join(p.labels) if p.labels else None
            opts.append((node, label, p.cost))
        if not variant:
            # identity round-trip check
            toks, _, _ = decode(opts[0][0], 0)
            got = [t.text.lower() for t in toks]
            want = [t.lower_ for t in self._covered(v, exclude)]
            if got != want:
                return self._passthrough(v, exclude)
            self._verified[(v.i, exclude)] = True
            opts.extend(self.rules.restructure(self, a))
        return alt(opts, "struct")

    # ================================================================ sentence
    def sentence(self, sent) -> Node:
        root = sent.root
        toks = list(sent)
        final = None
        if toks and toks[-1].is_punct and toks[-1].text in (".", "!", "?", "…"):
            final = toks[-1]
            self.finals.add(final.i)
        excl = frozenset({final.i}) if final is not None and final.head.i == root.i else frozenset()
        node = None
        if not any(t.text == "?" for t in toks):
            node = self.rules.sentence_level(self, root, excl)
            if node is None:
                node = self.clause(root, excl)
        else:
            node = self._passthrough(root, excl)
        covered = {t.i for t in root.subtree}
        stray = [t for t in toks if t.i not in covered]
        if stray:  # parse fragments outside the root subtree: keep the sentence verbatim-ish
            return self._items_to_node(toks, {})
        parts = [node]
        if final is not None:
            parts.append(Lit([self.tok(final)]))
        return Seq(parts)

    def _covered(self, v, exclude) -> list:
        drop = set(self.finals)
        for e in exclude:
            et = self.doc[e]
            drop.update(x.i for x in et.subtree)
        return [t for t in v.subtree if t.i not in drop]

    def kind_of(self, v) -> str:
        d = v.dep_
        if d == "ROOT":
            return "main"
        if d == "conj":
            return "conj" if any(c.dep_ in SUBJ_DEPS for c in v.children) else "vpconj"
        if d in ("advcl", "ccomp", "relcl", "acl", "xcomp"):
            return d
        return "other"

    def analyze(self, v, exclude: frozenset) -> Optional[Analysis]:
        key = (v.i, exclude)
        if key in self._analysis_cache:
            a = self._analysis_cache[key]
            return copy.copy(a) if a else None
        a = self._analyze(v, exclude)
        self._analysis_cache[key] = a
        return copy.copy(a) if a else None

    def _analyze(self, v, exclude) -> Optional[Analysis]:
        doc = self.doc
        kind = self.kind_of(v)
        if kind == "other":
            return None
        kids = [c for c in v.children if c.i not in exclude]
        for c in kids:
            idx = [t.i for t in c.subtree]
            if max(idx) - min(idx) + 1 != len(idx):
                return None
        covered = self._covered(v, exclude)
        if not covered:
            return None
        cov_lo = covered[0].i

        auxes = sorted([c for c in kids if c.dep_ in ("aux", "auxpass")], key=lambda x: x.i)
        if any(x.i > v.i for x in auxes):
            return None
        to_tok = None
        if auxes and auxes[0].tag_ == "TO":
            to_tok = auxes[0]
            auxes = auxes[1:]
        if any(x.tag_ == "TO" for x in auxes):
            return None
        negs = [c for c in kids if c.dep_ == "neg"]
        neg_tok = None
        never_toks = [n for n in negs if n.lower_ not in ("not", "n't")]
        real_negs = [n for n in negs if n.lower_ in ("not", "n't")]
        if len(real_negs) > 1:
            return None
        if real_negs:
            neg_tok = real_negs[0]
        if neg_tok is not None:
            if neg_tok.i > v.i and not (v.lemma_ == "be" and not auxes and neg_tok.i == v.i + 1):
                return None
            if to_tok is not None and neg_tok.i > to_tok.i:
                return None

        # ---- verb group roles
        elems = auxes + [v]
        roles = []
        modal = None
        for k, e in enumerate(elems[:-1]):
            nxt = elems[k + 1]
            low = e.lower_
            lem = e.lemma_.lower()
            if e.tag_ == "MD":
                if roles:
                    return None
                roles.append("modal")
                modal = MODAL_NORM.get(low, low)
            elif lem == "do" or low in ("do", "does", "did"):
                roles.append("do")
            elif nxt.lower_ == "been" or (lem == "have" and nxt.tag_ == "VBN"):
                roles.append("perf")
            elif lem == "be" or low in ("'s", "'re", "'m", "is", "are", "am", "was", "were", "be", "been", "being"):
                if nxt.tag_ == "VBG":
                    roles.append("prog")
                elif nxt.tag_ == "VBN" or e.dep_ == "auxpass":
                    if low == "'s" and e.dep_ != "auxpass" and nxt.tag_ == "VBN":
                        roles.append("perf")
                    else:
                        roles.append("pass")
                else:
                    return None
            elif lem == "have" or low in ("'ve", "has", "have", "had", "'d"):
                roles.append("perf")
            else:
                return None  # get-passive, used to, etc.
        order = {"modal": 0, "do": 0, "perf": 1, "prog": 2, "pass": 3}
        seq = [order[r] for r in roles]
        if seq != sorted(seq) or len(set(seq)) != len(seq):
            return None
        if "do" in roles and len(roles) > 1:
            return None
        roles.append("main")

        first = elems[0]
        nonfinite = None
        tense = None
        subj_kids = [c for c in kids if c.dep_ in SUBJ_DEPS]
        if len(subj_kids) > 1:
            return None
        subj = subj_kids[0] if subj_kids else None
        if to_tok is not None:
            nonfinite = "to"
        elif modal:
            tense = None
        elif first.tag_ in ("VBD",):
            tense = "past"
        elif first.tag_ in ("VBZ", "VBP"):
            tense = "present"
        elif first.tag_ == "VBN" and len(elems) == 1:
            if subj is not None:
                tense = "past"
            else:
                nonfinite = "en"
        elif first.tag_ == "VBG" and len(elems) == 1 and subj is None:
            nonfinite = "ing"
        elif first.tag_ == "VB":
            if subj is None and kind == "main":
                nonfinite = "bare"  # imperative
            elif subj is None:
                nonfinite = "bare"
            else:
                return None  # subjunctive / unusual
        else:
            return None
        if subj is None and nonfinite is None and kind not in ("vpconj",):
            if kind == "relcl":
                pass
            else:
                return None
        if kind == "vpconj" and nonfinite is None and tense is None and not modal:
            return None

        if tense is not None and len(elems) == 1 and v.lemma_.lower() != "be":
            lem0 = v.lemma_.lower()
            if v.lower_ == verb_form(lem0, "past") == verb_form(lem0, "base"):
                # "read", "put", "cut": tense is invisible; infer it
                if subj is not None and self.features(subj) == (3, "sg"):
                    tense = "past"
                else:
                    tense = self._context_tense(v) or tense
        vg = VG(lemma=v.lemma_.lower(), main=v, tense=tense, modal=modal,
                perfect="perf" in roles, progressive="prog" in roles, passive="pass" in roles,
                negated=neg_tok is not None, neg_tok=neg_tok, emph_do=("do" in roles and neg_tok is None),
                nonfinite=nonfinite, to_tok=to_tok, orig_roles=tuple(roles), orig_toks=tuple(elems))
        if v.lemma_.lower() == "be" and v.pos_ == "AUX" and len(elems) == 1:
            vg.lemma = "be"

        # ---- mark / relativizer
        marks = [c for c in kids if c.dep_ == "mark"]
        mark = None
        if marks:
            if len(marks) > 1 or marks[0].left_edge.i != cov_lo:
                return None
            mark = marks[0]
        rel_tok = None
        rel_role = None
        rigid = False
        antecedent = None
        restrictive = True
        if kind in ("relcl", "acl"):
            antecedent = v.head
            prev = doc[cov_lo - 1] if cov_lo > 0 else None
            restrictive = not (prev is not None and prev.text == ",")
        if kind == "relcl":
            f = covered[0]
            if f.tag_ in ("WDT", "WP", "WP$", "WRB") or f.lower_ == "that":
                rel_tok = f
                if f.head.i == v.i and f.dep_ in ("nsubj", "nsubjpass"):
                    rel_role = "subj"
                elif f.head.i == v.i and f.dep_ == "dobj":
                    rel_role = "dobj"
                else:
                    rel_role = "other"
                    rigid = True
            else:
                rel_role = None

        # ---- zones
        vg_toks = set(auxes) | {v} | ({to_tok} if to_tok else set()) | ({neg_tok} if neg_tok else set())
        vg_start = min(x.i for x in vg_toks)
        subj_lo = subj.left_edge.i if subj is not None else None
        subj_hi = subj.right_edge.i if subj is not None else None
        if subj is not None and subj_hi > vg_start:
            return None  # inversion / question
        front, prevg, mid, post = [], [], [], []
        rel_item = None
        for c in sorted(kids, key=lambda x: x.i):
            if c in vg_toks or (mark is not None and c.i == mark.i) or (subj is not None and c.i == subj.i):
                continue
            if rel_tok is not None and c.i == rel_tok.i and rel_role == "dobj":
                rel_item = Item("rel", tok=c, zone="rel")
                continue
            if rel_tok is not None and rel_role == "other" and c.left_edge.i == cov_lo:
                rel_item = Item("rel", tok=c, zone="rel")
                continue
            lo, hi = c.left_edge.i, c.right_edge.i
            role = ROLE_OF.get(c.dep_, "other")
            if c.dep_ == "dative":
                role = "dative" if c.tag_ == "IN" else "iobj"
            if c in never_toks:
                role = "advmod"
            it = Item(role, tok=c)
            anchor = subj_lo if subj is not None else vg_start
            if hi < anchor:
                it.zone = "front"
                front.append(it)
            elif subj is not None and lo > subj_hi and hi < vg_start:
                it.zone = "prevg"
                prevg.append(it)
            elif vg_start < lo and hi < v.i:
                if role != "advmod":
                    return None
                it.zone = "mid"
                mid.append(it)
            elif lo > v.i:
                it.zone = "post"
                post.append(it)
            else:
                return None

        # single-verb groups: pre-verbal adverbs are "mid" adverbs
        single = len(elems) == 1 and to_tok is None
        if single and vg.lemma != "be" and nonfinite is None:
            keep = []
            for it in prevg:
                if it.role == "advmod" and it.tok.tag_ in ("RB", "RBR", "RBS") and not list(it.tok.children):
                    it.zone = "mid"
                    mid.append(it)
                else:
                    keep.append(it)
            prevg = keep
        if single and vg.lemma == "be":
            while post and post[0].role == "advmod" and post[0].tok.tag_ == "RB" and not list(post[0].tok.children) \
                    and post[0].tok.lower_ not in ("there", "here"):
                it = post.pop(0)
                it.zone = "mid"
                mid.append(it)

        # ---- mobility + comma binding
        for it in front + prevg + mid + post:
            it.mobility = self._mobility(it, v)
        front = self._bind_commas(front, "front")
        post = self._bind_commas(post, "post")

        plan = Plan(mark=Item("mark", tok=mark, zone="mark") if mark is not None else None,
                    rel=rel_item, front=front,
                    subj=Item("subj", tok=subj, zone="subj", kind=("rel" if rel_role == "subj" else
                                                                     "expl" if subj.dep_ == "expl" else "np"))
                    if subj is not None else None,
                    prevg=prevg, vg=vg, mid=mid, post=post)
        vp_conj = any(it.role == "conj" and it.tok.pos_ in ("VERB", "AUX")
                      and not any(c.dep_ in SUBJ_DEPS for c in it.tok.children) for it in post)
        if any(it.role == "conj" for it in post) and not vp_conj:
            rigid = True
        polarity = any(t.lower_ in NEGATIVE_WORDS for t in covered)
        return Analysis(v=v, kind=kind, exclude=exclude, plan=plan, antecedent=antecedent,
                        restrictive=restrictive, rel_role=rel_role, vp_conj=vp_conj, rigid=rigid,
                        negative_polarity=polarity or bool(never_toks))

    def _context_tense(self, v) -> Optional[str]:
        x = v
        while x.head.i != x.i:
            x = x.head
            toks = [x] + [c for c in x.children if c.dep_ in ("aux", "auxpass")]
            if any(t.tag_ == "VBD" for t in toks):
                return "past"
            if any(t.tag_ in ("VBZ",) or t.lower_ in ("is", "are", "am", "has", "does") for t in toks):
                return "present"
        return None

    def _mobility(self, it: Item, v) -> frozenset:
        t = it.tok
        if it.role == "advcl":
            mk = [c for c in t.children if c.dep_ == "mark"]
            if mk:
                mtext = " ".join(x.lower_ for x in mk[0].subtree)
                if mtext in D.FRONTABLE_MARKS:
                    it.kind = "advcl"
                    return frozenset({"front", "end"})
                return frozenset()
            if any(c.dep_ == "aux" and c.tag_ == "TO" for c in t.children) and t.tag_ == "VB" \
                    and t.lemma_.lower() not in ("be", "sum", "begin", "start", "put", "say", "tell", "conclude"):
                it.kind = "advcl"
                return frozenset({"front", "end"})
            return frozenset()
        if it.role == "prep" and self._adjunct_pp(t, v):
            it.kind = "pp"
            return frozenset({"front", "end"})
        if it.role == "npadvmod" and self.is_time(t):
            it.kind = "npadv"
            return frozenset({"front", "end"})
        if it.role == "advmod" and not list(t.children):
            mob = D.ADV_MOBILITY.get(t.lower_)
            if mob:
                it.kind = "adv"
                return frozenset(mob)
        return frozenset()

    def _adjunct_pp(self, p, v) -> bool:
        w = p.lower_
        words = " ".join(x.lower_ for x in list(p.subtree)[:3])
        if words.startswith(("in spite of", "because of", "due to", "according to", "instead of",
                             "regardless of", "in addition to", "as a result")):
            return True
        if w in D.ADJUNCT_PREPS:
            return True
        pobj = next((c for c in p.children if c.dep_ == "pobj"), None)
        if pobj is None:
            return False
        if w in D.TIME_PREPS and self.is_time(pobj):
            return True
        if w in D.PLACE_PREPS and pobj.ent_type_ in ("GPE", "LOC", "FAC") \
                and v.lemma_.lower() not in D.LOCATIVE_VERBS:
            return True
        return False

    def _bind_commas(self, items: list, zone: str) -> list:
        out: list = []
        i = 0
        while i < len(items):
            it = items[i]
            if it.role == "punct" and it.tok.text == ",":
                if zone == "front" and out and out[-1].role not in ("punct",) and not out[-1].trail:
                    out[-1].trail = True
                    i += 1
                    continue
                if zone == "post" and i + 1 < len(items) and items[i + 1].mobility and items[i + 1].role != "punct":
                    items[i + 1].lead = True
                    i += 1
                    continue
            out.append(it)
            i += 1
        return out

    # ---------------------------------------------------------------- variants
    def _apply_variant(self, a: Analysis, variant: dict) -> Optional[Analysis]:
        a = copy.copy(a)
        p = a.plan.copy()
        a.variant = dict(variant)
        if variant.get("as_main"):
            a.kind = "main"
        if variant.get("drop_mark"):
            if p.mark is None:
                return None
            p.mark = None
        if variant.get("bare"):
            p.mark = None
        if "mark_text" in variant:
            p.mark = Item("mark", node=lit(variant["mark_text"]), zone="mark")
        if variant.get("negate"):
            if p.vg is None or a.negative_polarity:
                return None
            p.vg.negated = not p.vg.negated
            p.vg.neg_tok = None
            p.agree_changed = True
        if "subj_from" in variant:
            sv = variant["subj_from"]
            src = sv if hasattr(sv, "i") else self.doc[sv]
            p.subj = Item("subj", tok=src, zone="subj", kind="np")
            p.feats = self.features(src)
            p.agree_changed = True
        if "subj_pron" in variant:
            word = variant["subj_pron"]
            p.subj = Item("subj", node=lit(word), zone="subj", kind="pron")
            p.feats = PRONOUN_FEATS.get(word.lower(), (3, "sg"))
            p.agree_changed = True
        if variant.get("subj_drop"):
            if p.subj is not None and p.feats is None:
                p.feats = self.features(p.subj.tok)
            p.subj = None
            p.agree_changed = True
        if "nf" in variant:
            if p.vg is None or p.vg.nonfinite not in ("to", "ing"):
                return None
            p.vg.nonfinite = variant["nf"]
            if variant["nf"] == "ing":
                p.vg.to_tok = None
            p.agree_changed = True
        a.plan = p
        return a

    # ============================================================== realisation
    def subj_feats(self, p: Plan, a: Analysis) -> Tuple[int, str]:
        if p.feats is not None:
            return p.feats
        if p.subj is not None and p.subj.tok is not None:
            t = p.subj.tok
            if p.subj.kind == "expl":
                # agreement with the postverbal NP ("there are two cats")
                for it in p.post:
                    if it.role in ("attr", "dobj") and it.tok is not None:
                        return self.features(it.tok)
                return (3, "sg")
            return self.features(t)
        if a.antecedent is not None:
            return self.features(a.antecedent)
        return (3, "sg")

    def item_node(self, it: Item, a: Analysis) -> Optional[Node]:
        if it.node is not None:
            return it.node
        t = it.tok
        if it.variant:
            return self.clause(t, **it.variant)
        if it.role == "mark":
            return self.mark_node(t, a)
        if it.role == "rel":
            return self.rules.rel_node(self, t, a, "dobj")
        if it.case:
            return self.np(t, it.case)
        return self.span(t)

    def mark_node(self, t, a: Analysis) -> Node:
        sub = list(t.subtree)
        key = " ".join(x.lower_ for x in sub)
        base = Lit([self.tok(x) for x in sub])
        opts = [(base, None, 0.0)]
        if self.cfg.synonyms and "connectives" not in self.cfg.disabled:
            for rule in self.lex.marks.get(key, []):
                for w, c in rule.alts:
                    if self.ok(c):
                        opts.append((lit(w), f"{key}→{w}", c))
        return alt(opts, "lex")

    def realize(self, p: Plan, a: Analysis) -> Optional[Node]:
        parts: List[Node] = []
        if p.mark is not None:
            parts.append(self.item_node(p.mark, a))
        if p.rel is not None:
            parts.append(self.item_node(p.rel, a))
        for it in p.front:
            n = self.item_node(it, a)
            if n is None:
                return None
            parts.append(n)
            if it.trail:
                parts.append(lit(","))
        if p.subj is not None:
            if p.subj.node is not None:
                parts.append(p.subj.node)
            elif p.subj.kind == "rel":
                parts.append(self.rules.rel_node(self, p.subj.tok, a, "subj"))
            else:
                parts.append(self.np(p.subj.tok, p.subj.case or "nom"))
        for it in p.prevg:
            n = self.item_node(it, a)
            if n is None:
                return None
            parts.append(n)
        vg_nodes = self.realize_vg(p, a)
        if vg_nodes is None:
            return None
        parts.extend(vg_nodes)
        for it in p.post:
            if it.lead:
                parts.append(lit(","))
            n = self.item_node(it, a)
            if n is None:
                return None
            parts.append(n)
        return Seq(parts)

    def realize_vg(self, p: Plan, a: Analysis) -> Optional[List[Node]]:
        vg = p.vg
        mid_nodes = []
        for it in p.mid:
            n = self.item_node(it, a)
            if n is None:
                return None
            mid_nodes.append(n)
        if vg is None:
            return mid_nodes
        chain: List[Tuple[str, str]] = []
        if vg.modal:
            chain.append(("modal", vg.modal))
        if vg.perfect:
            chain.append(("perf", "have"))
        if vg.progressive:
            chain.append(("prog", "be"))
        if vg.passive:
            chain.append(("pass", "be"))
        chain.append(("main", vg.lemma))
        is_finite = vg.nonfinite is None
        if is_finite and len(chain) == 1 and vg.lemma != "be" and (vg.negated or vg.emph_do):
            chain.insert(0, ("do", "do"))
        roles = tuple(r for r, _ in chain)
        same = roles == vg.orig_roles and not p.agree_changed and vg.main is not None
        feats = self.subj_feats(p, a)

        specs = []
        for i, (role, lem) in enumerate(chain):
            if i == 0:
                if is_finite:
                    specs.append(("modal",) if role == "modal" else ("fin", vg.tense or "present"))
                else:
                    specs.append(("nf", {"to": "base", "bare": "base", "ing": "ger", "en": "pastpart"}[vg.nonfinite]))
            else:
                prev = chain[i - 1][0]
                specs.append(("nf", {"modal": "base", "do": "base", "perf": "pastpart",
                                     "prog": "ger", "pass": "pastpart"}[prev]))

        words: List[Node] = []
        for i, ((role, lem), spec) in enumerate(zip(chain, specs)):
            orig = vg.orig_toks[i] if same and i < len(vg.orig_toks) else None
            if role == "main":
                lemma_same = vg.main is not None and vg.lemma == vg.main.lemma_.lower() and vg.choices is None
                n = self._main_verb(p, a, spec, feats, orig if (same and lemma_same) else None)
                if n is None:
                    return None
                words.append(n)
                continue
            if orig is not None:
                words.append(Lit([self.tok(orig)]))
            else:
                words.append(lit(self._surface(lem, spec, feats, role)))

        neg = None
        if vg.negated:
            neg = self._neg_node(vg, chain, specs, words, same)
        out: List[Node] = []
        if vg.nonfinite == "to":
            if vg.negated:
                out.append(lit("not"))
            out.append(Lit([self.tok(vg.to_tok)]) if vg.to_tok is not None else lit("to"))
            out.extend(mid_nodes)
            out.extend(words)
        elif vg.nonfinite in ("ing", "en", "bare"):
            if vg.negated:
                out.append(lit("not"))
            out.extend(mid_nodes)
            out.extend(words)
        elif len(words) == 1 and chain[0][0] == "main" and vg.lemma != "be":
            out.extend(mid_nodes)
            out.extend(words)
        else:
            out.append(neg if neg is not None else words[0])
            if len(words) >= 2:
                manner = [n for it, n in zip(p.mid, mid_nodes) if self._manner(it)]
                other = [n for it, n in zip(p.mid, mid_nodes) if not self._manner(it)]
                out.extend(other)
                out.extend(words[1:-1])
                out.extend(manner)
                out.append(words[-1])
            else:
                out.extend(mid_nodes)
        return out

    def _manner(self, it: Item) -> bool:
        if it.tok is None:
            return True
        mob = D.ADV_MOBILITY.get(it.tok.lower_)
        return bool(mob) and "end" in mob

    def _surface(self, lem: str, spec, feats, role: str) -> str:
        if spec[0] == "modal":
            return lem
        if spec[0] == "fin":
            return finite(lem, spec[1], feats[0], feats[1])
        return verb_form(lem, spec[1])

    def _neg_node(self, vg: VG, chain, specs, words, same) -> Node:
        """'<first verb> not', offering the contracted/expanded alternative."""
        if vg.nonfinite is not None:
            return words[0]
        orig_first = vg.orig_toks[0] if same else None
        if orig_first is not None:
            surface = orig_first.text
        else:
            toks, _, _ = decode(words[0], 0)
            surface = toks[0].text if toks else chain[0][1]
        low = surface.lower()
        exp = MODAL_NORM.get(low, AUX_EXPAND.get(low, low))
        on = vg.neg_tok if same else None
        if low.startswith("'"):
            head = Lit([self.tok(orig_first)]) if orig_first is not None else lit(surface)
            return Seq([head, Lit([self.tok(on)]) if on is not None else lit("not")])
        if on is not None and on.lower_ == "not" and orig_first is not None:
            full = Seq([Lit([self.tok(orig_first)]), Lit([self.tok(on)])])
        elif exp == "can":
            full = Lit([Tok("cannot")])
        else:
            first = Lit([self.tok(orig_first)]) if (orig_first is not None and exp == low) else lit(exp)
            full = Seq([first, lit("not")])
        if exp not in CONTRACTIBLE:
            return full
        if on is not None and on.lower_ == "n't" and orig_first is not None:
            short = Seq([Lit([self.tok(orig_first)]), Lit([self.tok(on)])])
            return Alt([(short, None, 0.0), (full, "expanded contraction", 0.05)], "lex")
        short = Seq([lit(NEG_CONTRACT.get(exp, exp)), Lit([Tok("n't")])])
        return Alt([(full, None, 0.0), (short, "contracted 'not'", 0.1)], "lex")

    def _main_verb(self, p: Plan, a: Analysis, spec, feats, orig) -> Optional[Node]:
        vg = p.vg
        lemma_opts: List[Tuple[str, Optional[str], float]]
        if vg.choices is not None:
            lemma_opts = list(vg.choices)
        else:
            lemma_opts = [(vg.lemma, None, 0.0)]
            has_prt = any(it.role == "prt" for it in p.post + p.mid)
            if vg.syn and self.cfg.synonyms and not has_prt and vg.main is not None and vg.lemma != "be" \
                    and not self.blocked(vg.main):
                for rule in self.lex.verbs.get(vg.lemma, []):
                    if not self._cond_ok(vg.main, rule.conds):
                        continue
                    for alt_lemma, c in rule.alts:
                        if not self.ok(c):
                            continue
                        if not self._lexical_allowed(vg.main,vg.lemma,alt_lemma):continue
                        if vg.passive and alt_lemma in NOPASS_ALTS:
                            continue
                        lemma_opts.append((alt_lemma, f"{vg.lemma}→{alt_lemma}", c))
        opts = []
        seen = set()
        for k, (lem, label, c) in enumerate(lemma_opts):
            if lem == "be" and spec[0] == "fin":
                surface = finite("be", spec[1], feats[0], feats[1])
            else:
                surface = self._surface(lem, spec, feats, "main")
            if surface.lower() in seen:
                continue
            seen.add(surface.lower())
            if k == 0 and orig is not None and surface.lower() == orig.lower_:
                node = Lit([self.tok(orig)])
            elif k == 0 and orig is not None and vg.choices is None:
                # identity structure but our inflection differs (spaCy tag noise): trust original
                node = Lit([self.tok(orig)])
            else:
                node = lit(surface)
            opts.append((node, label if k else (label or None), c))
        return alt(opts, "lex")
