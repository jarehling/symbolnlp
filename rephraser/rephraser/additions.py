"""Fifteen guarded construction additions, composed as source-token edits.

Surface frames can recover a small number of explicit constructions when the
statistical parser mislabels a noun or imperative. They do not license general
POS guessing. Identity remains the first path; edits never overlap on a path.
"""
from dataclasses import dataclass
from functools import lru_cache
import re
from .lattice import Alt, Lit, Seq, Tok, lit
from .morphology import TAG_TO_FORM, verb_form, pronoun_case

RULES = {
    'role_question': 'Role question to nominal role construction',
    'appearance_predicate': 'Appearance look to appear before a color adjective',
    'density_comparative': 'Denser to more dense',
    'difference_question': 'Difference question to differ construction',
    'shared_possessive': 'Coordinated possessions to shared of-phrase',
    'strength_threshold': 'Too weak to to not strong enough to',
    'institutional_young': 'Young state to state in its early years',
    'example_including': 'Such as to including for exemplification',
    'intellectual_views': 'Views of to views about in an intellectual frame',
    'alliance_system': 'System of alliances to alliance system',
    'resultative_transform': 'Turn an abstract entity into to transform into',
    'symbolic_stand_for': 'Symbolize to stand for',
    'musical_bridge': 'Bridge musical periods to form a bridge between',
    'material_instruction': 'Sculpt object from material to use material to sculpt object',
    'explanation_request': 'Direct how/why question to explain request (opt-in)',
}
LEXICAL = {'appearance_predicate','density_comparative','example_including',
           'intellectual_views','resultative_transform','symbolic_stand_for'}


@dataclass(frozen=True)
class Edit:
    start: int
    end: int
    tokens: tuple
    rule: str


def edits(b, sent):
    ts=list(sent)
    words=[t.lower_ for t in ts]
    out=[]
    quoted=[(m.start(),m.end()) for m in re.finditer(r'"[^"\n]*"|“[^”\n]*”|`[^`]*`',b.doc.text)]
    def copied(tokens): return [b.tok(t) for t in tokens]
    def generated(*words): return list(lit(*words).toks)
    def add(rule,i,j,replacement):
        if rule in b.cfg.disabled or (rule in LEXICAL and not b.cfg.synonyms):return
        if i>=j:return
        if any(ts[i].idx<end and ts[j-1].idx+len(ts[j-1])>start for start,end in quoted):return
        out.append(Edit(ts[i].i,ts[j-1].i+1,tuple(replacement),rule))
    def form(t,lemma):
        tag=t.tag_
        return verb_form(lemma,TAG_TO_FORM[tag]) if t.pos_=='VERB' and tag in TAG_TO_FORM else None
    negative=any(w in {'not',"n't",'never','hardly','scarcely'} for w in words)
    # Explicit interrogative frame, without relying on a correct parse of its NP.
    if len(ts)>5 and words[:2]==['what','role'] and words[2] in {'does','do','did'}:
        for k in range(4,len(ts)-1):
            if words[k:k+2]==['play','in']:
                subject=ts[3:k]
                if subject and all(t.is_alpha and t.pos_ not in {'AUX','SCONJ','CCONJ'} for t in subject):
                    subj=[Tok(pronoun_case(t.text,'acc'),t.i) if t.tag_=='PRP' else b.tok(t) for t in subject]
                    add('role_question',0,k+1,generated('what','was' if words[2]=='did' else 'is','the','role','of')+subj)
                break
    if len(ts)>7 and words[:5]==['what','is','the','difference','between'] and words[-1]=='?':
        body=ts[5:-1]
        conjunctions=[i for i,t in enumerate(body) if t.lower_=='and']
        if len(conjunctions)==1 and not any(t.like_num for t in body) and all(t.pos_ not in {'VERB','AUX','SCONJ'} and not t.is_punct for t in body):
            k=conjunctions[0]
            if k>0 and k<len(body)-1:
                add('difference_question',0,len(ts),generated('how','do')+copied(body)+generated('differ','?'))
    for i,t in enumerate(ts):
        if t.lemma_=='look' and t.pos_=='VERB':
            if any(c.dep_=='acomp' and c.lower_ in {'green','red','blue','white','black','yellow','brown','gray','grey','orange','purple'} for c in t.children):
                f=form(t,'appear')
                if f:add('appearance_predicate',i,i+1,generated(f))
        if t.lower_=='denser' and (t.tag_=='JJR' or (t.text=='denser' and i>0 and ts[i-1].lemma_=='be' and any(x.lemma_ in {'solid','liquid','material','substance','metal','gas','ice','water'} for x in ts[:i]))):
            add('density_comparative',i,i+1,generated('more','dense'))
        if words[i:i+3]==['too','weak','to'] and not negative:
            add('strength_threshold',i,i+2,generated('not','strong','enough'))
        if words[i:i+2]==['such','as'] and i+2<len(ts) and ts[i+2].pos_ in {'NOUN','PROPN','DET'}:
            add('example_including',i,i+2,generated('including'))
        if words[i:i+2]==['views','of'] and i>0 and words[i-1] in {'earlier','prior','scientific','prevailing','philosophical'}:
            topic=next((x for x in ts[i+2:i+5] if x.pos_=='NOUN'),None)
            if topic is not None and topic.lower_ in {'universe','nature','ethics','evolution','society','reality'}:
                add('intellectual_views',i+1,i+2,generated('about'))
        if words[i:i+3]==['system','of','alliances']:
            add('alliance_system',i,i+3,generated('alliance','system'))
        if t.lemma_=='turn' and t.pos_=='VERB':
            obj=next((c for c in t.children if c.dep_=='dobj'),None)
            into=next((c for c in t.children if c.lower_=='into' and c.dep_=='prep'),None)
            if obj is not None and obj.lemma_ in {'conflict','crisis','failure','success','dispute','problem'} and into is not None:
                targets={x.lemma_.lower() for x in into.subtree}
                if targets & {'war','conflict','crisis','failure','success','disaster','problem'}:
                    f=form(t,'transform')
                    if f:add('resultative_transform',i,i+1,generated(f))
        if t.lemma_=='symbolize' and t.pos_=='VERB':
            f=form(t,'stand')
            if f:add('symbolic_stand_for',i,i+1,generated(f,'for'))
        # Conservative recovery of unambiguous bare verbs after question do-support.
        do_question=len(ts)>4 and words[0] in {'what','how'} and words[1] in {'does','do','did'}
        if do_question and t.lower_=='symbolize' and i>3 and words[-1]=='?':
            subject_words=set(words[2:i])
            if subject_words & {'light','symbol','flag','emblem','motif'}:
                add('symbolic_stand_for',i,i+1,generated('stand','for'))
        if t.lower_=='bridge' and do_question and 'music' in words[2:i] and 'periods' in words[i+1:]:
            add('musical_bridge',i,i+1,generated('form','a','bridge','between'))
        elif t.lemma_=='bridge' and t.pos_=='VERB':
            subj=next((c for c in t.children if c.dep_=='nsubj'),None)
            obj=next((c for c in t.children if c.dep_=='dobj'),None)
            if subj is not None and subj.lemma_=='music' and obj is not None and obj.lemma_=='period':
                f=form(t,'form')
                if f:add('musical_bridge',i,i+1,generated(f,'a','bridge','between'))
        if t.lower_=='young' and i+1<len(ts):
            head=ts[i+1]
            end=i+2
            while end<len(ts) and ts[end].dep_=='compound':end+=1
            # Named countries and explicit institutional common nouns only.
            if words[i+1:i+3]==['united','states']:end=i+3
            elif head.lemma_ not in {'nation','republic','state','country'}:continue
            elif head.lemma_=='state' and not any(x.lemma_ in {'govern','found','elect','prosper','independence','nation','republic'} for x in ts):continue
            add('institutional_young',i,end,copied(ts[i+1:end])+generated('in','its','early','years'))
        # Factor a single shared possessor across a coordinated nominal group.
        if t.pos_ in {'NOUN','PROPN'}:
            poss=next((c for c in t.children if c.dep_=='poss'),None)
            conjuncts=[c for c in t.children if c.dep_=='conj' and c.pos_=='NOUN']
            if poss is not None and conjuncts and all(not any(c.dep_ in {'poss','det'} for c in x.children) for x in conjuncts):
                case=next((c for c in poss.children if c.dep_=='case' and c.text in {"'s",'’s'}),None)
                end=max(c.right_edge.i for c in [t]+conjuncts)+1
                if case is not None:
                    start=poss.left_edge.i
                    owner=[x for x in b.doc[start:case.i] if x.i!=case.i]
                    owned=list(b.doc[case.i+1:end])
                    if owner and owned and all(x.pos_ in {'NOUN','PROPN','ADJ','CCONJ','DET'} for x in owned) and not any(x.lower_ in {'every','all','no','each','any'} for x in owner):
                        add('shared_possessive',start-sent.start,end-sent.start,generated('the')+copied(owned)+generated('of')+copied(owner))
    # Positive art imperatives, with exact material and direct-object slots.
    if words and words[0] in {'sculpt','carve','model'} and len(ts)>4 and words[1] in {'a','an','the'}:
        for i in range(3,len(ts)-1):
            if words[i]=='from' and words[i+1] in {'clay','wood','wax','stone'}:
                obj=ts[1:i]
                if all(t.pos_ in {'DET','ADJ','NOUN','PROPN'} for t in obj):
                    add('material_instruction',0,i+2,generated('use')+copied(ts[i+1:i+2])+generated('to',words[0])+copied(obj))
                break
    # Pragmatic license must be explicitly supplied by the caller.
    if getattr(b.cfg,'information_requests',False) and len(ts)>4 and words[0] in {'how','why'} and words[1] in {'do','does','did'} and words[-1]=='?' and not negative:
        root=sent.root
        if root.pos_=='VERB' and root.tag_=='VB' and root.i>sent.start+2 and not any(w in {'how','why','what','who','whether'} for w in words[2:]):
            subjects=[c for c in root.children if c.dep_=='nsubj']
            if len(subjects)==1 and subjects[0].left_edge.i==sent.start+2 and subjects[0].right_edge.i<root.i and not any(t.dep_=='conj' and t.pos_ in {'VERB','AUX'} for t in ts):
                k=root.i-sent.start
                finite=verb_form(root.lemma_,'past' if words[1]=='did' else 'pres3' if words[1]=='does' else 'base')
                add('explanation_request',0,len(ts),generated('explain',words[0])+copied(ts[2:k])+generated(finite)+copied(ts[k+1:-1])+generated('.'))
    from .remaining import edits as remaining_edits
    out.extend(remaining_edits(b,sent))
    unique={}
    for e in out:
        if any(b.doc[e.start].idx<end and b.doc[e.end-1].idx+len(b.doc[e.end-1])>start for start,end in quoted):continue
        key=(e.start,e.end,e.rule,tuple((t.text,t.orig) for t in e.tokens))
        unique.setdefault(key,e)
    return list(unique.values())


def extend_sentence(b,sent,original):
    additions=edits(b,sent)
    if not additions:return original
    starts={}
    for e in additions:starts.setdefault(e.start,[]).append(e)
    # Iterative suffix construction avoids recursion proportional to text length.
    suffix={sent.end:Lit(())}
    for i in range(sent.end-1,sent.start-1,-1):
        token=b.doc[i]
        base=b.word(token) if token.pos_ in {'NOUN','VERB','ADJ','ADV'} else Lit([b.tok(token)])
        opts=[(Seq([base,suffix[i+1]]),None,0)]
        for e in starts.get(i,[]):
            opts.append((Seq([Lit(e.tokens),suffix[e.end]]),'addition:'+e.rule,.1))
        suffix[i]=Alt(opts,'struct') if len(opts)>1 else opts[0][0]
    return Alt([(original,None,0),(suffix[sent.start],None,0)],'struct')
