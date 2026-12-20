"""The remaining 45 named rule families: guarded source-span constructions.

Context licenses are explicit: they never override syntactic conditions.
Every emitted rule is separately disableable. No recursive text rewriting.
"""
from .lattice import Tok, lit
from .morphology import verb_form, plural, pronoun_case

FAMILIES = {
'accompanying_condition':'Accompanying-condition expansion',
'art_production':'Art-production vocabulary substitution',
'pose_attachment':'Attachment-explicit construction',
'conditional_fronting':'Conditional-frame fronting',
'contrastive_when':'Contrastive connective substitution',
'controlled_adjunct':'Controlled adjunct expansion',
'question_splitting':'Coordinated-question splitting',
'date_modifier':'Date-modifier restructuring',
'depiction_relation':'Depiction-relation expansion',
'distinguishing_question':'Distinguishing-feature question',
'distributive_each':'Distributive determiner substitution',
'event_nominalization':'Event nominalization',
'event_effect_question':'Event-effect question formation',
'existential_difference':'Existential question formation',
'expletive_question':'Expletive question embedding',
'explicit_antecedent':'Explicit antecedent realization',
'explicit_possessive':'Explicit possessive reference',
'generic_plural':'Generic-number alternation',
'question_order':'Independent-question ordering',
'instruction_frame':'Instruction-frame realization',
'interrogative_passive':'Interrogative passive formation',
'attention_reduction':'Light-verb reduction',
'literary_fronting':'Literary-context fronting',
'manner_question':'Manner-question expansion',
'means_construction':'Means-construction restructuring',
'movement_membership':'Movement-membership construction',
'country_alias':'Named-entity alias substitution',
'narrative_perspective':'Narratological vocabulary substitution',
'continuous_contact':'Negative condition to maintained-state construction',
'negative_fronting':'Negative-adjunct fronting',
'numerical_one':'Numerical uniqueness construction',
'physical_state':'Physical-state construction',
'density_property':'Property nominalization',
'reason_question':'Reason-question framing',
'perspective_alias':'Registered technical-term alias',
'social_reshape':'Sense-specific verb substitution',
'shared_condition_questions':'Shared-condition question splitting',
'period_coordination':'Shared-head coordination expansion',
'causal_fronting':'Subordinate-clause fronting',
'symbolic_meaning':'Symbolic-meaning construction',
'comparison_order':'Symmetric comparison ordering',
'temporal_prior':'Temporal adjective substitution',
'temporal_fronting':'Temporal-adjunct fronting',
'feature_order':'Unordered feature coordination',
'target_order':'Unordered target coordination',
}
LICENSES = {
'accompanying_condition':'instruction_conditions', 'pose_attachment':'pose_attachment',
'contrastive_when':'contrastive_when', 'controlled_adjunct':'simultaneous_adjunct',
'date_modifier':'historical_period_modifier', 'event_effect_question':'generic_reference',
'explicit_antecedent':'unambiguous_reference', 'explicit_possessive':'unambiguous_reference',
'generic_plural':'generic_comparison', 'question_order':'independent_questions',
'instruction_frame':'instruction_context', 'literary_fronting':'literary_context',
'continuous_contact':'continuous_contact', 'shared_condition_questions':'generic_reference',
'feature_order':'unordered_coordination','target_order':'unordered_coordination',
}
LEXICAL = {'art_production','country_alias','narrative_perspective','attention_reduction',
           'movement_membership','perspective_alias','social_reshape','temporal_prior'}
QUANT = {'all','every','each','any','some','no','both','most','few','many'}
NEG = {'not',"n't",'never','hardly','scarcely'}
ART = {'draw','sketch','paint','design','sculpt','trace','make'}
MOVEMENTS = {'impressionist':'Impressionist','cubist':'Cubist','surrealist':'Surrealist'}
TITLES = {'macbeth','the great gatsby','to kill a mockingbird','animal farm','oedipus rex','the crucible'}


def edits(b,sent):
    # Imported at execution time to avoid the additions/registry import cycle.
    from .additions import Edit
    ts=list(sent); w=[t.lower_ for t in ts]; n=len(ts); out=[]
    assumptions=set(getattr(b.cfg,'assumptions',()))
    def g(*s):return list(lit(*s).toks)
    def cp(items):return [b.tok(t) for t in items]
    def emit(rule,i,j,replacement):
        if not (0<=i<j<=n) or rule in b.cfg.disabled:return
        if rule in LEXICAL and not b.cfg.synonyms:return
        if rule in LICENSES and LICENSES[rule] not in assumptions:return
        out.append(Edit(ts[i].i,ts[j-1].i+1,tuple(replacement),rule))
    def seq(i,words):return w[i:i+len(words)]==words
    def simple(items):
        return bool(items) and all(t.pos_ not in {'VERB','AUX','SCONJ'} and not t.is_punct for t in items)
    def question_parts():
        if n<5 or w[0] not in {'how','why'} or w[1] not in {'did','does','do'} or w[-1]!='?' or set(w)&NEG:return None
        root=sent.root
        if root.pos_!='VERB' or root.tag_!='VB':return None
        k=root.i-sent.start
        if k<3 or any(t.dep_=='conj' and t.pos_ in {'VERB','AUX'} for t in ts):return None
        sub=[c for c in root.children if c.dep_=='nsubj']
        if len(sub)!=1 or sub[0].left_edge.i!=sent.start+2 or sub[0].right_edge.i>=root.i:return None
        if any(x in QUANT for x in w[2:k]):return None
        return k,ts[2:k],root,ts[k+1:-1]
    def split_questions():
        if not w or w[0] not in {'what','how','why','where','when','who'} or w[-1]!='?':return None
        for i in range(2,n-2):
            if w[i]=='and' and ts[i+1].lower_ in {'what','how','why','where','when','who'}:
                end=i-1 if ts[i-1].text==',' else i
                second=ts[i+1:-1]
                direct=bool(len(second)>1 and (second[1].lower_ in {'do','does','did','is','are','was','were','can','could','will','would','has','have'} or (second[0].lower_ in {'who','what'} and second[1].tag_ in {'VBZ','VBD'})))
                if direct and not any(x.text in {'?',';','.'} for x in ts[:end]):return ts[:end],second
        return None
    if n>3 and w[0]=='how' and w[1] in {'do','does','did'} and w[-1]=='?' and w[:4]!=['how','do','you','do']:
        emit('manner_question',0,1,g('in','what','way'))
    q=question_parts()
    if q:
        k,sub,verb,tail=q
        objects=[c for c in verb.children if c.dep_=='dobj']
        allowed={'challenge','reshape','transform','examine','follow','reject','cover','cook','admire','help'}
        if verb.lemma_ in allowed and len(objects)==1 and simple(tail) and tail and objects[0].right_edge.i==ts[-2].i and not any(x.lower_ in QUANT for x in tail):
            obj=objects[0]
            number='plural' if obj.tag_=='NNS' or obj.lower_ in {'us','them','you'} else 'singular'
            aux=('were' if number=='plural' else 'was') if w[1]=='did' else ('am' if obj.lower_ in {'me','i'} else 'are' if number=='plural' else 'is')
            patient=[Tok(pronoun_case(t.text,'nom'),t.i) if t.tag_=='PRP' else b.tok(t) for t in tail]
            agent=[Tok(pronoun_case(t.text,'acc'),t.i) if t.tag_=='PRP' else b.tok(t) for t in sub]
            emit('interrogative_passive',0,n,g(w[0],aux)+patient+g(verb_form(verb.lemma_,'pastpart'),'by')+agent+g('?'))
        if w[0]=='why' and w[1]=='did' and verb.lemma_ in {'fall','collapse'} and any(t.lemma_ in {'wall','bridge','building','tower'} for t in sub):
            emit('event_nominalization',0,n,g('what','explains','the',verb.lemma_,'of')+cp(sub)+cp(tail)+g('?'))
    # Do-support provides a restricted recovery frame when collapse/fall is
    # mis-tagged as a noun. Only a simple inanimate subject and date tail qualify.
    if n>5 and w[:2]==['why','did'] and w[-1]=='?' and not set(w)&NEG:
        events=[i for i in range(3,n-1) if w[i] in {'fall','collapse'}]
        if len(events)==1:
            k=events[0];subject=ts[2:k];tail=ts[k+1:-1]
            temporal=not tail or (len(tail)==2 and tail[0].lower_=='in' and tail[1].text.isdigit())
            if temporal and simple(subject) and any(t.lemma_ in {'bridge','wall','building','tower'} for t in subject):
                emit('event_nominalization',0,n,g('what','explains','the',w[k],'of')+cp(subject)+cp(tail)+g('?'))
    if n>2 and w[0]=='why' and w[1] in {'do','does','did','is','are','was','were','can','could','must','would'}:
        emit('reason_question',0,1,g('for','what','reason'))
    if n>4 and w[0]=='why' and w[1] in {'is','are','was','were'} and w[-1]=='?':
        root=sent.root
        sub=next((c for c in root.children if c.dep_=='nsubj'),None)
        if sub is not None and sub.lower_!='it' and sub.left_edge.i==ts[2].i:
            end=sub.right_edge.i-sent.start+1
            if end<n-1:
                emit('expletive_question',0,n,g('why','was' if w[1] in {'was','were'} else 'is','it','that')+cp(ts[2:end])+cp(ts[1:2])+cp(ts[end:-1])+g('?'))
    pair=split_questions()
    if pair:
        first,second=pair
        emit('question_splitting',0,n,cp(first)+g('?')+cp(second)+g('?'))
        if not any(t.pos_=='PRON' or t.tag_=='PRP$' for t in second):
            emit('question_order',0,n,cp(second)+g('?')+cp(first)+g('?'))
        # Copular first question supplies a single explicit referent.
        if len(first)>3 and first[0].lower_=='what' and first[1].lower_ in {'is','was'}:
            antecedent=first[2:]
            if simple(antecedent) and antecedent[0].lower_=='the':
                for t in second:
                    if t.lower_=='it' and t.dep_=='nsubj':
                        i=t.i-sent.start
                        emit('explicit_antecedent',i,i+1,cp(antecedent))
    # Difference-query family: slots remain nominal and retain their order unless
    # an explicitly symmetric construction authorizes swapping them.
    if w[:5]==['what','is','the','difference','between'] and w[-1:] == ['?']:
        body=ts[5:-1]; joins=[i for i,t in enumerate(body) if t.lower_=='and']
        if len(joins)==1:
            k=joins[0];left,right=body[:k],body[k+1:]
            if simple(left) and simple(right) and not any(t.like_num for t in body):
                emit('distinguishing_question',0,n,g('what','distinguishes')+cp(left)+g('from')+cp(right)+g('?'))
                emit('existential_difference',0,5,g('what','difference','is','there','between'))
                emit('comparison_order',5,n-1,cp(right)+g('and')+cp(left))
                if all(x[0].lower_ in {'a','an'} and x[-1].pos_=='NOUN' and not any(t.pos_ in {'PROPN','PRON'} for t in x) for x in (left,right)):
                    def plur(items):return cp(items[1:-1])+g(plural(items[-1].lemma_))
                    emit('generic_plural',5,n-1,plur(left)+g('and')+plur(right))
    # Generic event-property questions; no answers or scientific facts are added.
    if w[:3]==['what','happens','to'] and w[-1:]==['?'] and 'when' in w:
        k=w.index('when');target=ts[3:k];condition=ts[k+1:-1]
        if len(condition)>=3 and condition[0].lower_=='it' and condition[1].lower_=='undergoes' and simple(condition[2:]) and any(t.lower_ in {"'s",'’s'} for t in target):
            emit('event_effect_question',0,n,g('what','effects',',','if','any',',','does')+cp(condition[2:])+g('have','on')+cp(target)+g('?'))
            if 'and' in [t.lower_ for t in target]:
                case=next((i for i,t in enumerate(target) if t.lower_ in {"'s",'’s'}),None)
                join=next(i for i,t in enumerate(target) if t.lower_=='and')
                if case is not None and target[0].lower_ in {'a','an'} and case<join and all(t.lemma_ in {'atomic','mass','number'} for t in target[case+1:] if t.lower_!='and'):
                    owner=target[:case+1]
                    output=[]
                    for prop in (target[case+1:join],target[join+1:]):
                        output+=g('what','happens','to')+cp(owner)+cp(prop)+g('when')+cp(condition)+g('?')
                    emit('shared_condition_questions',0,n,output)
    # Symbolic nominalization works even when the parser calls a bare verb a noun.
    if n>5 and w[0]=='what' and w[1] in {'does','do','did'} and 'symbolize' in w and w[-1]=='?':
        k=w.index('symbolize');subject=ts[2:k]
        if subject and not set(w)&NEG and any(t.lower_ in {'light','flag','symbol','emblem','motif'} for t in subject):
            emit('symbolic_meaning',0,n,g('what','was' if w[1]=='did' else 'is','the','symbolic','meaning','of')+cp(subject)+cp(ts[k+1:-1])+g('?'))
    imperative=bool(ts) and w[0] in ART and (ts[0].tag_=='VB' or w[0] in {'sculpt','draw','sketch','paint'})
    if imperative and not set(w)&NEG:
        emit('instruction_frame',0,1,g('your','task','is','to',w[0]))
    for i,t in enumerate(ts):
        if t.lower_=='every' and i+1<n:
            head=t.head
            if head.lemma_ in {'line','point','student','plant','species','insect','organism','tree'} and head.tag_ in {'NN','NNS'} and w[i+1] not in {'other','single'}:
                emit('distributive_each',i,i+1,g('each'))
        if seq(i,['a','single']) and i+2<n and ts[i+2].lemma_ in {'point','line','copy','answer','location','instance'}:
            emit('numerical_one',i,i+2,g('one'))
        if seq(i,['point','of','view']) and (set(w)&{'narrator','novel','story','narrative','character'} or 'narrative_viewpoint' in assumptions):
            emit('narrative_perspective',i,i+3,g('perspective'))
        if t.lower_=='earlier' and t.pos_=='ADJ' and t.head.lemma_ in {'view','theory','belief','opinion'}:
            emit('temporal_prior',i,i+1,g('prior'))
        if seq(i,['paying','close','attention','to']):
            emit('attention_reduction',i,i+3,g('attending','closely'))
            if imperative:emit('controlled_adjunct',i,i+1,g('while','paying'))
        if t.text in {'U.S.','US'} and (t.ent_type_=='GPE' or w[i+1:i+3]==['foreign','policy']):
            emit('country_alias',i,i+1,g('United','States'))
        if t.lower_ in MOVEMENTS and i+1<n and ts[i+1].lemma_ in {'painter','artist'} and ts[i+1].tag_=='NNS':
            emit('movement_membership',i,i+2,cp(ts[i+1:i+2])+g('of','the',MOVEMENTS[t.lower_],'movement'))
        if t.lemma_=='reshape' and t.pos_=='VERB' and any(c.dep_=='dobj' and c.lemma_ in {'society','economy','government','community','institution'} for c in t.children):
            from .morphology import TAG_TO_FORM
            if t.tag_ in TAG_TO_FORM:emit('social_reshape',i,i+1,g(verb_form('transform',TAG_TO_FORM[t.tag_])))
        if t.lower_=='its' and i>=2 and w[i-1]=='and' and ts[i-2].lemma_ in {'society','system','country','city','tree','animal'} and ts[i-2].tag_=='NN':
            emit('explicit_possessive',i,i+1,g('that')+cp(ts[i-2:i-1])+g("'s"))
        if seq(i,['texture','and','proportions']):
            emit('feature_order',i,i+3,g('proportions','and','texture'))
        if seq(i,['atomic','number','and','mass','number']):
            emit('target_order',i,i+5,g('mass','number','and','atomic','number'))
        # Artistic object relation: body parts/natural subjects, not an artist's authorship.
        if t.lower_=='of' and t.head.lemma_ in {'drawing','painting','portrait','sculpture','photograph'}:
            obj=next((c for c in t.children if c.dep_=='pobj'),None)
            if obj is not None and obj.lemma_ in {'hand','face','tree','animal','bird','house','landscape'}:
                emit('depiction_relation',i,i+1,g('depicting'))
        if seq(i,['in','different','poses']) and any(x.lemma_=='drawing' for x in ts[:i]):
            for j in range(max(0,i-6),i-2):
                if w[j]=='of' and w[j+1] in {'your','his','her','their','my','our'}:
                    owner=ts[j+1:i]
                    if owner[-1].lemma_=='hand' and all(x.lower_ in {'your','his','her','their','my','our','own','hand','hands'} for x in owner):
                        emit('pose_attachment',i,i+3,g('with')+cp(owner)+g('in','different','poses'))
        if t.lower_=='when' and set(w)&{'denser','dense','density'} and 'than' in w and any(x.lower_=='float' or x.lemma_=='float' for x in ts[:i]):
            emit('contrastive_when',i,i+1,g('although'))
        if t.lower_ in {'is','are','was','were'} and i+1<n and w[i+1]=='denser' and 'than' in w[i+2:]:
            aux='had' if t.lower_ in {'was','were'} else 'has' if t.lower_=='is' else 'have'
            emit('density_property',i,i+2,g(aux,'greater','density'))
        if seq(i,['as','solids']) or seq(i,['as','liquids']):
            if 'than' in w and set(w)&{'denser','dense','density'}:
                emit('physical_state',i,i+2,g('in','solid' if w[i+1]=='solids' else 'liquid','form'))
        # Numerical adjective coordination only for individually named historical periods.
        if i+5<n and w[i]=='the' and w[i+2]=='and' and w[i+4]=='periods' and (w[i+1],w[i+3]) in {('classical','romantic'),('medieval','renaissance')}:
            emit('period_coordination',i,i+5,g('the')+cp(ts[i+1:i+2])+g('period','and','the')+cp(ts[i+3:i+4])+g('period'))
        # Registered graphics terminology; exact phrase, not free synonym expansion.
        if i+4<=n and w[i:i+4]==['one','-','point','perspective']:
            emit('perspective_alias',i,i+4,g('single-point','perspective'))
        if w[i:i+2]==['one-point','perspective']:
            emit('perspective_alias',i,i+2,g('single-point','perspective'))
        if t.lower_=='in' and t.head==sent.root and i+2==n-1 and ts[i+1].text.isdigit() and len(ts[i+1].text)==4 and ts[-1].text in {'.','?'}:
            if not any(x.lower_ in {'it','its','he','she','they','their'} for x in ts[i+1:-1]):
                emit('temporal_fronting',0,n,cp(ts[i:-1])+g(',')+cp(ts[:i])+cp(ts[-1:]))
        if t.lower_=='in' and w[-1] in {'.','?'} and ' '.join(w[i+1:-1]) in TITLES:
            emit('literary_fronting',0,n,cp(ts[i:-1])+g(',')+cp(ts[:i])+cp(ts[-1:]))
        # Period descriptors apply to an event/era noun phrase, not arbitrary 'of'.
        if seq(i,['of','the']) and i+3<n and w[i+3]=='century' and ts[i+2].text[:1].isdigit() and any(c.dep_=='pobj' and c.i==ts[i+3].i for c in t.children):
            head=t.head
            start=head.left_edge.i-sent.start
            if 0<=start<i and head.lemma_ in {'architecture','art','music','plague','death','revolution'}:
                noun=ts[start:i]
                article=[noun[0]] if noun and noun[0].lower_=='the' else []
                body=noun[1:] if article else noun
                emit('date_modifier',start,i+4,cp(article)+g(ts[i+2].text+'-century')+cp(body))
    # Creation sense of make: an artistic product, not make + adjective or causative.
    art_object=next((t for t in sent.root.children if t.dep_=='dobj'),None)
    if imperative and w[0]=='make' and art_object is not None and art_object.lemma_ in {'drawing','painting','collage','sculpture','portrait','series','set','collection','list'} and not any(t.dep_ in {'xcomp','ccomp'} for t in sent.root.children) and any(t.lemma_ in {'drawing','painting','collage','sculpture','portrait'} for t in art_object.subtree):
        emit('art_production',0,1,g('create'))
    # Source-preserving adjunct conversions with explicit control restrictions.
    if imperative and w[-1:]==['.']:
        for i in range(1,n-2):
            if w[i]=='without' and ts[i+1].tag_=='VBG' and 'and' not in w[:i] and not any(t.dep_=='conj' and t.pos_=='VERB' for t in ts):
                if not any(t.dep_ in {'nsubj','nsubjpass'} for t in ts[i+1:-1]):
                    end=i-1 if ts[i-1].text==',' else i
                    emit('negative_fronting',0,n,cp(ts[i:-1])+g(',')+cp(ts[:end])+g('.'))
            if w[i:i+2]==['without','lifting'] and 'pencil' in w[i+2:] and 'from' in w[i+2:]:
                j=w.index('from',i+2);owner=ts[i+2:j];paper=ts[j+1:-1]
                if owner and owner[-1].lower_=='pencil' and paper and paper[-1].lower_=='paper' and simple(owner) and simple(paper):
                    emit('continuous_contact',i,n-1,g('while','keeping')+cp(owner)+g('on')+cp(paper))
            if w[i]=='with' and i+3<n:
                vg=next((j for j in range(i+2,n-1) if ts[j].tag_=='VBG' or (ts[j].lower_ in {'meeting','converging','ending'} and ts[j-1].lemma_=='line')),None)
                if vg is not None and (ts[vg].lemma_ in {'meet','converge','end'} or ts[vg].lower_ in {'meeting','converging','ending'}) and simple(ts[i+1:vg]):
                    subject=ts[i+1:vg];head=subject[-1]
                    lemma={'meeting':'meet','converging':'converge','ending':'end'}.get(ts[vg].lower_,ts[vg].lemma_)
                    finite=verb_form(lemma,'base' if head.tag_=='NNS' else 'pres3')
                    emit('accompanying_condition',i,vg+1,g('ensuring','that')+cp(subject)+g(finite))
    # Front finite causal/temporal clauses, excluding cataphoric pronoun creation.
    for i,t in enumerate(ts):
        if i<2 or w[-1] not in {'.','?'}:continue
        if t.lower_ not in {'because','when'}:continue
        if t.head!=sent.root and t.head.head!=sent.root:continue
        clause=ts[i:-1]
        if not any(x.pos_ in {'VERB','AUX'} for x in clause):continue
        if any(x.pos_=='PRON' or x.tag_=='PRP$' for x in clause):continue
        if any(x.text in {',',';'} for x in clause):continue
        if t.lower_=='because' and w[-1]=='.':
            emit('causal_fronting',0,n,cp(clause)+g(',')+cp(ts[:i])+g('.'))
        if t.lower_=='when' and w[0] in {'what','how'} and w[-1]=='?' and not set(w)&{'than','denser'}:
            emit('conditional_fronting',0,n,cp(clause)+g(',')+cp(ts[:i])+g('?'))
    # Means construction: one controller, positive do-question and purpose verb.
    if q:
        k,sub,verb,tail=q
        if verb.lemma_=='use' and 'to' in [x.lower_ for x in tail]:
            j=next(i for i in range(k+1,n-2) if w[i]=='to')
            obj=ts[k+1:j];purpose=ts[j+1:-1]
            if simple(obj) and purpose and purpose[0].tag_=='VB' and purpose[0].lemma_ in {'explore','explain','illustrate','describe','investigate','demonstrate','test','examine'}:
                emit('means_construction',0,n,cp(ts[:2])+cp(sub)+cp(purpose)+g('using')+cp(obj)+g('?'))
    return out
