"""Transformation rules.

Two kinds of rules live here:

* **plan steps** ``step_*(b, plan, analysis) -> [Plan]`` rewrite one clause's
  plan (voice, datives, particles, adjunct placement, ...).  Steps compose:
  every plan produced by one step is fed to the next, so a clause's variants
  are the cross-product of the applicable rewrites.
* **restructurings** build whole-clause or whole-sentence alternatives out of
  sub-clauses (clause linking, coordination, reported speech, clefts).

Every rule is meaning-preserving by design and carries a label (shown by
``--explain``) and a cost (used to filter by style and to rank outputs).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import lexicon_data as D
from .builder import ARG_ROLES, SUBJ_DEPS, Analysis, Builder, Item, Plan
from .lattice import Alt, Lit, Node, Seq, Tok, alt, lit
from .morphology import REFLEXIVES, adverb_from_adj, compare, verb_form

NP_POS = {"NOUN", "PROPN", "PRON", "NUM"}
THIRD = {"he", "him", "his", "she", "her", "hers", "it", "its", "they", "them", "their", "theirs"}
CONTRARY = {"happy", "unhappy", "pleasant", "unpleasant", "important", "unimportant", "kind",
            "unkind", "friendly", "unfriendly", "healthy", "unhealthy", "comfortable",
            "uncomfortable", "interested", "uninterested"}


def _short(t, n: int = 4) -> str:
    words = [x.text for x in t.subtree]
    s = " ".join(words[:n])
    return s + ("…" if len(words) > n else "")


def _idx(items: list, it) -> int:
    for i, x in enumerate(items):
        if x is it:
            return i
    return -1


DIRECTIONAL = {"home", "away", "back", "there", "here", "inside", "outside", "upstairs",
               "downstairs", "abroad", "together", "apart", "aside", "off", "out", "in"}


def _arg_end(post: list) -> int:
    """Index just after the last argument-like item in post."""
    end = 0
    for i, it in enumerate(post):
        if (it.role in ARG_ROLES or it.role in ("dobj", "iobj", "dative")) and it.role != "agent":
            end = i + 1
        elif it.role in ("advmod", "npadvmod") and it.tok is not None and it.tok.lower_ in DIRECTIONAL:
            end = i + 1
    return end


def _verbal_pp(b: Builder, O):
    """A trailing PP inside the object NP that most likely modifies the verb."""
    rights = list(O.rights)
    if not rights:
        return None
    r = rights[-1]
    if r.dep_ != "prep" or r.right_edge.i != O.right_edge.i:
        return None
    pobj = next((c for c in r.children if c.dep_ == "pobj"), None)
    if pobj is None:
        return None
    w = r.lower_
    if w in ("for", "at", "during") or (w in ("in", "on") and b.is_time(pobj)):
        return r
    return None


QUANT = {"many", "few", "some", "all", "every", "each", "most", "several", "no", "any", "both",
         "none", "everyone", "everybody", "someone", "somebody", "nobody", "anyone", "anybody",
         "everything", "something", "nothing", "anything", "more", "less", "fewer", "numerous",
         "various", "half", "neither", "either"}


def _quantified(t) -> bool:
    if t is None:
        return False
    if t.lower_ in QUANT:
        return True
    return any(c.dep_ in ("det", "amod", "nummod", "predet", "quantmod") and (c.lower_ in QUANT or c.like_num)
               for c in t.children)


def _is_np(t) -> bool:
    return t is not None and t.pos_ in NP_POS and t.dep_ != "csubj"


# ======================================================================= steps
def step_lexeme(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    """Phrasal verbs, prepositional verbs, light verbs and converse verbs."""
    vg = p.vg
    out: List[Plan] = []
    if vg is None or vg.main is None or a.rigid:
        return out
    v = vg.main
    # ---- phrasal verb with particle -> single verb ("carried out" -> "conducted")
    prt = p.find("prt")
    if prt is not None and "phrasal" not in b.cfg.disabled:
        key = f"{vg.lemma} {prt.tok.lower_}"
        choices = []
        for rule in b.lex.phrasal.get(key, []):
            if b._cond_ok(v, rule.conds):
                choices += [(w, f"{key}→{w}", c) for w, c in rule.alts if b.ok(c)]
        if choices:
            q = p.copy()
            q.post.remove(prt) if prt in q.post else q.mid.remove(prt)
            q.vg.choices = choices
            q.tags.add("lexeme")
            out.append(q)
    # ---- verb + preposition -> transitive verb ("dealt with X" -> "handled X")
    if not vg.passive and "prepverb" not in b.cfg.disabled:
        for it in p.post:
            if it.role != "prep":
                continue
            key = f"{vg.lemma} {it.tok.lower_}"
            rules = b.lex.prep_verbs.get(key)
            pobj = next((c for c in it.tok.children if c.dep_ == "pobj"), None)
            if not rules or pobj is None or len(list(it.tok.children)) != 1:
                continue
            if p.find("dobj") is not None:
                continue
            choices = []
            for rule in rules:
                if b._cond_ok(v, rule.conds):
                    choices += [(w, f"{key}→{w}", c) for w, c in rule.alts if b.ok(c)]
            if choices:
                q = p.copy()
                k = _idx(q.post, it)
                q.post[k] = Item("dobj", tok=pobj)
                q.vg.choices = choices
                q.tags.add("lexeme")
                out.append(q)
            break
    out += _light_verbs(b, p, a)
    out += _converse(b, p, a)
    if "converse" not in b.cfg.disabled:
        out += _prep_converse(b, p, a)
    return out


def _light_verbs(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    vg = p.vg
    out: List[Plan] = []
    if "lightverb" in b.cfg.disabled or vg.passive or a.kind == "relcl":
        return out
    # forward: decide -> make a decision
    lv = b.lex.light_verbs.get(vg.lemma)
    if vg.lemma=='rest' and (p.subj is None or p.subj.tok is None or not b.is_person(p.subj.tok)):
        lv=None
    if lv is not None and vg.choices is None:
        dobj = p.find("dobj")
        deps = {it.role for it in p.post}
        ok = False
        for f in lv.frames:
            if f == "trans" and dobj is not None and dobj.tok.pos_ in ("NOUN", "PROPN", "PRON") and lv.obj_prep:
                ok = True
            elif f == "intrans" and not deps & {"dobj", "iobj", "dative", "xcomp", "ccomp", "prt", "acomp", "attr"}:
                ok = True
            elif f == "xcomp" and "xcomp" in deps and dobj is None:
                ok = True
            elif f.startswith("prep:") and dobj is None and any(
                    it.role == "prep" and it.tok.lower_ == f[5:] for it in p.post):
                ok = True
            elif f == "ccomp-that" and any(it.role == "ccomp" and any(
                    c.dep_ == "mark" and c.lower_ == "that" for c in it.tok.children) for it in p.post):
                ok = True
        if "trans" in lv.frames and dobj is None and "intrans" not in lv.frames and not any(
                f.startswith(("xcomp", "prep:", "ccomp")) for f in lv.frames):
            ok = False
        if ok and p.find("prt") is None:
            costs = [c for _, c in lv.light]
            base_cost = 0.3
            if b.ok(base_cost):
                q = p.copy()
                q.vg.choices = [(l, None, c - 0.1 if c > 0.1 else 0.0) for l, c in lv.light]
                q.vg.lemma = lv.light[0][0]
                np_item = Item("dobj", node=lit(lv.noun_phrase))
                if dobj is not None and lv.obj_prep:
                    k = _idx(q.post, dobj)
                    q.post[k] = Item("prep", node=Seq([lit(lv.obj_prep), b.span(dobj.tok)]))
                    q.post.insert(k, np_item)
                else:
                    q.post.insert(_arg_end([x for x in q.post if x.role in ("prt",)]), np_item)
                q.add(f"{vg.lemma} → {lv.light[0][0]} {lv.noun_phrase}", base_cost)
                q.tags.add("light")
                q.agree_changed = q.agree_changed  # aux chain unchanged
                out.append(q)
    # reverse: make a decision -> decide
    dobj = p.find("dobj")
    if dobj is not None and vg.choices is None:
        n = dobj.tok
        lv = b.lex.light_nouns.get(n.lemma_.lower())
        if lv is not None and vg.lemma in {l.split()[0] for l, _ in lv.light} and " " not in lv.light[0][0]:
            if (lv.noun_phrase.split()[-1] == n.lower_):
                kids = list(n.children)
                det = [k for k in kids if k.dep_ == "det"]
                adjs = [k for k in kids if k.dep_ == "amod"]
                rest = [k for k in kids if k.dep_ not in ("det", "amod")]
                good = (len(det) <= 1 and len(adjs) <= 1
                        and all(not list(x.children) for x in adjs)
                        and all(x.lemma_.lower() in D.ADJ_TO_ADV_OK for x in adjs))
                if det and lv.det and det[0].lower_ not in ("a", "an", "the"):
                    good = False
                new_items: List[Item] = []
                for k in rest:
                    if k.dep_ == "prep" and lv.obj_prep and k.lower_ == lv.obj_prep:
                        po = next((g for g in k.children if g.dep_ == "pobj"), None)
                        if po is None or len(list(k.children)) != 1:
                            good = False
                            break
                        new_items.append(Item("dobj", tok=po))
                    elif k.dep_ in ("acl", "prep", "ccomp") and k.i > n.i:
                        new_items.append(Item("comp", node=b.span(k)))
                    else:
                        good = False
                        break
                if lv.obj_prep and not any(it.role == "dobj" for it in new_items):
                    good = False
                if good and b.ok(0.25):
                    q = p.copy()
                    k = _idx(q.post, dobj)
                    q.post[k:k + 1] = new_items
                    q.vg.lemma = lv.verb
                    q.vg.choices = None
                    for x in adjs:
                        adv = adverb_from_adj(x.lemma_)
                        if adv and x.lemma_.lower() != "detailed":
                            q.mid.append(Item("advmod", node=lit(adv), zone="mid"))
                        elif x.lemma_.lower() == "detailed":
                            q.post.insert(k + len(new_items), Item("advmod", node=lit("in detail")))
                    q.add(f"{vg.lemma} {lv.noun} → {lv.verb}", 0.25)
                    q.tags.add("light")
                    out.append(q)
    return out


def _converse(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    vg = p.vg
    out: List[Plan] = []
    entry = b.lex.converses.get(vg.lemma)
    if entry is None or "converse" in b.cfg.disabled or vg.passive or vg.nonfinite:
        return out
    if p.subj is None or p.subj.kind != "np" or not _is_np(p.subj.tok) or vg.choices is not None:
        return out
    if a.kind not in ("main", "conj", "ccomp", "advcl"):
        return out
    nv, typ, P, Q = entry
    A = p.subj.tok
    dobj = p.find("dobj")
    return out + _do_converse(b, p, a, nv, typ, P, Q, A, dobj)


def _prep_converse(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    """'The book belongs to my brother' -> 'My brother owns the book'."""
    vg = p.vg
    if vg.passive or vg.nonfinite or p.find("dobj") is not None or vg.choices is not None:
        return []
    if p.subj is None or p.subj.kind != "np" or not _is_np(p.subj.tok) or a.kind not in ("main", "conj", "ccomp", "advcl"):
        return []
    for it in p.post:
        if it.role != "prep" or it.tok is None:
            continue
        nv = D.PREP_CONVERSES.get((vg.lemma, it.tok.lower_))
        if nv is None:
            continue
        A = next((c for c in it.tok.children if c.dep_ == "pobj"), None)
        if not _is_np(A) or len(list(it.tok.children)) != 1 or not b.ok(0.2):
            return []
        q = p.copy()
        k = _idx(q.post, it)
        q.post[k] = Item("dobj", tok=p.subj.tok, case="acc")
        q.subj = Item("subj", tok=A, kind="np")
        q.feats = b.features(A)
        q.vg.lemma = nv
        q.agree_changed = True
        q.tags.add("converse")
        q.add(f"converse: {vg.lemma} {it.tok.lower_} → {nv}", 0.2)
        return [q]
    return []


def _do_converse(b, p, a, nv, typ, P, Q, A, dobj) -> List[Plan]:
    vg = p.vg
    out: List[Plan] = []
    if dobj is None or dobj.tok is None or not _is_np(dobj.tok) or dobj.tok.lower_ in REFLEXIVES:
        return out
    if any(it.role in ("xcomp", "ccomp", "prt", "oprd") for it in p.post):
        return out
    q = p.copy()
    if typ == 3:
        pp = next((it for it in p.post if it.role in ("dative", "prep") and it.tok.lower_ == P), None)
        iobj = p.find("iobj")
        if pp is not None:
            C = next((c for c in pp.tok.children if c.dep_ == "pobj"), None)
            if C is None or len(list(pp.tok.children)) != 1:
                return out
            k = _idx(q.post, pp)
            q.post[k] = Item("prep", node=Seq([lit(Q), b.np(A, "acc")]))
        elif iobj is not None and P == "to":
            C = iobj.tok
            q.post.remove(next(x for x in q.post if x is iobj))
            k = _idx(q.post, next(x for x in q.post if x is dobj))
            q.post.insert(k + 1, Item("prep", node=Seq([lit(Q), b.np(A, "acc")])))
        else:
            return out
        if not _is_np(C):
            return out
        q.subj = Item("subj", tok=C, kind="np")
        q.feats = b.features(C)
        cost = 0.2
    else:
        B = dobj.tok
        k = _idx(q.post, dobj)
        if Q == "-":
            q.post[k] = Item("dobj", tok=A, case="acc")
        else:
            q.post[k] = Item("prep", node=Seq([lit(Q), b.np(A, "acc")]))
        q.subj = Item("subj", tok=B, kind="np")
        q.feats = b.features(B)
        cost = 0.15 if nv == vg.lemma else 0.2
    if not b.ok(cost):
        return out
    q.vg.lemma = nv
    q.agree_changed = True
    q.tags.add("converse")
    q.add(f"converse: {vg.lemma} → {nv}" if nv != vg.lemma else f"symmetric '{vg.lemma}': swapped arguments", cost)
    out.append(q)
    return out


def step_voice(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    vg = p.vg
    out: List[Plan] = []
    if vg is None or "voice" in b.cfg.disabled or a.rigid or a.vp_conj:
        return out
    if a.kind not in ("main", "conj", "ccomp", "advcl", "relcl") or vg.nonfinite is not None:
        return out
    if "light" in p.tags:
        return out
    if not vg.passive:
        if vg.lemma in D.NON_PASSIVE or (vg.perfect and vg.progressive):
            return out
        if p.subj is None or p.subj.kind != "np" or not _is_np(p.subj.tok):
            return out
        S = p.subj.tok
        if S.lower_ in REFLEXIVES or S.dep_ == "expl":
            return out
        dobj = p.find("dobj")
        rel_obj = a.kind == "relcl" and a.rel_role == "dobj" and p.rel is not None
        if dobj is None and not rel_obj:
            return out
        if dobj is not None and dobj.tok is None:
            return out
        if dobj is not None:
            O = dobj.tok
            if not _is_np(O) or O.lower_ in REFLEXIVES or O.lower_ in ("each", "one", "other"):
                return out
            if (vg.lemma, O.lemma_.lower()) in D.IDIOM_OBJECTS:
                return out
            if any(c.dep_ == "det" and c.lower_ == "each" for c in O.subtree):
                return out
        if any(it.role in ("ccomp",) for it in p.post):
            return out
        generic = S.lower_ in ("someone", "somebody")
        agent = Item("agent", node=Seq([lit("by"), b.np(S, "acc")]))
        cost = 0.25
        if S.tag_ == "PRP":
            # pronoun agents ("by him", "by them") are grammatical but usually stilted
            cost = 0.45 if S.lower_ in ("it", "i", "we", "you") else 0.4
        # quantifier scope: "many X did not Y" != "Y was not done by many X"
        O = dobj.tok if dobj is not None else None
        qs, qo = _quantified(S), (O is not None and _quantified(O))
        if (vg.negated or a.negative_polarity) and (qs or qo):
            return out
        if qs and qo:
            return out
        # pronoun in the object that may refer to the subject: "their medication ... by many patients"
        if O is not None and any(
                t.i != O.i and t.lower_ in THIRD and t.tag_ in ("PRP", "PRP$") and _agrees(b, t, S)
                for t in O.subtree):
            return out
        if any(it.role == "prep" and it.tok is not None and it.tok.lower_ == "by" for it in p.post):
            cost += 0.15  # "... by them by next month"
        variants = []
        tail = None
        if rel_obj:
            q = p.copy()
            q.subj = Item("subj", tok=p.rel.tok, kind="rel")
            q.rel = None
            q.feats = b.features(a.antecedent) if a.antecedent is not None else (3, "sg")
            variants.append((q, None))
        else:
            iobj = p.find("iobj")
            q = p.copy()
            q.subj = Item("subj", tok=dobj.tok, kind="np")
            q.feats = b.features(dobj.tok)
            k = _idx(q.post, dobj)
            q.post.pop(k)
            tail = _verbal_pp(b, dobj.tok)
            if tail is not None:
                # spaCy often hangs adjunct PPs on the object ("prepared a meal for the guests");
                # leave them behind the verb instead of moving them into the subject
                q.subj = Item("subj", tok=dobj.tok, node=b.span(dobj.tok, skip=frozenset({tail.i})), kind="np")
                q.post.insert(k, Item("prep", tok=tail))
            if iobj is not None:
                prep = "for" if vg.lemma in D.DATIVE_FOR else "to"
                ki = _idx(q.post, iobj)
                q.post[ki] = Item("dative", node=Seq([lit(prep), b.np(iobj.tok, "acc")]))
            variants.append((q, k))
            if iobj is not None and vg.lemma in D.DATIVE_TO:
                r = p.copy()  # recipient passive: "Mary was given the book"
                r.subj = Item("subj", tok=iobj.tok, kind="np")
                r.feats = b.features(iobj.tok)
                r.post.pop(_idx(r.post, iobj))
                variants.append((r, None))
        for q, k in variants:
            q.vg.passive = True
            q.agree_changed = True
            q.tags.add("passive")
            prt = q.find("prt")
            if prt is not None:
                q.post.remove(prt)
                q.post.insert(0, prt)
            if generic:
                q2 = q.copy()
                q2.add("agentless passive", 0.2)
                if b.ok(0.2):
                    out.append(q2)
                continue
            pos = _arg_end(q.post)
            if tail is not None and k is not None and pos <= k:
                pos = k  # agent before the detached PP
            if pos == 0 and k is not None:
                pos = min(k, len(q.post))
                while pos > 0 and q.post[pos - 1].role in ("prt",):
                    break
            q.post.insert(pos, agent)
            q.add("passive voice", cost)
            if b.ok(cost):
                out.append(q)
        return out
    # passive -> active
    agent = p.find("agent")
    if agent is None or p.subj is None:
        return out
    pobj = next((c for c in agent.tok.children if c.dep_ == "pobj"), None)
    if not _is_np(pobj) or len(list(agent.tok.children)) != 1:
        return out
    if vg.lemma in ("get",):
        return out
    q = p.copy()
    q.post.remove(next(x for x in q.post if x is agent))
    old = p.subj
    q.subj = Item("subj", tok=pobj, kind="np")
    q.feats = b.features(pobj)
    if old.kind == "rel":
        q.rel = Item("rel", tok=old.tok, zone="rel")
    elif old.kind == "np" and _is_np(old.tok):
        obj = Item("dobj", tok=old.tok, case="acc")
        existing = q.find("dobj")
        if existing is not None:
            q.post.insert(_idx(q.post, existing), Item("iobj", tok=old.tok, case="acc"))
        else:
            pos = 0
            while pos < len(q.post) and q.post[pos].role == "prt":
                pos += 1
            q.post.insert(pos, obj)
    else:
        return out
    q.vg.passive = False
    q.agree_changed = True
    q.tags.add("active")
    q.add("active voice", 0.15)
    if b.ok(0.15):
        out.append(q)
    return out


def step_dative(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    vg = p.vg
    out: List[Plan] = []
    if vg is None or vg.passive or a.rigid or "dative" in b.cfg.disabled:
        return out
    to_v, for_v = vg.lemma in D.DATIVE_TO, vg.lemma in D.DATIVE_FOR
    if not (to_v or for_v):
        return out
    prep = "to" if to_v else "for"
    dobj = p.find("dobj")
    iobj = p.find("iobj")
    if dobj is None or dobj.tok is None or (vg.lemma, dobj.tok.lemma_.lower()) in D.IDIOM_OBJECTS:
        return out
    if iobj is not None and iobj.tok is not None and _idx(p.post, iobj) < _idx(p.post, dobj):
        q = p.copy()
        q.post.remove(next(x for x in q.post if x is iobj))
        k = _idx(q.post, next(x for x in q.post if x is dobj))
        q.post.insert(k + 1, Item("dative", node=Seq([lit(prep), b.np(iobj.tok, "acc")])))
        q.add(f"double object → '{prep}' phrase", 0.1)
        out.append(q)
    pp = None
    kd = _idx(p.post, dobj)
    if kd + 1 < len(p.post):
        cand = p.post[kd + 1]
        if cand.role in ("dative", "prep") and cand.tok is not None and cand.tok.lower_ == prep:
            pp = cand
    if pp is not None and dobj.tok.tag_ != "PRP" and dobj.tok.pos_ in ("NOUN", "PROPN"):
        R = next((c for c in pp.tok.children if c.dep_ == "pobj"), None)
        if R is not None and len(list(pp.tok.children)) == 1 and (b.is_person(R) or b.is_org(R)):
            if len(list(R.subtree)) <= 4 and b.ok(0.15):
                q = p.copy()
                q.post.remove(next(x for x in q.post if x is pp))
                k = _idx(q.post, next(x for x in q.post if x is dobj))
                q.post.insert(k, Item("iobj", tok=R, case="acc"))
                q.add(f"'{prep}' phrase → double object", 0.15)
                out.append(q)
    return out


def step_particle(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    out: List[Plan] = []
    if "particle" in b.cfg.disabled:
        return out
    prt, dobj = p.find("prt"), p.find("dobj")
    if prt is None or dobj is None or dobj.tok is None or prt.tok is None or p.vg is None \
            or p.vg.choices is not None:
        return out
    kp, kd = _idx(p.post, prt), _idx(p.post, dobj)
    O = dobj.tok
    if kp < kd:
        sub = list(O.subtree)
        if O.tag_ == "PRP" or len(sub) > 4 or any(c.dep_ in ("relcl", "acl", "prep") for c in O.children):
            return out
    elif O.tag_ == "PRP":
        return out
    q = p.copy()
    q.post[kp], q.post[kd] = q.post[kd], q.post[kp]
    q.add("particle shift", 0.1)
    out.append(q)
    return out


def step_existential(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    vg = p.vg
    out: List[Plan] = []
    if vg is None or vg.lemma != "be" or vg.nonfinite or a.rigid or "existential" in b.cfg.disabled:
        return out
    if a.kind not in ("main", "conj", "ccomp", "advcl"):
        return out
    if p.subj is not None and p.subj.kind == "expl" and p.subj.tok.lower_ == "there":
        if not p.post or p.post[0].role != "attr":
            return out
        N = p.post[0].tok
        if not _indefinite(N):
            return out
        rest = p.post[1:]
        pp = None
        if rest and rest[0].role == "prep" and rest[0].tok.lower_ in D.LOCATIVE_PREPS:
            pp_node, skip = b.span(rest[0].tok), frozenset()
            rest = rest[1:]
        else:
            kids = [c for c in N.rights]
            if kids and kids[-1].dep_ == "prep" and kids[-1].lower_ in D.LOCATIVE_PREPS:
                pp_node, skip = b.span(kids[-1]), frozenset({kids[-1].i})
            else:
                return out
        if any(c.dep_ in ("relcl", "acl") for c in N.children):
            return out
        q = p.copy()
        q.subj = Item("subj", node=b.span(N, skip=skip), kind="np")
        q.feats = b.features(N)
        q.post = [Item("prep", node=pp_node)] + rest
        q.agree_changed = True
        q.add("removed existential 'there'", 0.2)
        if b.ok(0.2):
            out.append(q)
    elif p.subj is not None and p.subj.kind == "np" and p.subj.tok is not None:
        N = p.subj.tok
        if N.tag_ == "PRP" or not _indefinite(N) or vg.negated:
            return out
        if not p.post or p.post[0].role != "prep" or p.post[0].tok.lower_ not in D.LOCATIVE_PREPS:
            return out
        if any(it.role in ("attr", "acomp") for it in p.post):
            return out
        q = p.copy()
        q.subj = Item("subj", node=lit("there"), kind="pron")
        q.feats = b.features(N)
        q.post.insert(0, Item("attr", tok=N))
        q.agree_changed = True
        q.add("existential 'there'", 0.2)
        if b.ok(0.2):
            out.append(q)
    return out


def _indefinite(N) -> bool:
    dets = [c for c in N.children if c.dep_ in ("det", "nummod", "amod") and
            (c.lower_ in ("a", "an", "some", "several", "many", "few", "numerous", "two", "three",
                          "four", "five") or c.like_num)]
    if any(c.dep_ == "det" and c.lower_ in ("the", "this", "that", "these", "those", "no", "every",
                                            "each", "any") for c in N.children):
        return False
    if any(c.dep_ == "poss" for c in N.children):
        return False
    if dets:
        return True
    return N.tag_ == "NNS"


def step_neg_antonym(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    vg = p.vg
    out: List[Plan] = []
    if vg is None or vg.lemma != "be" or vg.nonfinite or a.rigid or "antonym" in b.cfg.disabled:
        return out
    ac = p.find("acomp")
    if ac is None or ac.tok is None or list(ac.tok.lefts):
        return out
    adj = ac.tok.lemma_.lower()
    if ac.tok.tag_ != "JJ":
        return out
    # only "not X" -> "unX" and "unX" -> "not X"; never "X" -> "not unX"
    if vg.negated:
        ant = b.lex.neg_antonyms.get(adj)
    else:
        ant = b.lex.neg_bases.get(adj)
    if ant is None:
        return out
    if a.negative_polarity:
        return out
    if vg.negated and vg.neg_tok is None:
        return out
    cost = 0.3 if adj in CONTRARY else 0.2
    if not b.ok(cost):
        return out
    q = p.copy()
    q.vg.negated = not vg.negated
    q.vg.neg_tok = None
    q.agree_changed = True
    k = _idx(q.post, ac)
    q.post[k] = Item("acomp", node=b.span(ac.tok, overrides={ac.tok.i: ant}))
    q.add(f"{'not ' if vg.negated else ''}{adj} → {'' if vg.negated else 'not '}{ant}", cost)
    out.append(q)
    return out


def step_comparative(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    vg = p.vg
    out: List[Plan] = []
    if vg is None or vg.lemma != "be" or vg.nonfinite or a.rigid or "comparative" in b.cfg.disabled:
        return out
    if p.subj is None or p.subj.kind != "np" or not _is_np(p.subj.tok) or vg.negated:
        return out
    ac = p.find("acomp")
    if ac is None or ac.tok is None:
        return out
    J = ac.tok
    than = [c for c in J.children if c.dep_ == "prep" and c.lower_ == "than"]
    if len(than) != 1:
        return out
    Y = next((c for c in than[0].children if c.dep_ == "pobj"), None)
    if not _is_np(Y) or (Y.like_num and not any(c.dep_ == "det" for c in Y.children)) \
            or len(list(than[0].children)) != 1:
        return out
    more = [c for c in J.children if c.dep_ == "advmod" and c.lower_ in ("more", "less")]
    degree = [c for c in J.lefts if c.dep_ in ("advmod", "npadvmod") and c not in more]
    others = [c for c in J.children if c not in than and c not in more and c not in degree]
    if others:
        return out
    lemma = J.lemma_.lower()
    forms = []
    if J.tag_ == "JJR" and not more:
        ant = b.lex.cmp_antonyms.get(lemma)
        if ant:
            forms.append((compare(ant, "cmp"), f"comparative converse ({J.text} → {compare(ant, 'cmp')})", 0.2))
        if not degree:
            forms.append((f"less {lemma}", f"comparative converse ({J.text} → less {lemma})", 0.4))
    elif more and J.tag_ == "JJ":
        m = more[0].lower_
        if m == "more":
            ant = b.lex.cmp_antonyms.get(lemma)
            if ant:
                forms.append((compare(ant, "cmp"), f"comparative converse (more {lemma} → {compare(ant, 'cmp')})", 0.2))
            forms.append((f"less {lemma}", f"comparative converse (more → less {lemma})", 0.2))
        else:
            forms.append((f"more {lemma}", f"comparative converse (less → more {lemma})", 0.2))
    for adj_text, label, cost in forms:
        if not b.ok(cost):
            continue
        q = p.copy()
        q.subj = Item("subj", tok=Y, kind="np")
        q.feats = b.features(Y)
        q.agree_changed = True
        k = _idx(q.post, ac)
        parts = [b.span(d) for d in degree] + [lit(adj_text), lit("than"), b.np(p.subj.tok, "acc")]
        q.post[k] = Item("acomp", node=Seq(parts))
        q.add(label, cost)
        out.append(q)
    return out


def step_extraposition(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    vg = p.vg
    out: List[Plan] = []
    if vg is None or vg.lemma != "be" or vg.nonfinite or a.rigid or "extraposition" in b.cfg.disabled:
        return out
    if a.kind not in ("main", "conj", "ccomp"):
        return out
    S = p.subj
    if S is None:
        return out
    if S.tok is not None and S.tok.lower_ == "it" and S.tok.dep_ == "nsubj":
        ac = p.find("acomp")
        if ac is None:
            return out
        k = _idx(p.post, ac)
        if k + 1 >= len(p.post):
            return out
        x = p.post[k + 1]
        to_inf = x.role == "xcomp" and any(c.dep_ == "aux" and c.tag_ == "TO" for c in x.tok.children)
        that_cl = x.role == "ccomp" and any(c.dep_ == "mark" and c.lower_ == "that" for c in x.tok.children)
        if not (to_inf or that_cl):
            return out
        cost = 0.35 if to_inf else 0.45
        if not b.ok(cost):
            return out
        q = p.copy()
        q.subj = Item("subj", node=b.span(x.tok), kind="clause")
        q.feats = (3, "sg")
        q.post.pop(k + 1)
        q.agree_changed = True
        q.add("clausal subject (no extraposition)", cost)
        out.append(q)
    elif S.tok is not None and S.tok.dep_ == "csubj" and any(c.dep_ == "aux" and c.tag_ == "TO" for c in S.tok.children):
        if not p.post or p.post[0].role not in ("acomp", "attr") or not b.ok(0.2):
            return out
        q = p.copy()
        q.subj = Item("subj", node=lit("it"), kind="pron")
        q.feats = (3, "sg")
        q.post.insert(1, Item("xcomp", node=b.span(S.tok)))
        q.agree_changed = True
        q.add("extraposition with 'it'", 0.2)
        out.append(q)
    return out


def step_gerund(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    vg = p.vg
    out: List[Plan] = []
    if vg is None or vg.lemma not in D.ASPECTUAL or vg.progressive or "gerund" in b.cfg.disabled:
        return out
    x = p.find("xcomp")
    if x is None or x.tok is None:
        return out
    X = x.tok
    # Object control and modal would-like do not license a gerund alternation.
    if p.find('dobj') is not None or p.find('iobj') is not None or any(c.dep_ in {'nsubj','nsubjpass'} for c in X.children) or (vg.lemma=='like' and vg.modal=='would'):return out
    if any(c.dep_ == "aux" and c.tag_ == "TO" for c in X.children) and X.tag_ == "VB":
        nf, label = "ing", "infinitive → gerund"
    elif X.tag_ == "VBG" and not any(c.dep_ == "aux" for c in X.children):
        nf, label = "to", "gerund → infinitive"
    else:
        return out
    node = b.clause(X, nf=nf)
    if node is None or not b.ok(0.12):
        return out
    q = p.copy()
    q.post[_idx(q.post, x)] = Item("xcomp", node=node)
    q.add(label, 0.12)
    out.append(q)
    return out


def step_relative(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    vg = p.vg
    out: List[Plan] = []
    if "relative" in b.cfg.disabled or vg is None:
        return out
    if a.kind == "relcl" and a.restrictive and not a.rigid:
        if p.rel is not None and a.rel_role == "dobj" and p.rel.tok is not None \
                and p.rel.tok.lower_ in ("that", "which", "who", "whom"):
            q = p.copy()
            q.rel = None
            q.add("dropped relative pronoun", 0.1)
            out.append(q)
        if a.rel_role is None and p.rel is None and p.subj is not None and vg.nonfinite is None \
                and p.find("dobj") is None and not any(t.tag_ in {'WDT','WP','WP$','WRB'} and t.head.pos_=='ADP' for t in a.v.subtree):
            q = p.copy()
            q.rel = Item("rel", node=_rel_alt(b, a.antecedent))
            q.add("added relative pronoun", 0.1)
            out.append(q)
        if p.subj is not None and p.subj.kind == "rel" and vg.nonfinite is None and not vg.modal \
                and not vg.perfect and not vg.negated and not p.mid and not p.prevg:
            q = p.copy()
            ok = True
            if vg.progressive and not vg.passive:
                q.vg.progressive = False
                q.vg.nonfinite = "ing"
            elif vg.passive and not vg.progressive:
                q.vg.passive = False
                q.vg.nonfinite = "en"
            elif vg.lemma == "be" and not vg.progressive and not vg.passive and p.post \
                    and p.post[0].role in ("prep",) and not any(it.role == "attr" for it in p.post):
                q.vg = None
            else:
                ok = False
            if ok:
                q.subj = None
                q.feats = b.features(a.antecedent) if a.antecedent is not None else (3, "sg")
                q.agree_changed = True
                q.add("reduced relative clause", 0.15)
                out.append(q)
    if a.kind == "acl" and vg.nonfinite in ("ing", "en") and not vg.negated and a.antecedent is not None:
        ante = a.antecedent
        # A misattached participle can be the only predicate of a copular
        # question. Turning it into a relative would leave that question bare.
        if ante.dep_=='nsubj' and ante.head.lemma_=='be' and not any(c.dep_ in {'attr','acomp','prep','oprd'} for c in ante.head.children):return out
        # Parser tags alone cannot turn a nominal “oven” into a participle.
        expected=verb_form(a.v.lemma_, 'ger' if vg.nonfinite=='ing' else 'pastpart')
        if expected.lower()!=a.v.lower_:return out
        if vg.nonfinite=='ing' and a.v.lemma_.lower() in {'consist','contain','include','resemble','belong','own','use'}:return out
        # A modifier of one conjunct must not inherit the whole coordination's agreement.
        if any(c.dep_=='conj' for c in ante.children):return out
        if a.v.i == ante.i + 1 and ante.pos_ in ("NOUN", "PROPN", "PRON") and b.ok(0.2):
            q = p.copy()
            q.subj = Item("subj", node=_rel_alt(b, ante, subject=True), kind="relword")
            q.feats = b.features(ante)
            q.vg.tense = _sentence_tense(b, a.v)
            if vg.nonfinite == "ing":
                q.vg.progressive = True
            else:
                q.vg.passive = True
            q.vg.nonfinite = None
            q.agree_changed = True
            q.add("participle → relative clause", 0.2)
            out.append(q)
    return out


def _adjacent_to_head(v) -> bool:
    """ccomp directly follows its verb or the verb's object ("told me (that) ...")."""
    head = v.head
    lo = v.left_edge.i
    if lo == head.i + 1:
        return True
    prev = [c for c in head.children if c.i < lo and c.i > head.i]
    return bool(prev) and all(c.dep_ in ("dobj", "dative") for c in prev) and prev[-1].right_edge.i == lo - 1


def _sentence_tense(b: Builder, t) -> str:
    root = t
    while root.head.i != root.i:
        root = root.head
    toks = [root] + [c for c in root.children if c.dep_ in ("aux", "auxpass")]
    if any(x.tag_ == "VBD" for x in toks):
        return "past"
    return "present"


def _rel_alt(b: Builder, ante, subject: bool = False) -> Node:
    if ante is not None and b.is_person(ante):
        words = ["who", "that"]
    else:
        words = ["that", "which"]
    return Alt([(lit(words[0]), None, 0.0), (lit(words[1]), f"relative pronoun '{words[1]}'", 0.05)], "lex")


def rel_node(b: Builder, t, a: Analysis, role: str) -> Node:
    base = Lit([b.tok(t)])
    low = t.lower_
    if low not in ("that", "which", "who", "whom") or not a.restrictive or "relative" in b.cfg.disabled:
        return base
    person = low in ("who", "whom") or (a.antecedent is not None and b.is_person(a.antecedent))
    cands = ["who", "that"] if person else ["that", "which"]
    opts = [(base, None, 0.0)]
    for w in cands:
        if w != low:
            opts.append((lit(w), f"{low} → {w}", 0.08))
    return Alt(opts, "lex")


def step_mark(b: Builder, p: Plan, a: Analysis) -> List[Plan]:
    out: List[Plan] = []
    vg = p.vg
    if vg is None:
        return out
    if a.kind == "advcl" and p.mark is not None and p.mark.tok is not None and vg.nonfinite is None \
            and "unless" not in b.cfg.disabled and not a.negative_polarity:
        m = " ".join(x.lower_ for x in p.mark.tok.subtree)
        if m == "unless" and not vg.negated and b.ok(0.15):
            q = p.copy()
            q.mark = Item("mark", node=lit("if"), zone="mark")
            q.vg.negated = True
            q.vg.neg_tok = None
            q.agree_changed = True
            q.add("unless → if … not", 0.15)
            out.append(q)
        if m == "if" and vg.negated and vg.neg_tok is not None and b.ok(0.2):
            q = p.copy()
            q.mark = Item("mark", node=lit("unless"), zone="mark")
            q.vg.negated = False
            q.vg.neg_tok = None
            q.agree_changed = True
            q.add("if … not → unless", 0.2)
            out.append(q)
    if a.kind == "ccomp" and "complementizer" not in b.cfg.disabled and not a.variant.get("bare"):
        head = a.v.head
        interrogative=any(t.tag_ in {'WDT','WP','WP$','WRB'} or t.lower_ in {'whether','if'} for t in a.v.subtree)
        if head.lemma_.lower() in D.THAT_VERBS and a.v.i > head.i and vg.nonfinite is None and not interrogative:
            if p.mark is not None and p.mark.tok is not None and p.mark.tok.lower_ == "that":
                q = p.copy()
                q.mark = None
                q.add("dropped 'that'", 0.05)
                out.append(q)
            elif p.mark is None and p.subj is not None and p.subj.kind in ("np", "expl") and not p.front \
                    and _adjacent_to_head(a.v) and not any(t.text in ('"', "“", "”", "'") for t in a.v.head.subtree):
                q = p.copy()
                q.mark = Item("mark", node=lit("that"), zone="mark")
                q.add("added 'that'", 0.05)
                out.append(q)
    return out


def step_adjuncts(b: Builder, p: Plan, a: Analysis, second: bool = False) -> List[Plan]:
    out: List[Plan] = []
    if "adjuncts" in b.cfg.disabled or a.rigid or p.vg is None:
        return out
    allowed = {"main": {"front", "mid", "end"}, "conj": {"front", "mid", "end"},
               "ccomp": {"mid", "end"}}.get(a.kind, {"mid", "end"})
    if p.subj is None and a.kind not in ("main",):
        allowed = allowed - {"front"}
    if a.variant.get("bare") or a.variant.get("subj_drop"):
        allowed = allowed - {"front"}
    blocking = any(it.role in ("ccomp", "xcomp") for it in p.post)
    zones = (("front", p.front), ("mid", p.mid), ("end", p.post))
    for zname, items in zones:
        for it in items:
            if not it.mobility or it.moved or it.tok is None:
                continue
            for target in sorted((it.mobility & allowed) - {zname}):
                if target == "front":
                    if any(x.mobility or x.role not in ("cc",) for x in p.front):
                        continue
                if target == "end" and (blocking or a.vp_conj) and not (a.vp_conj and it.kind == "advcl" and not blocking):
                    continue
                if target == "mid" and (it.kind != "adv" or p.vg.nonfinite == "to"):
                    continue
                q = p.copy()
                lst = getattr(q, {"front": "front", "mid": "mid", "end": "post"}[zname])
                lst.remove(next(x for x in lst if x is it))
                new = Item(it.role, tok=it.tok, node=it.node, zone=target, mobility=it.mobility,
                           kind=it.kind, case=it.case, variant=it.variant, moved=True)
                if target == "front":
                    new.trail = True
                    q.front.append(new)
                elif target == "mid":
                    q.mid.append(new)
                else:
                    if it.kind == "advcl":
                        mk = next((c for c in it.tok.children if c.dep_ == "mark"), None)
                        mtext = " ".join(x.lower_ for x in mk.subtree) if mk is not None else ""
                        new.lead = mtext in D.COMMA_MARKS
                        pos = len(q.post)
                        while pos > 0 and q.post[pos - 1].role in ("cc", "conj", "punct") and not a.vp_conj:
                            pos -= 1
                    elif it.kind == "adv":
                        pos = _arg_end(q.post)
                    else:
                        pos = len(q.post)
                        for j, x in enumerate(q.post):
                            if x.role in ("advcl", "cc", "conj") or (x.role == "punct"):
                                pos = j
                                break
                    q.post.insert(pos, new)
                label = f"moved '{_short(it.tok)}' to {target}"
                q.add(label, 0.1)
                if q.cost <= b.cfg.max_plan_cost:
                    out.append(q)
    if not second:
        more = []
        for q in out:
            more.extend(step_adjuncts(b, q, a, second=True))
        out.extend(more)
    return out


STEPS = [
    ("lexeme", step_lexeme),
    ("voice", step_voice),
    ("dative", step_dative),
    ("particle", step_particle),
    ("existential", step_existential),
    ("antonym", step_neg_antonym),
    ("comparative", step_comparative),
    ("extraposition", step_extraposition),
    ("gerund", step_gerund),
    ("relative", step_relative),
    ("mark", step_mark),
    ("adjuncts", step_adjuncts),
]


def _sig(p: Plan):
    def iid(it):
        if it is None:
            return None
        ref = it.tok.i if it.tok is not None else id(it.node)
        var = tuple(sorted((k, getattr(v, "i", v)) for k, v in it.variant.items())) if it.variant else ()
        return (it.role, ref, it.lead, it.trail, it.case, var, it.node is not None and id(it.node))
    vg = p.vg
    vgs = None if vg is None else (vg.lemma, vg.tense, vg.modal, vg.perfect, vg.progressive, vg.passive,
                                   vg.negated, vg.nonfinite, tuple(vg.choices or ()), vg.syn)
    return (iid(p.mark), iid(p.rel), tuple(map(iid, p.front)), iid(p.subj), tuple(map(iid, p.prevg)),
            vgs, tuple(map(iid, p.mid)), tuple(map(iid, p.post)), p.feats)


def generate_plans(b: Builder, a: Analysis) -> List[Plan]:
    plans = [a.plan]
    if a.rigid:
        steps = [s for s in STEPS if s[0] in ("mark",)]
    else:
        steps = STEPS
    for name, step in steps:
        if name in b.cfg.disabled:
            continue
        new: List[Plan] = []
        seen = set()
        for p in plans:
            for q in [p] + step(b, p, a):
                if q is not p and q.cost > b.cfg.max_plan_cost:
                    continue
                s = _sig(q)
                if s in seen:
                    continue
                seen.add(s)
                new.append(q)
        plans = new[: b.cfg.max_plans]
    return plans


# ============================================================== restructuring
def _subject_of(t):
    return next((c for c in t.children if c.dep_ in ("nsubj", "nsubjpass")), None)


PRON_CLASS = {"he": "m", "him": "m", "his": "m", "she": "f", "her": "f", "hers": "f",
              "it": "n", "its": "n", "they": "p", "them": "p", "their": "p", "theirs": "p"}


def _agrees(b: Builder, pron, n) -> bool:
    low = pron.lower_
    if n.tag_ == "PRP":
        return PRON_CLASS.get(low) is not None and PRON_CLASS.get(low) == PRON_CLASS.get(n.lower_)
    plural = n.tag_ in ("NNS", "NNPS") or any(c.dep_ == "conj" for c in n.children)
    if low in ("he", "him", "his", "she", "her", "hers"):
        return not plural and (b.is_person(n) or (n.tag_ == "NNP" and n.ent_type_ not in ("ORG", "GPE", "LOC", "FAC")))
    if low in ("it", "its"):
        return not plural and not b.is_person(n)
    if low in ("they", "them", "their", "theirs"):
        return plural or b.is_org(n)
    return False


def coref_swap(b: Builder, mover, stayer, stayer_excl=frozenset(), mover_excl=frozenset()):
    """``mover`` will now be realised before ``stayer``.  Returns variant dicts
    (for mover, for stayer) that keep pronouns after their antecedents, or None
    if a pronoun in the mover could refer forward into the stayer."""
    if _elliptical(mover) or _elliptical(stayer):
        return None
    ms, ss = _subject_of(mover), _subject_of(stayer)
    mv, sv = {}, {}
    swapped = None
    if ms is not None and ss is not None and ms.tag_ == "PRP" and ms.lower_ in ("he", "she", "it", "they") \
            and ss.tag_ != "PRP" and ss.pos_ in ("NOUN", "PROPN") and _agrees(b, ms, ss):
        mv = {"subj_from": ss}
        sv = {"subj_pron": ms.lower_}
        swapped = ms
    stay_nps = [n for n in b._covered(stayer, stayer_excl) if n.pos_ in ("NOUN", "PROPN")]
    for t in b._covered(mover, mover_excl):
        if (swapped is not None and t.i == swapped.i) or t.lower_ not in THIRD or t.tag_ not in ("PRP", "PRP$"):
            continue
        if any(_agrees(b, t, n) for n in stay_nps):
            return None
    return mv, sv


def _elliptical(v) -> bool:
    """'his sister can' / 'so does she': an auxiliary standing in for a VP."""
    if v.tag_ == "MD" or (v.pos_ == "AUX" and v.lemma_ in ("do", "have", "be")):
        comps = {"acomp", "attr", "dobj", "xcomp", "ccomp", "oprd", "prep", "advmod", "npadvmod"}
        return not any(c.dep_ in comps for c in v.children)
    return False


def _adjacent_commas(b: Builder, head, t) -> set:
    out = set()
    for c in head.children:
        if c.dep_ == "punct" and c.text == "," and (c.i == t.left_edge.i - 1 or c.i == t.right_edge.i + 1):
            out.add(c.i)
    return out


def restructure(b: Builder, a: Analysis) -> list:
    if a.rigid or a.variant or a.kind not in ("main", "conj"):
        return []
    out = []
    out += _linking(b, a)
    out += _according_to(b, a)
    out += _cleft(b, a)
    return out


def _linking(b: Builder, a: Analysis) -> list:
    if "linking" in b.cfg.disabled:
        return []
    p, v = a.plan, a.v
    advcls = [it for it in p.front + p.post if it.role == "advcl" and it.tok is not None]
    if len(advcls) != 1:
        return []
    x = advcls[0].tok
    mk = next((c for c in x.children if c.dep_ == "mark"), None)
    if mk is None:
        return []
    mtext = " ".join(t.lower_ for t in mk.subtree)
    if mtext in D.CAUSAL_MARKS:
        forms = [("so", 0.2), ("as a result", 0.35)]
    elif mtext in D.CONCESSIVE_MARKS:
        forms = [("but", 0.2), ("however", 0.3)]
    else:
        return []
    forms = [f for f in forms if b.ok(f[1])]
    if not forms:
        return []
    excl = frozenset(set(a.exclude) | {x.i} | _adjacent_commas(b, v, x))
    plain_main = b.clause(v, excl)
    if plain_main is None:
        return []
    if x.i > v.i:
        sw = coref_swap(b, x, v, stayer_excl=excl)
        if sw is None:
            return []
        mv, sv = sw
    else:
        mv, sv = {}, {}
    X = b.clause(x, drop_mark=True, **mv)
    Y = b.clause(v, excl, **sv) if sv else plain_main
    if X is None or Y is None:
        return []
    out = []
    for word, cost in forms:
        if word == "so":
            node = Seq([X, lit(","), lit("so"), Y])
            label = f"'{mtext}' clause → ', so'"
        elif word == "as a result":
            node = Seq([X, lit("."), lit("as a result"), lit(","), Y])
            label = f"'{mtext}' clause → '. As a result,'"
        elif word == "but":
            node = Seq([X, lit(","), lit("but"), Y])
            label = f"'{mtext}' clause → ', but'"
        else:
            node = Seq([X, lit("."), lit("however"), lit(","), Y])
            label = f"'{mtext}' clause → '. However,'"
        out.append((node, label, cost))
    return out


def _according_to(b: Builder, a: Analysis) -> list:
    p = a.plan
    vg = p.vg
    if "reporting" in b.cfg.disabled or vg is None or vg.lemma not in D.SAY_VERBS:
        return []
    if vg.passive or vg.negated or vg.modal or vg.nonfinite or not b.ok(0.3):
        return []
    if p.subj is None or p.subj.kind != "np" or p.front or p.prevg or p.mid:
        return []
    if len(p.post) != 1 or p.post[0].role != "ccomp":
        return []
    c = p.post[0].tok
    node = b.clause(c, bare=True)
    if node is None:
        return []
    return [(Seq([lit("according to"), b.np(p.subj.tok, "acc"), lit(","), node]),
             f"'{vg.lemma}' → 'according to'", 0.3)]


def _cleft(b: Builder, a: Analysis) -> list:
    p = a.plan
    vg = p.vg
    if "cleft" in b.cfg.disabled or not b.ok(0.45) or vg is None or vg.nonfinite or vg.negated:
        return []
    if a.kind != "main" or p.subj is None or p.subj.kind != "np" or p.subj.tok.tag_ == "PRP":
        return []
    if p.front or vg.lemma == "be" or not _is_np(p.subj.tok):
        return []
    S = p.subj.tok
    rest = b.clause(a.v, a.exclude, subj_drop=True)
    if rest is None:
        return []
    be = "was" if vg.tense == "past" else "is"
    rel = "who" if b.is_person(S) else "that"
    return [(Seq([lit("it"), lit(be), b.np(S, "nom"), lit(rel), rest]), "cleft sentence", 0.45)]


# ------------------------------------------------------------ sentence level
def sentence_level(b: Builder, root, excl: frozenset) -> Optional[Node]:
    node = _coordination(b, root, excl)
    if node is None:
        node = _so_pattern(b, root, excl)
    return node


def _coordination(b: Builder, root, excl) -> Optional[Node]:
    conjs = [c for c in root.children if c.dep_ == "conj" and c.pos_ in ("VERB", "AUX")
             and c.i not in excl and any(k.dep_ in SUBJ_DEPS for k in c.children)]
    if len(conjs) != 1:
        return None
    y = conjs[0]
    ccs = [c for c in root.children if c.dep_ == "cc" and root.i < c.i < y.left_edge.i]
    if len(ccs) != 1:
        return None
    cc = ccs[0]
    comma = next((c for c in root.children if c.dep_ == "punct" and c.i == cc.i - 1 and c.text == ","), None)
    if any(c.i > y.right_edge.i and c.i not in excl for c in root.children):
        return None
    ex = frozenset(set(excl) | {cc.i, y.i} | ({comma.i} if comma is not None else set()))
    X = b.clause(root, ex)
    Y = b.clause(y)
    if X is None or Y is None:
        return None
    word = cc.lower_
    if not (b.is_verified(root, ex) and b.is_verified(y)):
        # one side is not understood: keep the coordination as is
        return Seq([X, Lit([b.tok(comma)]) if comma is not None else None, Lit([b.tok(cc)]), Y])
    sep = Lit([b.tok(comma)]) if comma is not None else None
    opts = [(Seq([X, sep, Lit([b.tok(cc)]), Y]), None, 0.0)]
    if "linking" in b.cfg.disabled:
        return alt(opts)

    def add(node, label, cost):
        if node is not None and b.ok(cost):
            opts.append((node, label, cost))

    for rule in b.lex.coords.get(word, []):
        for w, c in rule.alts:
            add(Seq([X, lit(","), lit(w), Y]), f"{word} → {w}", c)
    if word == "but":
        add(Seq([lit("although"), X, lit(","), Y]), "', but' → 'although'", 0.2)
        add(Seq([X, lit("."), lit("however"), lit(","), Y]), "', but' → '. However,'", 0.25)
        sw = coref_swap(b, y, root, stayer_excl=ex)
        if sw is not None:
            Y2 = b.clause(y, **sw[0]) if sw[0] else Y
            X2 = b.clause(root, ex, **sw[1]) if sw[1] else X
            if Y2 is not None and X2 is not None:
                add(Seq([Y2, lit(","), lit("although"), X2]), "', but' → ', although' (reordered)", 0.3)
    elif word == "and":
        add(Seq([X, lit("."), Y]), "split into two sentences", 0.2)
    elif word == "so":
        add(Seq([lit("because"), X, lit(","), Y]), "', so' → 'because'", 0.2)
        add(Seq([X, lit("."), lit("as a result"), lit(","), Y]), "', so' → '. As a result,'", 0.3)
        sw = coref_swap(b, y, root, stayer_excl=ex)
        if sw is not None:
            Y2 = b.clause(y, **sw[0]) if sw[0] else Y
            X2 = b.clause(root, ex, **sw[1]) if sw[1] else X
            if Y2 is not None and X2 is not None:
                add(Seq([Y2, lit("because"), X2]), "', so' → 'because' (reordered)", 0.25)
    return alt(opts)


def _so_pattern(b: Builder, root, excl) -> Optional[Node]:
    """spaCy parses 'X, so Y' as Y with a preceding ccomp X and advmod 'so'."""
    cs = [c for c in root.children if c.dep_ == "ccomp" and c.i < root.i]
    if len(cs) != 1:
        return None
    c = cs[0]
    so = [k for k in root.children if k.dep_ == "advmod" and k.lower_ == "so" and k.i > c.right_edge.i]
    if len(so) != 1:
        return None
    s = so[0]
    comma = next((k for k in root.children if k.dep_ == "punct" and c.right_edge.i < k.i < s.i), None)
    if not any(k.dep_ in SUBJ_DEPS for k in c.children):
        return None
    ex = frozenset(set(excl) | {c.i, s.i} | ({comma.i} if comma is not None else set()))
    X = b.clause(c, as_main=True)
    Y = b.clause(root, ex)
    if X is None or Y is None or not b.is_verified(root, ex):
        return None
    opts = [(Seq([X, Lit([b.tok(comma)]) if comma is not None else None, Lit([b.tok(s)]), Y]), None, 0.0)]
    if "linking" in b.cfg.disabled:
        return alt(opts)

    def add(node, label, cost):
        if node is not None and b.ok(cost):
            opts.append((node, label, cost))

    add(Seq([lit("because"), X, lit(","), Y]), "', so' → 'because'", 0.2)
    add(Seq([X, lit("."), lit("as a result"), lit(","), Y]), "', so' → '. As a result,'", 0.3)
    add(Seq([X, lit(";"), lit("therefore"), lit(","), Y]), "', so' → '; therefore,'", 0.3)
    root_subj = _subject_of(root)
    c_subj = _subject_of(c)
    sw = coref_swap(b, root, c, mover_excl=ex)
    if sw is not None:
        Y2 = b.clause(root, ex, **sw[0]) if sw[0] else Y
        X2 = b.clause(c, as_main=True, **sw[1]) if sw[1] else X
        if Y2 is not None and X2 is not None:
            add(Seq([Y2, lit("because"), X2]), "', so' → 'because' (reordered)", 0.25)
    return alt(opts)


# ------------------------------------------------------------------- NP level
def np_variants(b: Builder, t, skip) -> Optional[Node]:
    if "possessive" in b.cfg.disabled or not b.ok(0.3) or t.pos_ != "NOUN":
        return None
    poss = [c for c in t.children if c.dep_ == "poss" and c.i not in skip]
    if poss:
        c = poss[0]
        if c.pos_ not in ("NOUN", "PROPN") or c.ent_type_ == "PERSON" or b.is_person(c):
            return None
        case = [k for k in c.children if k.dep_ == "case"]
        if not case or len(list(c.subtree)) > 5:
            return None
        if any(k.dep_ == "det" for k in t.children) or list(t.rights) or t.dep_ == "compound":
            return None
        ident = b.flat_node(t, skip)
        left = [k for k in t.lefts if k.i != c.i and k.i not in skip]
        var = Seq([lit("the")] + [b.span(k) for k in left] + [b.word(t), lit("of"),
                                                              b.span(c, skip=frozenset(k.i for k in case))])
        return Alt([(ident, None, 0.0), (var, "possessive → 'of' phrase", 0.3)])
    dets = [k for k in t.children if k.dep_ == "det"]
    rights = list(t.rights)
    if len(dets) == 1 and dets[0].lower_ == "the" and len(rights) == 1 and rights[0].dep_ == "prep" \
            and rights[0].lower_ == "of" and t.lemma_.lower() not in D.PARTITIVE_NOUNS:
        pp = rights[0]
        m = next((g for g in pp.children if g.dep_ == "pobj"), None)
        if m is None or len(list(pp.children)) != 1 or list(m.rights):
            return None
        if not (m.ent_type_ in ("PERSON", "ORG") or (b.is_org(m) and any(k.lower_ == "the" for k in m.children))):
            return None
        if len(list(m.subtree)) > 4 or m.tag_ == "PRP":
            return None
        mark = "'" if m.tag_ in ("NNS", "NNPS") and m.text.endswith("s") else "'s"
        ident = b.flat_node(t, skip)
        left = [k for k in t.lefts if k.dep_ != "det"]
        var = Seq([b.span(m), Lit([Tok(mark)])] + [b.span(k) for k in left] + [b.word(t)])
        return Alt([(ident, None, 0.0), (var, "'of' phrase → possessive", 0.3)])
    return None
