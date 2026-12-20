"""Phrase grammar, explicit event features, and checked local rewrite rules.

This first grammar deliberately excludes attachments and scope ambiguities.
Predicate keys describe construction readings, not inferred WordNet senses.
"""
from dataclasses import dataclass, asdict
import random
import re

# Base, 3sg, past, participle, progressive. Rules only cover these constructions.
VERBS = {
    'chase': ('chase','chases','chased','chased','chasing'),
    'follow': ('follow','follows','followed','followed','following'),
    'cook': ('cook','cooks','cooked','cooked','cooking'),
    'cover': ('cover','covers','covered','covered','covering'),
    'help': ('help','helps','helped','helped','helping'),
    'assist': ('assist','assists','assisted','assisted','assisting'),
    'give': ('give','gives','gave','given','giving'),
}
PRONOUNS = {'i':('I','me','singular',1), 'we':('we','us','plural',1),
            'you':('you','you','plural',2), 'he':('he','him','singular',3),
            'she':('she','her','singular',3), 'it':('it','it','singular',3),
            'they':('they','them','plural',3)}
# Closed noun/adjective classes prevent treating arbitrary verb fragments as NPs.
NOUNS = {'dog','cat','bird','child','kid','person','car','book','file','report',
         'letter','gift','parcel','teacher','student','friend','door','window',
         'edge','surface','roof','meal','rice','butter','tape','water','food'}
IRREGULAR = {'children':'child','people':'person'}
MASS = {'rice','butter','tape','water','food'}
ADJECTIVES = {'sharp','metal','warm','cold','red','blue','small','large','old',
              'new','young','heavy','light','wooden','hot','fresh'}


@dataclass(frozen=True)
class Phrase:
    start: int
    end: int
    surface: str
    key: str
    number: str
    person: int = 3
    pronoun: str | None = None

    def realize(self, case):
        if self.pronoun:
            return PRONOUNS[self.pronoun][case == 'object']
        last=self.surface.split()[-1].lower()
        common=(last in NOUNS or last in IRREGULAR or (last.endswith('s') and last[:-1] in NOUNS))
        return self.surface[0].lower()+self.surface[1:] if common else self.surface


@dataclass(frozen=True)
class Event:
    predicate: str
    agent: str
    patient: str
    recipient: str | None
    tense: str
    perfect: bool
    progressive: bool
    negated: bool
    modal: str | None


@dataclass(frozen=True)
class Clause:
    source: str
    event: Event
    agent: Phrase
    patient: Phrase
    recipient: Phrase | None
    voice: str
    lemma: str
    dative: str | None
    verb_span: tuple[int,int]


@dataclass(frozen=True)
class RewriteResult:
    text: str
    report: dict

    def to_dict(self):
        return asdict(self)


def _np(text, start, end, case):
    raw = text[start:end]
    surface = raw.strip()
    start += len(raw)-len(raw.lstrip())
    end = start+len(surface)
    lower = surface.lower()
    for lemma, forms in PRONOUNS.items():
        if lower == forms[case == 'object'].lower():
            return Phrase(start,end,surface,lemma,forms[2],forms[3],lemma)
    words = lower.split()
    if not words or any(not re.fullmatch('[a-z]+',w) for w in words):
        return None
    # Simple names are retained without guessing internal noun structure.
    if len(words)==1 and surface[0].isupper() and lower not in NOUNS and not lower.endswith('s'):
        if lower not in {'the','a','an','this','that','some','he','she','they','me','him','her','us'}:
            return Phrase(start,end,surface,lower,'singular')
    head = IRREGULAR.get(words[-1],words[-1][:-1] if words[-1].endswith('s') else words[-1])
    plural = words[-1] in IRREGULAR or words[-1] == head+'s'
    if head not in NOUNS:
        return None
    rest = words[:-1]
    det = rest.pop(0) if rest and rest[0] in {'a','an','the','this','that','these','those'} else None
    if any(w not in ADJECTIVES for w in rest):
        return None
    if det in {'a','an','this','that'} and plural or det in {'these','those'} and not plural:
        return None
    if not det and not plural and head not in MASS:
        return None
    return Phrase(start,end,surface,lower,'plural' if plural else 'singular')


def _be(p,tense):
    if tense=='past': return 'were' if p.number=='plural' else 'was'
    return 'am' if p.pronoun=='i' else 'are' if p.number=='plural' else 'is'


def _verb(lemma, subject, tense, perfect, progressive, negated, modal, voice):
    base, third, past, pp, ing = VERBS[lemma]
    passive = voice=='passive'
    tail = ([pp] if passive else [base])
    if progressive: tail = ['being',pp] if passive else [ing]
    if perfect:
        tail = ['been']+tail if progressive or passive else [pp]
        finite = 'had' if tense=='past' else 'has' if subject.number=='singular' and subject.person==3 else 'have'
    elif progressive or passive:
        finite = _be(subject,tense)
    else:
        finite = past if tense=='past' else third if subject.number=='singular' and subject.person==3 else base
        tail = []
    if modal:
        if perfect: tail=['have']+tail
        elif progressive or passive: tail=['be']+tail
        else: tail=[base]
        finite=modal
    elif negated and not (perfect or progressive or passive):
        tail=[base]
        finite='did' if tense=='past' else 'does' if subject.number=='singular' and subject.person==3 else 'do'
    return ' '.join([finite]+(['not'] if negated else [])+tail)


def analyze_clause(text):
    """Return every full-span analysis admitted by the phrase grammar."""
    if not re.fullmatch(r"[A-Za-z ,]+[.!?]?",text) or text.endswith('?'):
        return ()
    body = text[:-1] if text.endswith(('.', '!')) else text
    # No commas/coordination/PP attachments, embedded clauses, quantified scope.
    tokens=list(re.finditer(r'[A-Za-z]+',body))
    analyses=[]
    for i in range(1,len(tokens)):
        subject=_np(body,0,tokens[i].start(),'subject')
        if subject is None: continue
        for j in range(i+1,min(i+7,len(tokens))):
            vp=body[tokens[i].start():tokens[j].start()].strip().lower()
            remainder=body[tokens[j].start():]
            for lemma in VERBS:
                for voice in ('active','passive'):
                    if voice=='passive':
                        match=re.fullmatch(r'by (.+)',remainder)
                        if not match: continue
                        patient=subject
                        agent=_np(body,tokens[j].start()+match.start(1),tokens[j].start()+match.end(1),'object')
                    else:
                        agent=subject
                    for tense in ('present','past'):
                        for perfect,progressive in ((False,False),(True,False),(False,True),(True,True)):
                            for negated in (False,True):
                                for modal in (None,'will','can','could','may','might','must','should','would'):
                                    if modal and tense!='present': continue
                                    if vp != _verb(lemma,subject,tense,perfect,progressive,negated,modal,voice): continue
                                    alternatives=[(patient,None,None)] if voice=='passive' else []
                                    if voice=='active':
                                        patient=_np(body,tokens[j].start(),len(body),'object')
                                        if patient: alternatives.append((patient,None,None))
                                        if lemma=='give':
                                            m=re.fullmatch(r'(.+) to (.+)',remainder)
                                            if m:
                                                pat=_np(body,tokens[j].start(),tokens[j].start()+m.end(1),'object')
                                                rec=_np(body,tokens[j].start()+m.start(2),len(body),'object')
                                                if pat and rec: alternatives.append((pat,rec,'to'))
                                            for k in range(j+1,len(tokens)):
                                                rec=_np(body,tokens[j].start(),tokens[k].start(),'object')
                                                pat=_np(body,tokens[k].start(),len(body),'object')
                                                if rec and pat: alternatives.append((pat,rec,'double'))
                                    if not agent: continue
                                    for patient,recipient,dative in alternatives:
                                        predicate='help.assistance' if lemma in {'help','assist'} else lemma
                                        event=Event(predicate,agent.key,patient.key,recipient.key if recipient else None,
                                                    'future' if modal=='will' else tense,perfect,progressive,negated,modal)
                                        analyses.append(Clause(text,event,agent,patient,recipient,voice,lemma,dative,(tokens[i].start(),tokens[j].start())))
    return tuple(analyses)


def _human(p):
    return (p.pronoun in {'i','we','you','he','she','they'} or
            p.surface.split()[-1].lower() in {'person','people','child','children','teacher','teachers','student','students','friend','friends'} or
            (p.surface[0].isupper() and len(p.surface.split())==1 and p.key not in NOUNS))


def _render(c, *, voice=None, lemma=None, dative=None):
    voice=voice or c.voice
    lemma=lemma or c.lemma
    dative=dative or c.dative
    e=c.event
    subject=c.agent if voice=='active' else c.patient
    vp=_verb(lemma,subject,'present' if e.tense=='future' else e.tense,e.perfect,e.progressive,e.negated,e.modal,voice)
    if voice=='passive':
        text=f'{c.patient.realize("subject")} {vp} by {c.agent.realize("object")}'
    elif c.recipient and dative=='double':
        text=f'{c.agent.realize("subject")} {vp} {c.recipient.realize("object")} {c.patient.realize("object")}'
    else:
        text=f'{c.agent.realize("subject")} {vp} {c.patient.realize("object")}'
        if c.recipient: text+=' to '+c.recipient.realize('object')
    return text[0].upper()+text[1:]+(c.source[-1] if c.source.endswith(('.', '!')) else '')


def _proposals(c):
    e=c.event
    # Under negation/modal scope, indefinites can change readings with voice.
    definite=lambda p: p.pronoun is not None or p.key.startswith(('the ','this ','that ','these ','those '))
    scope_safe=not (e.negated or e.modal not in {None,'will'}) or (definite(c.agent) and definite(c.patient))
    if c.recipient is None and scope_safe and not (e.perfect and e.progressive):
        yield 'voice',_render(c,voice='passive' if c.voice=='active' else 'active')
    # Dative alternation restricted to transfer-of-object construction and human recipient.
    if c.recipient and c.voice=='active' and _human(c.recipient) and not e.negated and e.modal in {None,'will'}:
        yield 'dative',_render(c,dative='double' if c.dative=='to' else 'to')
    if c.lemma in {'help','assist'} and _human(c.agent) and _human(c.patient):
        yield 'assistance_vocabulary',_render(c,lemma='assist' if c.lemma=='help' else 'help')


def rewrite(text, *, seed=None):
    """Apply at most one verified change per punctuation-delimited source span.

    Untouched spans, including whitespace, are retained byte-for-byte. Candidate
    acceptance requires all retained source/target event analyses to agree.
    """
    if not isinstance(text,str): raise TypeError('text must be a string')
    rng=random.SystemRandom() if seed is None else random.Random(seed)
    output=[]
    reports=[]
    cursor=0
    # Conservative segmentation: punctuation inside quotations/abbreviations
    # leads to unrecognized spans, rather than deleting or normalizing input.
    for match in re.finditer(r'[^.!?\n]+[.!?]?',text):
        raw=match.group()
        if not raw.strip(): continue
        left=len(raw)-len(raw.lstrip())
        right=len(raw.rstrip())
        start,end=match.start()+left,match.start()+right
        if start==end: continue
        source=text[start:end]
        analyses=analyze_clause(source)
        events={a.event for a in analyses}
        candidates={}
        rejected=[]
        if len(events)==1:
            expected=next(iter(events))
            for analysis in analyses:
                for rule,candidate in _proposals(analysis):
                    reparsed=analyze_clause(candidate)
                    if reparsed and {a.event for a in reparsed}=={expected}:
                        if candidate!=source: candidates.setdefault(candidate,[]).append(rule)
                    else:
                        rejected.append({'rule':rule,'reason':'reanalysis_did_not_preserve_all_modeled_features'})
        chosen=rng.choice(list(candidates)) if candidates else source
        output.extend([text[cursor:start],chosen])
        cursor=end
        reports.append({'span':[start,end], 'status':'rewritten' if chosen!=source else 'unchanged',
            'reason':None if chosen!=source else 'ambiguous_analysis' if len(events)>1 else 'no_licensed_rule' if analyses else 'outside_current_grammar',
            'analysis_count':len(analyses),'syntax':[{'voice':a.voice,'verb_span':[start+a.verb_span[0],start+a.verb_span[1]],
                'phrases':{name:({'span':[start+p.start,start+p.end],'surface':p.surface,'number':p.number,'person':p.person} if p else None)
                           for name,p in [('agent',a.agent),('patient',a.patient),('recipient',a.recipient)]}} for a in analyses],
            'semantic_analyses':[asdict(e) for e in sorted(events,key=repr)],
            'candidates':[{'text':t,'rules':sorted(set(r)),'verification':'event_features_equal_after_reanalysis'} for t,r in candidates.items()],
            'selected_rules':sorted(set(candidates.get(chosen,[]))), 'rejected':rejected})
    output.append(text[cursor:])
    return RewriteResult(''.join(output),{'engine':'source_preserving_symbolic_v1','segments':reports,
        'rewritten_segments':sum(r['status']=='rewritten' for r in reports),
        'meaning_assessment':'rule_conditions_and_modeled_event_features_only',
        'limitations':['No general contextual word-sense disambiguation.','Voice can change discourse focus.',
                       'Grammar excludes embedded clauses, arbitrary attachments, quantifier scope, and most vocabulary.',
                       'Unsupported or ambiguous spans are preserved verbatim; no numeric semantic-confidence score.']})
