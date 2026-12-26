"""Guarded implementations of the consolidated schoolwork expansion proposals."""
from .lattice import Tok,lit
from .morphology import TAG_TO_FORM,verb_form,pronoun_case
from .query_frames import frames,NEG
from .expansion_registry import LICENSES,LEXICAL

BASE={
'determine','make','challenge','reshape','use','lead','mean','symbolize','bridge','shape',
'reject','help','follow','cover','cook','declare','explain','explore','comment','fall','collapse',
'change','balance','work','grow','play','look','float','create','cause','drive','measure'}
ART={'draw','paint','sketch','design','sculpt','make','create','track','plant','choose'}


def edits(b,sent):
    from .additions import Edit
    doc=b.doc;ts=list(sent);w=[t.lower_ for t in ts];off=sent.start;n=len(ts);out=[]
    ctx=set(getattr(b.cfg,'assumptions',()))
    qs=frames(sent)
    def g(*words):return list(lit(*words).toks)
    def cp(items):return [b.tok(t) for t in items]
    def emit(rule,i,j,words):
        if not 0<=i<j<=n or rule in b.cfg.disabled:return
        if rule in LICENSES and LICENSES[rule] not in ctx:return
        if rule in LEXICAL and not b.cfg.synonyms:return
        out.append(Edit(off+i,off+j,tuple(words),rule))
    def ea(rule,start,end,words):emit(rule,start-off,end-off,words)
    def qe(rule,q,words,mood='question'):
        end=q.stop
        if end<sent.end and doc[end].text=='?':
            end+=1;words=words+g('?' if mood=='question' else '.')
        ea(rule,q.start,end,words)
    def seq(i,words):return w[i:i+len(words)]==words
    def find(words):return [i for i in range(n-len(words)+1) if seq(i,words)]
    def inflect(t,lemma):
        tag=b._recovered_verbs.get(t.i,(None,t.tag_))[1]
        return verb_form(lemma,TAG_TO_FORM.get(tag,'base'))
    def nominal(items):return bool(items) and not any(t.pos_ in {'AUX','SCONJ'} or t.text in {'?',';'} for t in items)
    def plural_np(items):return any(t.tag_=='NNS' for t in items) or any(t.lower_=='and' for t in items)
    def patient(items):return [Tok(pronoun_case(t.text,'nom'),t.i) if t.tag_=='PRP' else b.tok(t) for t in items]
    def agent(items):return [Tok(pronoun_case(t.text,'acc'),t.i) if t.tag_=='PRP' else b.tok(t) for t in items]
    def auxpass(q,items):
        plural=plural_np(items) or (len(items)==1 and items[0].lower_ in {'you','us','them'})
        return ('were' if plural else 'was') if doc[q.aux].lower_=='did' else 'am' if len(items)==1 and items[0].lower_=='me' else 'are' if plural else 'is'
    # Simple local semantic/lexical constructions. Slots retain original provenance.
    for i,t in enumerate(ts):
        if seq(i,['sequence','of','bases']) and 'dna' in w:
            emit('base_order',i,i+1,g('order'))
        if seq(i,['sequence','of','bases','in','dna']):
            emit('dna_sequence',i,i+5,cp(ts[i+4:i+5])+g('base','sequence'))
        if seq(i,['a','cell','makes','proteins']):emit('protein_production',i+2,i+3,g('produces'))
        if seq(i,['cell','makes']) and 'proteins' in w[max(0,i-5):i]:emit('protein_production',i+1,i+2,g('produces'))
        if seq(i,['straight','up']) and set(w)&{'ball','thrown','throw','throws','tossed'}:
            emit('vertical_direction',i,i+2,g('vertically','upward'))
        if t.lemma_=='path' and ('acceleration' in w or 'motion' in w or ('ball' in w and set(w)&{'thrown','throw','throws','tossed'})):
            emit('trajectory',i,i+1,g('trajectory' if t.tag_!='NNS' else 'trajectories'))
        if seq(i,['at','the','top','of']) and i+5<n and ts[i+5].lemma_ in {'path','trajectory'} and set(w)&{'ball','acceleration','motion'}:
            emit('apex_location',i,i+4,g('at','the','highest','point','of'))
        if t.lower_=='rule' and i>0 and w[i-1] in {'british','colonial','imperial'} and set(w)&{'colonies','grievances','governance'}:
            emit('political_governance',i,i+1,g('governance'))
        if t.lemma_=='lead' and t.pos_=='VERB':
            obj=next((c for c in t.children if c.dep_=='dobj'),None)
            if obj is not None and any(c.dep_ in {'xcomp','advcl'} and c.tag_=='VB' and any(a.lower_=='to' and a.dep_=='aux' for a in c.children) for c in t.children) and obj.lemma_ in {'colony','colonist','person','people','student','citizen'}:
                emit('motivational_prompt',i,i+1,g(inflect(t,'prompt')))
        if t.lemma_=='declare' and i+1<n and w[i+1]=='independence':
            emit('independence_declaration',i,i+2,g(inflect(t,'make'),'a','declaration','of','independence'))
        if t.lower_=='in' and i+1<n and ts[i+1].text.isdigit() and len(ts[i+1].text)==4:
            emit('year_unit',i,i+1,g('in','the','year'))
        if seq(i,['was','significant']) and set(w)&{'proclamation','decision','event','treaty'}:
            emit('significance_nominal',i+1,i+2,g('of','significance'))
        if seq(i,['rapid','industrialization']):emit('process_head',i+1,i+2,g('process','of','industrialization'))
        if i>=2 and w[i-2] in {'in','during'} and w[i-1]=='the' and t.lower_=='late' and i+1<n and ts[i+1].text[:1].isdigit() and ts[i+1].text.endswith('00s'):
            emit('late_period',i,i+2,g('latter','part','of','the')+cp(ts[i+1:i+2]))
        if t.lemma_=='decision' and i>0 and ts[i-1].text.isdigit() and len(ts[i-1].text)==4:
            emit('event_year_modifier',i-1,i+1,cp(ts[i:i+1])+g('of')+cp(ts[i-1:i]))
        if t.lower_=='in' and w[i+1:i+6]==['brown','v.','board','of','education'] and ((i>0 and ts[i-1].lemma_ in {'decision','judgment','ruling','case'}) or t.head.lemma_ in {'decision','judgment','ruling','case'}):
            emit('legal_case_relation',i,i+1,g('in','the','case','of'))
        if seq(i,['supreme','court']) and (i==0 or w[i-1] not in {'u.s.','us','states'}):
            emit('resolved_court_alias',i,i+2,g('U.S.')+cp(ts[i:i+2]))
        if seq(i,['policy','of','containment']):emit('policy_compound',i,i+3,g('containment','policy'))
        if t.lemma_=='shape' and i+1<n and any(x.lemma_=='policy' for x in ts[i+1:min(n,i+8)]):
            emit('figurative_shape',i,i+1,g(inflect(t,'give'),'shape','to'))
        if seq(i,['during','the','cold','war']):emit('named_period',i,i+4,g('in','the')+cp(ts[i+2:i+4])+g('period'))
        if seq(i,['black','death','of','the']) and i+5<n and w[i+5]=='century' and ts[i+4].text[:1].isdigit():
            emit('named_event_century',i,i+6,g(ts[i+4].text+'-century')+cp(ts[i:i+2]))
        if seq(i,['society','and','its','economy']):
            emit('economy_reference',i+2,i+4,g('the','economy','of','that','society'))
        if seq(i,['main','causes']):emit('importance_degree',i,i+1,g('most','important'))
        if t.lemma_=='fall' and t.pos_=='VERB' and any(c.dep_=='nsubj' and c.lemma_.lower()=='wall' and c.ent_type_!='PERSON' for c in t.children):
            emit('barrier_fall',i,i+1,g(inflect(t,'come'),'down'))
        if t.lemma_=='lead' and i+1<n and w[i+1]=='to':
            target=next((c for c in ts[i+1].children if c.dep_=='pobj'),None)
            if target is not None and target.lemma_ in {'downfall','collapse','failure','success'}:
                emit('causal_bring_about',i,i+2,g(inflect(t,'bring'),'about'))
        if seq(i,['title','character']):
            if i+3<n and w[i+2] in {"'s",'’s'} and ts[i+3].pos_=='NOUN':
                emit('title_character',i,i+4,cp(ts[i+3:i+4])+g('of','the','character','named','in','the','title'))
            else:emit('title_character',i,i+2,g('character','named','in','the','title'))
        if seq(i,['light','at']):emit('located_light',i+1,i+2,g('located','at'))
        if seq(i,['at','the','end','of']) and i+4<n:
            end=next((j for j in range(i+4,n) if ts[j].lemma_=='dock'),None)
            if end is not None and end-i<10:
                emit('endpoint_location',i,end+1,g('where')+cp(ts[i+4:end+1])+g('ends'))
        if t.lower_=='symbolize' and any(q.verb==t.i for q in qs):emit('symbolic_representation',i,i+1,g('represent','symbolically'))
        if t.lemma_=='use' and (t.pos_=='VERB' or t.i in b._recovered_verbs):
            # Excludes the instrumental purpose branch only if it changes controller.
            emit('make_use_of',i,i+1,g(inflect(t,'make'),'use','of'))
        if t.lemma_=='comment' and i+1<n and w[i+1]=='on' and (t.pos_=='VERB' or t.tag_=='VB'):
            emit('commentary_nominal',i,i+1,g(inflect(t,'provide'),'commentary'))
        if seq(i,['salem','witch','trials']):emit('event_place',i,i+3,cp(ts[i+1:i+3])+g('in')+cp(ts[i:i+1]))
        if seq(i,['a','single','vanishing','point']):emit('modified_uniqueness',i,i+2,g('one'))
        if seq(i,['every','receding','line']):emit('participial_distributive',i,i+1,g('each'))
        if t.lower_=='meeting' and i+2<n and w[i+1]=='at' and 'perspective' in w and any(x.lemma_=='point' for x in ts[i+2:i+7]) and 'infinity' not in w and any(x.lemma_=='line' for x in ts[max(0,i-4):i]):
            emit('geometric_convergence',i,i+1,g('converging'))
        if seq(i,['a','street','or','hallway']):emit('disjunctive_article',i+3,i+4,g('a')+cp(ts[i+3:i+4]))
        if seq(i,['hand','lettering']):emit('hand_lettering',i,i+2,g('lettering','done','by','hand'))
        if t.lemma_=='combine' and t.pos_=='VERB':
            obj=next((c for c in t.children if c.dep_=='dobj'),None)
            prep=next((c for c in t.children if c.lower_=='with'),None)
            if prep is None and obj is not None and obj.lemma_ in {'lettering','text','color','image','illustration','music','drawing'}:
                prep=next((c for c in obj.children if c.lower_=='with'),None)
            if prep is not None and obj is not None and not any(x.lower_ in NEG|{'no'} for x in prep.subtree):ea('combine_coordination',prep.i,prep.i+1,g('and'))
        if seq(i,['real','or','imagined','event']):
            if i+4<n and w[i+4] in {'that','which'}:
                # The original poster-relative attachment is ambiguous. Once
                # resolved, move the event-purpose frame out of the relative NP.
                if 'poster_relative_attachment' in ctx and w[:4]==['design','a','poster','for'] and i==5:
                    emit('event_adjective_relative',0,n,g('for','an','event','that','is','real','or','imagined',',')+cp(ts[:3])+cp(ts[i+4:]))
            else:emit('event_adjective_relative',i,i+4,g('event','that','is','real','or','imagined'))
        if seq(i,['poster','for']):emit('poster_purpose',i+1,i+2,g('intended','for'))
        if (seq(i,['shades','of','gray']) or seq(i,['shades','of','grey'])) and set(w)&{'paint','colors','colours','palette','grayscale'}:emit('gray_tones',i,i+3,g('gray','tones'))
        if t.lower_=='in' and i+2<n and w[i+1] in {'warm','cool'} and w[i+2] in {'colors','colours'}:
            emit('palette_medium',i,i+1,g('using'))
        if t.lower_ in {'warm','cool'} and i+1<n and w[i+1] in {'colors','colours'}:
            emit('palette_category',i,i+2,cp(ts[i+1:i+2])+g('classified','as',w[i]))
        if t.lower_=='near' and i+2<n and w[i+1] in {'your','my','his','her','their','our'} and w[i+2]=='home':
            emit('spatial_proximity',i,i+1,g('close','to'))
        if t.lower_=='noting' and (set(w[i+1:])&{'signs','when','where'}):emit('take_note',i,i+1,g('taking','note','of'))
        if seq(i,['every','night']):emit('night_frequency',i,i+2,g('on','each','night'))
        if seq(i,['when','and','where','in','the','sky','you','saw','it']):
            emit('coordinate_wh_expansion',i,i+9,g('when','you','saw','it','and','where','in','the','sky','you','saw','it'))
        if seq(i,['every','few','days']):emit('vague_interval',i,i+3,g('at','intervals','of','a','few','days'))
        if t.lemma_=='measure' and t.pos_=='VERB' and i+2<n and w[i+1] in {'their','its'} and w[i+2]=='growth' and any(w[j:j+3]==['every','few','days'] for j in range(i+3,n-2)):
            emit('measurement_light',i,i+1,g(inflect(t,'take'),'measurements','of'))
        # Modifier-safe written cardinal rendering; the acceptance audit compares
        # typed quantities rather than treating a new numeral as a changed value.
        numbers={'one':'1','two':'2','three':'3','four':'4','five':'5','six':'6','seven':'7','eight':'8','nine':'9','ten':'10'}
        if t.lower_ in numbers and i+1<n and w[i+1] in {'times','pots','examples','drawings','weeks','days','trees'}:
            emit('cardinal_rendering',i,i+1,g(numbers[t.lower_]))
    # Controlled creative actions. These do not impose a number of artifacts.
    if w and w[0]=='draw' and n>2 and w[1] in {'a','an','the'} and any(t.lemma_ in {'street','hallway','tree','diagram','shape','portrait','landscape','line'} for t in ts[2:5]):
        emit('drawing_light',0,1,g('make','a','drawing','of'))
    if w[:3]==['design','a','poster']:emit('design_light',0,1,g('create','a','design','for'))
    if w[:3]==['track','the','moon'] and set(w)&{'every','night','month','shape','drawing','sky'}:emit('tracking_light',0,1,g('keep','track','of'))
    # Shared article-free periods and proper names are never converted to
    # generic plurals or free word-sense siblings by these rules.
    if n>6 and w[-5:-2]==['in','the','late'] and ts[-2].text.endswith('00s') and w[-1]=='?':
        emit('complex_temporal_fronting',0,n,cp(ts[-5:-1])+g(',')+cp(ts[:-5])+g('?'))
    _questions(b,sent,qs,emit,ea,qe,g,cp,agent,patient,auxpass,nominal)
    _references(b,sent,qs,emit,g,cp)
    _instructions(b,sent,emit,g,cp)
    _nominals(b,sent,emit,g,cp)
    return out


def _questions(b,sent,qs,emit,ea,qe,g,cp,agent,patient,auxpass,nominal):
    doc=b.doc;ts=list(sent);w=[t.lower_ for t in ts];off=sent.start
    # Embedded what/which questions are clauses, never restrictive relatives.
    for i in range(len(ts)-5):
        if w[i]=='which' and ts[i+1].lower_ in {'proteins','enzymes'} and w[i+2:i+4]==['a','cell'] and w[i+4] in {'makes','produces'}:
            noun=ts[i+1]
            if noun.lower_ not in {'proteins','enzymes'}:continue
            part='made' if w[i+4]=='makes' else 'produced'
            emit('embedded_selection_passive',i,i+5,cp(ts[i:i+2])+g('are',part,'by')+cp(ts[i+2:i+4]))
            if i>0 and w[i-1] in {'determine','determines','identify','identifies','specify','specifies'}:
                emit('selection_identity',i,i+2,g('the','identity','of','the')+cp(ts[i+1:i+2])+g('that'))
    for q in qs:
        if q.verb is None:
            if q.subject_stop<q.stop and doc[q.subject_stop].lower_=='significant' and any(t.lemma_.lower() in {'proclamation','decision','event','treaty'} for t in doc[q.subject_start:q.subject_stop]):
                ea('significance_nominal',q.subject_stop,q.subject_stop+1,g('of','significance'))
            continue
        verb=doc[q.verb];lemma=verb.lower_;sub=list(doc[q.subject_start:q.subject_stop]);tail=list(doc[q.verb+1:q.stop])
        adverbs=list(doc[q.subject_stop:q.verb]);wh=list(doc[q.start:q.wh_stop])
        # Make local manner opportunities survive splitting and other copied slots.
        if doc[q.start].lower_=='how' and q.start>sent.start:
            ea('manner_question',q.start,q.start+1,g('in','what','way'))
        if lemma=='declare' and tail and tail[0].lower_=='free' and len(tail)==1:
            ea('declare_copula',q.verb+1,q.verb+2,g('to','be')+cp(tail))
            if wh and wh[0].lower_=='which' and wh[-1].lemma_=='people':
                qe('wh_np_passive',q,cp(wh)+g(auxpass(q,wh))+cp(adverbs)+g('declared')+cp(tail)+g('by')+agent(sub))
        if lemma=='symbolize' and len(wh)==1 and wh[0].lower_=='what':
            qe('wh_patient_passive',q,g('what','was' if doc[q.aux].lower_=='did' else 'is','symbolized','by')+agent(sub)+cp(tail))
        if lemma in {'reshape','challenge','reject','follow','cover','cook','help','transform'} and doc[q.start].lower_ in {'how','why'} and nominal(tail) and not any(x.pos_=='VERB' for x in tail):
            if any(t.lower_ in {'all','each','every','any','some','no','most','both'} for t in sub+tail):continue
            coordinated=any(t.lower_=='and' for t in tail)
            # Old root-based interrogative generation cannot use a recovered VB.
            if coordinated or q.recovered:
                rule='coordinated_passive' if coordinated else 'interrogative_passive'
                qe(rule,q,cp(wh)+g(auxpass(q,tail))+patient(tail)+cp(adverbs)+g(verb_form(lemma,'pastpart'),'by')+agent(sub))
        if lemma=='reshape' and any(t.lemma_=='society' for t in tail):
            ea('social_reshape',q.verb,q.verb+1,g('transform'))
        if lemma in {'fall','collapse'} and doc[q.start].lower_=='why' and doc[q.aux].lower_=='did' and any(t.lemma_.lower() in {'wall','bridge','building','tower'} for t in sub):
            if not tail or (len(tail)==2 and tail[0].lower_=='in' and tail[1].text.isdigit()):
                qe('event_nominalization',q,g('what','explains','the',lemma,'of')+cp(sub)+cp(tail))
        if lemma=='use':
            to=next((i for i in range(q.verb+2,q.stop-1) if doc[i].lower_=='to' and doc[i+1].lower_=='comment'),None)
            if to is not None and nominal(doc[q.verb+1:to]) and doc[to+2].lower_=='on':
                obj=list(doc[q.verb+1:to]);purpose=list(doc[to+1:q.stop])
                qe('commentary_means',q,cp(doc[q.start:q.aux+1])+cp(sub)+cp(purpose)+g('using')+cp(obj))
            to=next((i for i in range(q.verb+2,q.stop-1) if doc[i].lower_=='to' and doc[i+1].lower_ in {'comment','explore','explain','illustrate'}),None)
            if to is not None and nominal(doc[q.verb+1:to]):
                qe('purpose_fronting',q,cp(doc[to:q.stop])+g(',')+cp(doc[q.start:to]))
        if lemma=='mean' and tail and tail[0].lower_=='for' and any(t.lemma_=='collapse' for t in sub):
            qe('collapse_significance',q,g('what','was' if doc[q.aux].lower_=='did' else 'is','the','significance','of')+cp(sub)+cp(tail))
    # Causal subject questions have no do-support. Preserve causal strength.
    if len(ts)>5 and w[:2]==['what','factors'] and w[2] in {'drove','drive'} and w[-1]=='?' and any(t.lemma_=='industrialization' for t in ts[3:]):
        event=list(ts[3:-1]);date=next((i for i,t in enumerate(event) if t.lower_=='in'),len(event))
        np=event[:date];time=event[date:]
        emit('driving_factors',0,len(ts),g('what','were' if w[2]=='drove' else 'are','the','driving','factors','behind')+cp(event)+g('?'))
        if nominal(np):emit('causal_factor_passive',0,len(ts),g('by','what','factors','was' if w[2]=='drove' else 'is')+cp(np)+g('driven')+cp(time)+g('?'))
    if len(ts)>6 and w[:2]==['what','grievances'] and 'led' in w and w[-1]=='?':
        k=w.index('led')
        if nominal(ts[1:k]):emit('wh_subject_identification',0,len(ts),g('what','were','the')+cp(ts[1:k])+g('that')+cp(ts[k:]))
    if w[:5]==['what','were','the','main','causes'] and len(ts)>7 and w[5]=='of' and w[-1]=='?':
        event=ts[6:-1]
        emit('chief_cause',0,len(ts),g('what','chiefly','caused')+cp(event)+g('?'))
        emit('causal_existential',0,len(ts),g('what','main','causes','were','there','for')+cp(event)+g('?'))
    # Definition/causal embedding is a licensed speech-act realization. A compound
    # query is embedded as a whole so the second clause never retains inversion.
    embeddable=not any(doc[i].lower_ in {'and','or'} and doc[i+1].lower_ in {'why','how','which','what','where','when'} for q in qs for i in range(q.start,q.stop-1))
    if b.cfg.information_requests and qs and embeddable:
        def indirect(q):
            subject=list(doc[q.subject_start:q.subject_stop])
            if q.verb is None:
                return cp(doc[q.start:q.wh_stop])+cp(subject)+cp(doc[q.aux:q.aux+1])+cp(doc[q.subject_stop:q.stop])
            verb=doc[q.verb]
            finite=verb_form(verb.lower_,'past' if doc[q.aux].lower_=='did' else 'pres3' if doc[q.aux].lower_=='does' else 'base')
            return cp(doc[q.start:q.wh_stop])+cp(subject)+cp(doc[q.subject_stop:q.verb])+g(finite)+cp(doc[q.verb+1:q.stop])
        last=qs[-1]
        if len(qs)<=2 and last.stop<sent.end and doc[last.stop].text=='?':
            parts=[]
            for i,q in enumerate(qs):
                if i:parts+=g('and')
                parts+=indirect(q)
            first=qs[0]
            if any(q.verb is None for q in qs):
                ea('copular_embedding',first.start,last.stop+1,g('explain')+parts+g('.'))
            elif first.start>sent.start and ts[0].lower_=='in':
                ea('prefixed_embedding',first.start,last.stop+1,g('explain')+parts+g('.'))
            elif len(qs)==1 and first.recovered:
                ea('explanation_request',first.start,last.stop+1,g('explain')+parts+g('.'))
    # Wh-NP clauses follow the same independent-question boundary as ordinary how.
    if len(qs)==2 and doc[qs[1].start].lower_=='which':
        first,second=qs
        if first.start==sent.start:
            ea('wh_np_splitting',sent.start,second.stop+1,cp(doc[first.start:first.stop])+g('?')+cp(doc[second.start:second.stop])+g('?'))
    # Typed literary frame slots can be moved without changing the definition's scope.
    titles=[['the','crucible'],['oedipus','rex'],['the','great','gatsby'],["shakespeare","'s",'macbeth']]
    for q in qs:
        if q.verb is None:continue
        frames_found=[]
        for i in range(sent.start,q.stop):
            if doc[i].lower_!='in':continue
            for title in titles:
                if [t.lower_ for t in doc[i+1:i+1+len(title)]]==title:
                    frames_found.append((i,i+1+len(title)))
        for a,z in frames_found:
            pp=list(doc[a:z])
            if a<q.start:
                if z<q.start and all(t.text==',' for t in doc[z:q.start]):
                    body=cp(doc[q.start:q.subject_stop])+g(',')+cp(pp)+g(',')+cp(doc[q.subject_stop:q.stop])
                    end=q.stop+int(q.stop<sent.end and doc[q.stop].text=='?')
                    ea('scoped_literary_placement',a,end,body+(g('?') if end>q.stop else []))
            elif a>q.verb:
                stripped=list(doc[q.subject_stop:a])+list(doc[z:q.stop])
                if len(qs)>1:
                    body=cp(pp)+g(',')+cp(doc[q.start:a])+cp(doc[z:q.stop])
                else:
                    body=cp(doc[q.start:q.subject_stop])+g(',')+cp(pp)+g(',')+cp(stripped)
                qe('scoped_literary_placement',q,body)


def _references(b,sent,qs,emit,g,cp):
    ts=list(sent);w=[t.lower_ for t in ts];off=sent.start;n=len(ts)
    # Unique antecedents are constrained by the construction plus the caller's
    # reference license; there is no general probabilistic coreference choice.
    if len(qs)>=2:
        first=qs[0];anchor=list(b.doc[first.subject_start:first.subject_stop])
        anchor_words={t.lemma_.lower() for t in anchor}
        if anchor and (anchor_words&{'proclamation','policy','wall','irony'}):
            for q in qs[1:]:
                for j in range(q.start,q.stop):
                    if b.doc[j].lower_=='it':emit('bound_reference',j-off,j-off+1,cp(anchor))
                    if b.doc[j].lower_=='its' and j+1<q.stop and b.doc[j+1].lemma_=='collapse':
                        emit('bound_reference',j-off,j-off+2,cp(anchor)+g("'s")+cp(b.doc[j+1:j+2]))
    atoms=[i for i in range(n-2) if w[i:i+3] in (['an','atom',"'s"],['an','atom','’s'])]
    if len(atoms)==1:
        for i in range(n-2):
            if w[i:i+2]==['when','it']:
                emit('bound_reference',i+1,i+2,g('the','atom'))
                if w[i+2:i+5]==['undergoes','alpha','decay']:
                    emit('participant_event',i,i+5,g('when','alpha','decay','occurs','in','the','atom'))
        case=atoms[0]+2
        ands=[i for i in range(case+1,n) if w[i]=='and']
        if ands:
            j=ands[0]
            if w[j+1:j+3]==['mass','number']:
                emit('possessor_distribution',j+1,j+3,g('that','same','atom',"'s")+cp(ts[j+1:j+3]))
                emit('paired_correlative',atoms[0],j+3,g('both')+cp(ts[atoms[0]:j+3]))
    for i in range(n-3):
        if w[i:i+4]==['society','and','its','economy']:
            emit('economy_reference',i+2,i+4,g('the','economy','of','that','society'))
        if w[i:i+3]==['its','shape',',']:
            for j in range(i+3,min(n,i+8)):
                if w[j] in {'leaves','bark'}:
                    emit('possessor_distribution',j,j+1,cp(ts[i:i+1])+cp(ts[j:j+1]))
        if w[i:i+2]==['european','society'] and w[i+2:i+5]==['and','its','economy']:
            emit('paired_correlative',i,i+5,g('both')+cp(ts[i:i+5]))
    if w[:3]==['track','the','moon']:
        anchor=ts[1:3]
        for i in range(3,n):
            if w[i:i+2]==['its','shape']:emit('bound_reference',i,i+2,g('the','shape','of')+cp(anchor))
            if w[i]=='it' and i>0 and w[i-1]=='saw':emit('bound_reference',i,i+1,cp(anchor))
    if w[:3]==['plant','bean','seeds']:
        for i in range(3,n-1):
            if w[i:i+2]==['their','growth']:
                emit('bound_reference',i,i+2,g('the','growth','of','those','bean','seeds'))
    if n>3 and w[-3:]==['and','why','?'] and 'acceleration' in w:
        emit('why_ellipsis',n-2,n-1,g('what','explains','that','acceleration'))


def _instructions(b,sent,emit,g,cp):
    ts=list(sent);w=[t.lower_ for t in ts];n=len(ts)
    if not ts or w[0] not in ART or ts[-1].text!='.':return
    # A scenario frame does not add any physical explanation or launch values.
    # This branch is handled below for initial when-clauses as well.
    if w[0]=='paint' and 'three' in w and 'times' in w and w.count('once')==3 and ':' in w:
        colon=w.index(':');obj=ts[1:w.index('three')]
        if obj and all(t.pos_ not in {'VERB','AUX'} for t in obj):
            rest=[]
            for t in ts[colon+1:-1]:
                if t.lower_=='once':rest+=g('paint','it','once')
                else:rest+=cp([t])
            emit('palette_ellipsis',colon+1,n-1,rest)
    if w[0]=='choose' and 'and' in w:
        j=w.index('and')
        if j+1<n and w[j+1]=='sketch':
            emit('imperative_splitting',j,j+1,g('.'))
    if w[0]=='choose' and 'sketch' in w:
        j=w.index('sketch');end=next((k for k in range(j+1,n-1) if ts[k].text==',' and ts[k+1].tag_=='VBG'),n-1)
        obj=ts[j+1:end]
        if obj and not any(t.pos_ in {'VERB','AUX'} for t in obj):
            emit('sketch_means',j,end,g('depict')+cp(obj)+g('by','sketching'))
    if w[:3]==['track','the','moon']:
        drawing=next((i for i,t in enumerate(ts) if t.lower_=='drawing'),None)
        if drawing is not None and w[drawing+1:drawing+3]==['its','shape']:
            tail=list(ts[drawing:-1])
            if any(t.lower_=='noting' for t in tail):
                transformed=[]
                for t in tail:
                    if t.lower_=='drawing':transformed+=g('draw')
                    elif t.lower_=='noting':transformed+=g('note')
                    else:transformed+=cp([t])
                start=drawing-1 if ts[drawing-1].text==',' else drawing
                emit('adjunct_instructions',start,n-1,g(';','while','doing','so',',')+transformed)
    if w[:3]==['plant','bean','seeds']:
        for i in range(n-9):
            if w[i:i+4]==['two','pots',',','one']:
                j=next((j for j in range(i+4,n-2) if w[j:j+2]==['and','one']),None)
                if j is not None and w[i+4:i+6]==['in','sunlight'] and w[j+2:j+4]==['in','shade']:
                    emit('container_partition',i+3,j+2,g('one','pot')+cp(ts[i+4:j])+g('and','the','other','pot'))
        measure=next((i for i,t in enumerate(ts) if t.lemma_=='measure'),None)
        if measure is not None and w[-4:-1]==['for','three','weeks']:
            # Consume the coordinator but leave the planting clause untouched.
            start=measure-1 if measure>0 and w[measure-1]=='and' else measure
            if start>0:
                before=ts[start-1].text
                replacement=g('.','over','three','weeks',',')+cp(ts[measure:-4])+g('.')
                if before==',':start-=1
                emit('measurement_duration',start,n,replacement)


def _nominals(b,sent,emit,g,cp):
    ts=list(sent);w=[t.lower_ for t in ts];n=len(ts)
    # Established institutional/event and author/work relations, never arbitrary
    # personal possession interpreted as authorship or historical fact.
    for i in range(n):
        if w[i:i+3]==['supreme','court',"'s"]:
            end=next((j for j in range(i+3,min(n,i+7)) if ts[j].lemma_=='decision'),None)
            if end is not None:
                emit('institutional_possessive',i,end+1,cp(ts[i+3:end+1])+g('of','the')+cp(ts[i:i+2]))
        if w[i:i+4]==['french','revolution','of','1789']:
            emit('event_year_modifier',i,i+4,cp(ts[i+3:i+4])+cp(ts[i:i+2]))
        if w[i:i+4]==['black','death','of','the'] and i+5<n and w[i+5]=='century' and ts[i+4].text[:1].isdigit():
            emit('named_event_century',i,i+6,g(ts[i+4].text+'-century')+cp(ts[i:i+2]))
        if w[i:i+3]==['shakespeare',"'s",'macbeth']:
            emit('author_work',i,i+3,cp(ts[i+2:i+3])+g('by')+cp(ts[i:i+1]))
    # Initial launch condition rather than an ordinary finite question frame.
    if n>10 and w[:4]==['when','a','ball','is'] and w[4]=='thrown':
        end=next((i for i in range(5,n) if ts[i].text==','),None)
        if end is not None and w[5:end]==['straight','up']:
            emit('launch_scenario',0,end,g('for')+cp(ts[1:3])+cp(ts[4:end]))


def _counted_cardinals(text):
    """Canonical text for the explicitly supported counted-cardinal spellings."""
    import re
    numbers={'one':'1','two':'2','three':'3','four':'4','five':'5','six':'6','seven':'7','eight':'8','nine':'9','ten':'10'}
    units=r'(?:times|pots|examples|drawings|weeks|days|trees)'
    return re.sub(r'\b('+'|'.join(numbers)+r')(?=\s+'+units+r'\b)',lambda m:numbers[m.group().lower()],text,flags=re.I)
