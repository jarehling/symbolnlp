"""Public API: parse, build the paraphrase lattice, and rank rewrites."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Iterable, Iterator, List, Optional, Sequence

from .builder import Builder, Config
from .lattice import Node, Seq, decode, sample
from .lexicon import Lexicon
from .render import render

_NLP_CACHE = {}


def load_nlp(model: str = "en_core_web_sm"):
    if model not in _NLP_CACHE:
        import spacy
        _NLP_CACHE[model] = spacy.load(model)
    return _NLP_CACHE[model]


@dataclass
class Paraphrase:
    text: str
    operations: List[str]
    cost: float
    score: float = 0.0

    def __str__(self) -> str:
        return self.text


@dataclass
class Result:
    original: str
    doc: object
    lattice: Node
    _cache: dict = field(default_factory=dict, repr=False)

    @property
    def count(self) -> int:
        """Number of paths through the lattice, excluding the original.
        (An upper bound on distinct rewrites; a few paths can coincide.)"""
        return self.lattice.count - 1

    def get(self, k: int) -> Paraphrase:
        toks, labels, cost = decode(self.lattice, k)
        return Paraphrase(render(toks, self.doc), labels, cost)

    def iter_all(self, limit: Optional[int] = None) -> Iterator[Paraphrase]:
        """Every distinct rewrite in lattice order (identity skipped)."""
        seen = {self.get(0).text}
        n = self.lattice.count if limit is None else min(self.lattice.count, limit + 1)
        for k in range(1, n):
            p = self.get(k)
            if p.text not in seen:
                seen.add(p.text)
                yield p

    def sample(self, n: int, seed: int = 0, keep_struct: float = 0.5,
               keep_lex: float = 0.75) -> List[Paraphrase]:
        rng = random.Random(seed)
        out, seen = [], {self.get(0).text}
        tries = 0
        while len(out) < n and tries < n * 30:
            tries += 1
            toks, labels, cost = sample(self.lattice, rng, keep_struct, keep_lex)
            text = render(toks, self.doc)
            if text not in seen:
                seen.add(text)
                out.append(Paraphrase(text, labels, cost))
        return out

    def candidates(self, pool: int = 3000, seed: int = 0) -> List[Paraphrase]:
        key = (pool, seed)
        if key in self._cache:
            return self._cache[key]
        ident = self.get(0).text
        seen = {ident}
        cands: List[Paraphrase] = []
        if self.lattice.count <= pool:
            for k in range(1, self.lattice.count):
                p = self.get(k)
                if p.text not in seen:
                    seen.add(p.text)
                    cands.append(p)
        else:
            rng = random.Random(seed)
            regimes = [(0.8, 0.95), (0.6, 0.85), (0.4, 0.75), (0.2, 0.6), (0.0, 0.5)]
            for i in range(pool):
                ks, kl = regimes[i % len(regimes)]
                toks, labels, cost = sample(self.lattice, rng, ks, kl)
                text = render(toks, self.doc)
                if text not in seen:
                    seen.add(text)
                    cands.append(Paraphrase(text, labels, cost))
        self._cache[key] = cands
        return cands

    def best(self, n: int = 10, pool: int = 3000, seed: int = 0,
             diversity: float = 0.7) -> List[Paraphrase]:
        """Top-n rewrites balancing naturalness (low cost), amount of change and
        variety among the selected set (maximal marginal relevance)."""
        orig_words = _words(self.original)
        cands = self.candidates(pool, seed)
        if not cands:
            return []
        feats = []
        for p in cands:
            w = _words(p.text)
            change = 1.0 - SequenceMatcher(None, orig_words, w, autojunk=False).ratio()
            p.score = 1.2 * min(change, 0.45) - 0.9 * p.cost + 0.05 * min(len(p.operations), 3)
            feats.append(w)
        order = sorted(range(len(cands)), key=lambda i: -cands[i].score)[: max(n * 40, 200)]
        chosen: List[int] = []
        while order and len(chosen) < n:
            best_i, best_val = None, None
            for i in order:
                sim = max((SequenceMatcher(None, feats[i], feats[j], autojunk=False).ratio()
                           for j in chosen), default=0.0)
                val = cands[i].score - diversity * sim
                if best_val is None or val > best_val:
                    best_i, best_val = i, val
            chosen.append(best_i)
            order.remove(best_i)
        return [cands[i] for i in chosen]


def _words(s: str) -> List[str]:
    import re
    return re.findall(r"[\w']+|[^\w\s]", s.lower())


class Paraphraser:
    """Symbolic paraphraser.

    >>> p = Paraphraser()
    >>> r = p.analyze("The board rejected the proposal because it was too expensive.")
    >>> r.count            # number of distinct rewrites encoded
    >>> r.best(5)          # ranked, diverse selection
    """

    def __init__(self, style: str = "balanced", model: str = "en_core_web_sm",
                 lexicon: Optional[Lexicon] = None, extra_lexicon: Optional[str] = None,
                 disabled: Iterable[str] = (), synonyms: bool = True, information_requests: bool = False, assumptions: Iterable[str] = ()):
        self.nlp = load_nlp(model)
        self.lexicon = lexicon or Lexicon.default()
        if extra_lexicon:
            self.lexicon.load_extra(extra_lexicon)
        self.config = Config.for_style(style)
        self.config.disabled = frozenset(disabled)
        self.config.synonyms = synonyms
        self.config.information_requests = information_requests
        from .remaining import LICENSES
        from .expansion_registry import LICENSES as NEW_LICENSES, EXTRA_LICENSES
        if isinstance(assumptions,str):raise ValueError('assumptions must be an iterable of named licenses, not a string')
        self.config.assumptions=frozenset(assumptions)
        unknown=self.config.assumptions-set(LICENSES.values())-set(NEW_LICENSES.values())-EXTRA_LICENSES-{'narrative_viewpoint'}
        if unknown:raise ValueError('Unknown rewrite assumptions: '+', '.join(sorted(unknown)))

    def analyze(self, text: str) -> Result:
        doc = self.nlp(text)
        b = Builder(doc, self.lexicon, self.config)
        from .additions import extend_sentence
        node = Seq([extend_sentence(b, s, b.sentence(s)) for s in doc.sents])
        return Result(text, doc, node)

    def paraphrase(self, text: str, n: int = 10, seed: int = 0) -> List[Paraphrase]:
        return self.analyze(text).best(n, seed=seed)
