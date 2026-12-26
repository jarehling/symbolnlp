"""Paraphrase lattice: a compact AND/OR graph of rewrite choices.

Every analysed sentence becomes a lattice built from three node types:

* ``Lit``  - a fixed run of output tokens
* ``Seq``  - concatenation of child nodes (AND)
* ``Alt``  - a choice between child nodes (OR); option 0 is always "keep"

Because sub-lattices are shared, a sentence with a few dozen choice points can
encode millions of distinct rewrites in a few kilobytes.  Each node knows how
many complete paths it contains, so any rewrite can be addressed by an integer
index (mixed-radix decoding), counted exactly, enumerated in order, or sampled.

By construction, path 0 always reproduces the input sentence.
"""
from __future__ import annotations

import random
from typing import Iterable, List, Optional, Sequence, Tuple


class Tok:
    """One output token.

    ``orig``     index of the spaCy token it came from (``None`` if generated);
                 used for spacing ("well-known") and capitalisation decisions.
    ``article``  True for an indefinite article whose a/an form is resolved
                 at render time from the following word.
    """

    __slots__ = ("text", "orig", "article")

    def __init__(self, text: str, orig: Optional[int] = None, article: bool = False):
        self.text = text
        self.orig = orig
        self.article = article

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Tok({self.text!r}, {self.orig})"


class Node:
    __slots__ = ("count",)

    def decode(self, k: int, toks: List[Tok], labels: List[str]) -> float:
        raise NotImplementedError

    def sample(self, rng: random.Random, toks: List[Tok], labels: List[str],
               keep_struct: float, keep_lex: float) -> float:
        raise NotImplementedError


class Lit(Node):
    __slots__ = ("toks",)

    def __init__(self, toks: Iterable[Tok] = ()):
        self.toks = tuple(toks)
        self.count = 1

    def decode(self, k, toks, labels):
        toks.extend(self.toks)
        return 0.0

    def sample(self, rng, toks, labels, keep_struct, keep_lex):
        toks.extend(self.toks)
        return 0.0


EMPTY = Lit(())


def lit(*words: str, article_words: Sequence[str] = ("a", "an")) -> Lit:
    """Literal made of generated words (each may contain spaces)."""
    out = []
    for w in words:
        for piece in w.split():
            out.append(Tok(piece, None, piece.lower() in article_words))
    return Lit(out)


class Seq(Node):
    __slots__ = ("kids",)

    def __init__(self, kids: Iterable[Optional[Node]]):
        flat: List[Node] = []
        for k in kids:
            if k is None:
                continue
            if isinstance(k, Seq):
                flat.extend(k.kids)
            elif isinstance(k, Lit) and not k.toks:
                continue
            else:
                flat.append(k)
        self.kids = tuple(flat)
        c = 1
        for k in self.kids:
            c *= k.count
        self.count = c

    def decode(self, k, toks, labels):
        digits = []
        for kid in reversed(self.kids):
            k, d = divmod(k, kid.count)
            digits.append(d)
        cost = 0.0
        for kid, d in zip(self.kids, reversed(digits)):
            cost += kid.decode(d, toks, labels)
        return cost

    def sample(self, rng, toks, labels, keep_struct, keep_lex):
        cost = 0.0
        for kid in self.kids:
            cost += kid.sample(rng, toks, labels, keep_struct, keep_lex)
        return cost


Option = Tuple[Node, Optional[str], float]


class Alt(Node):
    """A choice point.  ``kind`` is 'lex' for word-level choices and 'struct'
    for syntactic ones; the sampler treats them differently."""

    __slots__ = ("opts", "kind")

    def __init__(self, opts: Iterable[Option], kind: str = "struct"):
        self.opts = tuple(opts)
        if not self.opts:
            raise ValueError("Alt needs at least one option")
        self.kind = kind
        self.count = sum(o[0].count for o in self.opts)

    def decode(self, k, toks, labels):
        for node, label, cost in self.opts:
            if k < node.count:
                if label:
                    labels.append(label)
                return cost + node.decode(k, toks, labels)
            k -= node.count
        raise IndexError("path index out of range")

    def sample(self, rng, toks, labels, keep_struct, keep_lex):
        keep = keep_lex if self.kind == "lex" else keep_struct
        n = len(self.opts)
        if n == 1 or rng.random() < keep:
            i = 0
        else:
            i = rng.randrange(1, n)
        node, label, cost = self.opts[i]
        if label:
            labels.append(label)
        return cost + node.sample(rng, toks, labels, keep_struct, keep_lex)


def alt(opts: Sequence[Option], kind: str = "struct") -> Node:
    """Build an Alt, collapsing the trivial single-option case."""
    opts = [o for o in opts if o is not None and o[0] is not None]
    if len(opts) == 1:
        return opts[0][0]
    return Alt(opts, kind)


def decode(node: Node, k: int) -> Tuple[List[Tok], List[str], float]:
    toks: List[Tok] = []
    labels: List[str] = []
    cost = node.decode(k, toks, labels)
    return toks, labels, cost


def sample(node: Node, rng: random.Random, keep_struct: float = 0.5,
           keep_lex: float = 0.75) -> Tuple[List[Tok], List[str], float]:
    toks: List[Tok] = []
    labels: List[str] = []
    cost = node.sample(rng, toks, labels, keep_struct, keep_lex)
    return toks, labels, cost


class ChangeProfile:
    """Count and address lattice paths by number of operation labels.

    This composes compatible changes already encoded by Seq/Alt. Competing
    alternatives are never combined. Counts refer to rule applications, not
    independent linguistic sites or distinct output strings.
    """

    def __init__(self, node):
        self.node = node
        self._counts = {}
        self._suffixes = {}
        self.counts = self._build(node)

    @staticmethod
    def _product(left, right):
        out = {}
        for a, ac in left.items():
            for b, bc in right.items():
                out[a + b] = out.get(a + b, 0) + ac * bc
        return out

    def _build(self, node):
        if node in self._counts:
            return self._counts[node]
        if isinstance(node, Lit):
            counts = {0: 1}
        elif isinstance(node, Alt):
            counts = {}
            for child, label, _ in node.opts:
                shift = int(bool(label))
                for score, count in self._build(child).items():
                    counts[score + shift] = counts.get(score + shift, 0) + count
        elif isinstance(node, Seq):
            suffixes = [None] * (len(node.kids) + 1)
            suffixes[-1] = {0: 1}
            for i in range(len(node.kids) - 1, -1, -1):
                suffixes[i] = self._product(self._build(node.kids[i]), suffixes[i + 1])
            self._suffixes[node] = suffixes
            counts = suffixes[0]
        else:
            raise TypeError('Unknown lattice node type')
        self._counts[node] = counts
        return counts

    def path_index(self, changes, index):
        """Return an original lattice index for a change-count stratum index."""
        if type(index) is not int or not 0 <= index < self.counts.get(changes, 0):
            raise IndexError('change-stratum index out of range')
        return self._index(self.node, changes, index)

    def _index(self, node, changes, index):
        if isinstance(node, Lit):
            return 0
        if isinstance(node, Alt):
            offset = 0
            for child, label, _ in node.opts:
                child_changes = changes - int(bool(label))
                count = self._counts[child].get(child_changes, 0)
                if index < count:
                    return offset + self._index(child, child_changes, index)
                index -= count
                offset += child.count
            raise IndexError('Invalid change stratum')
        path = 0
        suffixes = self._suffixes[node]
        for i, child in enumerate(node.kids):
            for child_changes, child_count in sorted(self._counts[child].items(), reverse=True):
                rest = suffixes[i + 1].get(changes - child_changes, 0)
                block = child_count * rest
                if index < block:
                    child_index, index = divmod(index, rest)
                    path = path * child.count + self._index(child, child_changes, child_index)
                    changes -= child_changes
                    break
                index -= block
            else:
                raise IndexError('Invalid sequence change stratum')
        return path


def find_operations_path(node, labels):
    """Diagnostic witness with fewest labels containing the requested operations.

    Works on the DAG without enumerating output paths. This is an audit helper,
    not the composed/random selection policy. At most eight targets are allowed.
    """
    labels=tuple(sorted(set(labels)))
    if len(labels)>8:raise ValueError('At most eight target operations per diagnostic search')
    bits={label:1<<i for i,label in enumerate(labels)};memo={}
    def visit(x):
        if x in memo:return memo[x]
        if isinstance(x,Alt):
            paths={};offset=0
            for child,label,_ in x.opts:
                for mask,(cost,k) in visit(child).items():
                    key=mask|bits.get(label,0);candidate=(cost+int(bool(label)),offset+k)
                    if key not in paths or candidate<paths[key]:paths[key]=candidate
                offset+=child.count
        elif isinstance(x,Seq):
            paths={0:(0,0)}
            for child in x.kids:
                new={}
                for a,(ac,k) in paths.items():
                    for c,(cc,j) in visit(child).items():
                        key=a|c;candidate=(ac+cc,k*child.count+j)
                        if key not in new or candidate<new[key]:new[key]=candidate
                paths=new
        else:paths={0:(0,0)}
        memo[x]=paths;return paths
    result=visit(node).get((1<<len(labels))-1)
    return result[1] if result else None
