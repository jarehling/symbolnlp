"""Loads the rule DSL in ``lexicon_data`` into lookup tables."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from . import lexicon_data as D

DEFAULT_COST = 0.1


@dataclass(frozen=True)
class Rule:
    source: str
    conds: Tuple[str, ...]
    alts: Tuple[Tuple[str, float], ...]


_ITEM = re.compile(r"^\s*([^{*]+?)\s*(?:\{([^}]*)\})?\s*(?:\*\s*([0-9.]+))?\s*$")


def _parse_item(s: str) -> Tuple[str, Tuple[str, ...], float]:
    m = _ITEM.match(s)
    if not m:
        raise ValueError(f"bad lexicon item: {s!r}")
    word = " ".join(m.group(1).lower().split())
    conds = tuple(c.strip() for c in (m.group(2) or "").split(",") if c.strip())
    cost = float(m.group(3)) if m.group(3) else DEFAULT_COST
    return word, conds, cost


def parse_rules(text: str) -> Dict[str, List[Rule]]:
    table: Dict[str, List[Rule]] = {}

    def add(src, conds, alts):
        alts = tuple((a, c) for a, c in alts if a != src)
        if alts:
            table.setdefault(src, []).append(Rule(src, conds, alts))

    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if "~" in line:
            items = [_parse_item(p) for p in line.split("~")]
            for i, (src, conds, _c) in enumerate(items):
                add(src, conds, [(w, c) for j, (w, _cd, c) in enumerate(items) if j != i])
        elif ">" in line:
            left, right = line.split(">", 1)
            src, conds, _ = _parse_item(left)
            alts = [_parse_item(p)[0::2] for p in right.split(",") if p.strip()]
            add(src, conds, alts)
        else:
            raise ValueError(f"bad lexicon line: {raw!r}")
    return table


def _pairs(text: str) -> List[Tuple[str, str]]:
    out = []
    for chunk in text.replace("\n", " ").split(";"):
        p = chunk.split()
        if len(p) == 2:
            out.append((p[0], p[1]))
    return out


@dataclass
class LightVerb:
    verb: str
    light: Tuple[Tuple[str, float], ...]
    noun_phrase: str          # "a decision"
    obj_prep: Optional[str]   # None when intransitive
    frames: Tuple[str, ...]

    @property
    def noun(self) -> str:
        return self.noun_phrase.split()[-1]

    @property
    def det(self) -> Optional[str]:
        parts = self.noun_phrase.split()
        return parts[0] if len(parts) > 1 else None


@dataclass
class Lexicon:
    verbs: Dict[str, List[Rule]] = field(default_factory=dict)
    phrasal: Dict[str, List[Rule]] = field(default_factory=dict)
    prep_verbs: Dict[str, List[Rule]] = field(default_factory=dict)
    nouns: Dict[str, List[Rule]] = field(default_factory=dict)
    adjs: Dict[str, List[Rule]] = field(default_factory=dict)
    advs: Dict[str, List[Rule]] = field(default_factory=dict)
    phrases: Dict[str, List[Rule]] = field(default_factory=dict)
    marks: Dict[str, List[Rule]] = field(default_factory=dict)
    coords: Dict[str, List[Rule]] = field(default_factory=dict)
    neg_antonyms: Dict[str, str] = field(default_factory=dict)   # possible -> impossible
    neg_bases: Dict[str, str] = field(default_factory=dict)      # impossible -> possible
    cmp_antonyms: Dict[str, str] = field(default_factory=dict)
    converses: Dict[str, Tuple[str, int, str, str]] = field(default_factory=dict)
    light_verbs: Dict[str, LightVerb] = field(default_factory=dict)
    light_nouns: Dict[str, LightVerb] = field(default_factory=dict)
    max_phrase_len: int = 1

    @classmethod
    def default(cls) -> "Lexicon":
        lex = cls()
        lex.verbs = parse_rules(D.VERBS)
        lex.phrasal = parse_rules(D.PHRASAL)
        lex.prep_verbs = parse_rules(D.PREP_VERBS)
        lex.nouns = parse_rules(D.NOUNS)
        lex.adjs = parse_rules(D.ADJS)
        lex.advs = parse_rules(D.ADVS)
        lex.phrases = parse_rules(D.PHRASES)
        lex.marks = parse_rules(D.MARKS)
        lex.coords = parse_rules(D.COORDS)
        for a, b in _pairs(D.NEG_ANTONYMS):
            lex.neg_antonyms[a] = b
            lex.neg_bases[b] = a
        ambiguous = {"short", "light", "hard"}
        for a, b in _pairs(D.COMPARATIVE_ANTONYMS):
            lex.cmp_antonyms.setdefault(a, b)
            if b not in ambiguous:
                lex.cmp_antonyms.setdefault(b, a)
        for line in D.CONVERSES.strip().splitlines():
            v, nv, typ, p, q = line.split()
            lex.converses[v] = (nv, int(typ), p, q)
        for line in D.LIGHT_VERBS.strip().splitlines():
            parts = [p.strip() for p in line.split("|")]
            verb, light, np_, obj, frames = parts
            lights = tuple(_parse_item(x)[0::2] for x in light.split(","))
            lv = LightVerb(verb, lights, np_, None if obj == "-" else obj, tuple(frames.split()))
            lex.light_verbs[verb] = lv
            lex.light_nouns.setdefault(lv.noun, lv)
        lex._update_phrase_len()
        return lex

    def _update_phrase_len(self):
        self.max_phrase_len = max([len(k.split()) for k in self.phrases] + [1])

    def load_extra(self, text: str) -> None:
        """Merge user rules.  Sections: [verbs] [nouns] [adjs] [advs] [phrases] [marks]."""
        section = None
        buf: Dict[str, List[str]] = {}
        for raw in text.splitlines():
            line = raw.strip()
            m = re.match(r"^\[(\w+)\]$", line)
            if m:
                section = m.group(1).lower()
                continue
            if section:
                buf.setdefault(section, []).append(raw)
        for sec, lines in buf.items():
            target = getattr(self, sec, None)
            if not isinstance(target, dict):
                raise ValueError(f"unknown lexicon section [{sec}]")
            for k, rules in parse_rules("\n".join(lines)).items():
                target.setdefault(k, []).extend(rules)
        self._update_phrase_len()

    def table_for_pos(self, pos: str) -> Dict[str, List[Rule]]:
        return {"VERB": self.verbs, "NOUN": self.nouns, "ADJ": self.adjs,
                "ADV": self.advs}.get(pos, {})
