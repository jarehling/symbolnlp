"""Turn a decoded token path into a properly spaced, capitalised string."""
from __future__ import annotations

from typing import List, Optional

from .lattice import Tok
from .morphology import indefinite_article

NO_SPACE_BEFORE = {",", ".", ";", ":", "!", "?", ")", "]", "}", "%", "n't", "'s", "'re",
                   "'ve", "'ll", "'d", "'m", "'", "’s", "’", "...", "”"}
NO_SPACE_AFTER = {"(", "[", "{", "$", "#", "“"}
SENT_END = {".", "!", "?"}


def _lower_first(s: str) -> str:
    return s[:1].lower() + s[1:] if s else s


def _upper_first(s: str) -> str:
    return s[:1].upper() + s[1:] if s else s


def render(toks: List[Tok], doc=None) -> str:
    texts = [t.text for t in toks]
    n = len(toks)

    # 1. a/an agreement with whatever word now follows the article
    for i, t in enumerate(toks):
        if t.article and texts[i].lower() in ("a", "an"):
            j = i + 1
            while j < n and not any(ch.isalnum() for ch in texts[j]):
                j += 1
            if j < n:
                texts[i] = indefinite_article(texts[j])

    # 2. capitalisation: decapitalise tokens that started the original sentence,
    #    then capitalise whatever starts each output sentence.
    for i, t in enumerate(toks):
        if doc is not None and t.orig is not None:
            st = doc[t.orig]
            if st.is_sent_start and _lowercasable(st.text, st.tag_):
                texts[i] = _lower_first(texts[i])
        if texts[i].lower() == "i" and (t.orig is None or (doc is not None and doc[t.orig].tag_ == "PRP")):
            texts[i] = "I"
    start = True
    for i in range(n):
        if start and any(ch.isalpha() for ch in texts[i]):
            texts[i] = _upper_first(texts[i])
            start = False
        if texts[i] in SENT_END:
            start = True

    # 3. spacing (straight double quotes alternate open/close)
    out: List[str] = []
    prev: Optional[Tok] = None
    quote_open = False
    after_open_quote = False
    for i, t in enumerate(toks):
        s = texts[i]
        if not s:
            continue
        closing = False
        if s == '"':
            closing = quote_open
            quote_open = not quote_open
        if out:
            glue = False
            adjacent=(doc is not None and prev is not None and prev.orig is not None
                      and t.orig is not None and t.orig==prev.orig+1)
            if adjacent:
                glue=doc[prev.orig].whitespace_==""
            elif s in NO_SPACE_BEFORE or s.startswith("'") and s.lower() in NO_SPACE_BEFORE:
                glue = True
            elif closing:
                glue = True
            elif after_open_quote:
                glue = True
            elif out[-1] in NO_SPACE_AFTER:
                glue = True
            elif (doc is not None and prev is not None and prev.orig is not None
                  and t.orig is not None and t.orig == prev.orig + 1
                  and doc[prev.orig].whitespace_ == ""):
                glue = True
            if not glue:
                out.append(" ")
        out.append(s)
        after_open_quote = (s == '"' and not closing)
        prev = t
    text = "".join(out)
    # tidy duplicated punctuation produced by restructuring ("tired,." / ", ,")
    for bad, good in ((" ,", ","), (",,", ","), (",.", "."), (".,", "."), (";.", "."), (",;", ";")):
        text = text.replace(bad, good)
    return text


def _lowercasable(text: str, tag: str) -> bool:
    if tag in ("NNP", "NNPS") or text == "I":
        return False
    if len(text) > 1 and text.isupper():
        return False
    return True
