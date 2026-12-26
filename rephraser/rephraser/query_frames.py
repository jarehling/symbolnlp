"""Small explicit question frames and source-clause boundaries.

Do-support proves a bare verbal slot only when a nominal subject and registered
verb frame can be identified. Recovery never changes the original spaCy Doc.
"""
from dataclasses import dataclass

WH={'what','which','who','how','why','where','when'}
AUX={'do','does','did','is','are','was','were','can','could','will','would'}
BASE={'determine','make','challenge','reshape','use','lead','give','mean','symbolize','bridge',
      'shape','reject','help','follow','cover','cook','declare','explain','explore','comment',
      'fall','collapse','change','balance','address','work','grow','play','look','float',
      'undergo','create','cause','drive','measure'}
NEG={'not',"n't",'never','hardly','scarcely'}

@dataclass(frozen=True)
class Question:
    start:int
    stop:int                 # excludes final ? and coordinating punctuation
    aux:int
    verb:int|None
    subject_start:int
    subject_stop:int
    wh_stop:int
    recovered:bool=False


def question_spans(sent):
    ts=list(sent)
    if not ts or ts[-1].text!='?':return []
    starts=[]
    for i,t in enumerate(ts[:-1]):
        if t.lower_ not in WH:continue
        if i==0 or (i>0 and ts[i-1].text in {',',';'} and not starts) or (i>0 and ts[i-1].lower_=='and'):
            a=next((j for j in range(i+1,min(i+7,len(ts))) if ts[j].lower_ in AUX),None)
            if a is not None and (t.lower_ in {'what','which'} or a==i+1):starts.append(i)
    spans=[]
    for j,start in enumerate(starts):
        stop=starts[j+1]-1 if j+1<len(starts) else len(ts)-1
        if stop>start and ts[stop-1].text==',':stop-=1
        spans.append((ts[start].i,ts[stop].i if stop<len(ts) else sent.end))
    return spans


def frames(sent):
    doc=sent.doc;out=[]
    for start,stop in question_spans(sent):
        ts=list(doc[start:stop])
        aux=next((t for t in ts[1:7] if t.lower_ in AUX),None)
        if aux is None:continue
        if aux.lower_ in {'is','are','was','were'}:
            # Copular definition and predicative why-questions.
            if aux.i==start+1 and doc[start].lower_=='what':
                out.append(Question(start,stop,aux.i,None,aux.i+1,stop,aux.i))
            elif aux.i==start+1 and doc[start].lower_=='why':
                subjects=[c for c in aux.children if c.dep_=='nsubj' and c.i<stop]
                end=subjects[0].right_edge.i+1 if len(subjects)==1 else stop
                if not aux.i+1<end<stop:
                    end=next((t.i for t in doc[aux.i+2:stop] if t.lower_ in {'significant','important','weak','strong'}),stop)
                while end>aux.i+1 and doc[end-1].pos_=='ADV':end-=1
                if aux.i+1<end<stop:out.append(Question(start,stop,aux.i,None,aux.i+1,end,aux.i))
            continue
        if aux.lower_ not in {'do','does','did'} or any(t.lower_ in NEG for t in ts):continue
        candidates=[t for t in doc[aux.i+2:stop] if t.lower_ in BASE and t.text==t.text.lower() and t.tag_ not in {'NNP','NNPS'} and not t.ent_type_]
        head=aux.head
        if head in candidates:candidates=[head]+[t for t in candidates if t.i!=head.i]
        matches=[]
        for verb in candidates:
            if verb.i>0 and doc[verb.i-1].text in {"'s",'’s'}:continue
            if verb.i+1<stop and doc[verb.i+1].lower_=='of':continue
            subject_stop=verb.i
            while subject_stop>aux.i+1 and doc[subject_stop-1].pos_=='ADV':subject_stop-=1
            subject=list(doc[aux.i+1:subject_stop])
            if not subject or not any(t.pos_ in {'NOUN','PROPN','PRON'} for t in subject) or subject[-1].pos_ in {'ADP','PART','DET'}:continue
            if any((t.pos_ in {'AUX','SCONJ'} or (t.pos_=='VERB' and t.tag_ not in {'VBG','VBN'})) and not t.ent_type_ for t in subject):continue
            if any(t.text in {'?',';',','} for t in subject):continue
            matches.append((verb,subject_stop))
        native=next(((v,z) for v,z in matches if v.i==head.i and v.pos_=='VERB' and v.tag_=='VB'),None)
        chosen=native or (matches[0] if len(matches)==1 else None)
        if chosen is not None:
            verb,subject_stop=chosen
            out.append(Question(start,stop,aux.i,verb.i,aux.i+1,subject_stop,aux.i,
                                verb.pos_!='VERB' or head.i!=verb.i))
    return out


def recovered_verbs(doc):
    return {q.verb:(doc[q.verb].lower_,'VB') for sent in doc.sents for q in frames(sent) if q.verb is not None}


def embedded_selections(doc):
    """Registered biological selection frame, even with a mis-tagged noun."""
    return [(i,i+5) for i in range(len(doc)-4)
            if doc[i].lower_=='which' and doc[i+1].lower_ in {'proteins','enzymes'}
            and [t.lower_ for t in doc[i+2:i+4]]==['a','cell']
            and doc[i+4].lower_ in {'makes','produces'}]
