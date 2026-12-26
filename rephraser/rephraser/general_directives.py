"""Cross-domain source constructions, developed on the authored cross-domain corpus.

No benchmark text, line numbers, subjects, or answer keys are consulted here.
Recognition uses grammatical slots and small sense/frame registries. Source
negation, addressees, modality, numeric values, and untouched spans are retained.
"""
from .lattice import lit

NOMINALIZATIONS={
 'explain':('directive_explanation',('provide','an','explanation','of')),
 'describe':('directive_description',('provide','a','description','of')),
 'summarize':('directive_summary',('provide','a','summary','of')),
 'define':('directive_definition',('give','a','definition','of')),
 'list':('directive_listing',('provide','a','list','of')),
 'translate':('directive_translation',('provide','a','translation','of')),
 'predict':('directive_prediction',('make','a','prediction','about')),
 'revise':('directive_revision',('make','revisions','to')),
 'state':('directive_statement',('provide','a','statement','of')),
}
RULES={
 **{rule:verb+' directive to an event-noun request' for verb,(rule,_) in NOMINALIZATIONS.items()},
 'comparison_request':'Comparison request with explicit comparison noun',
 'indirect_information_request':'Licensed modal information request to polite imperative',
 'recipient_information':'Tell recipient a wh-complement to let recipient know',
 'recipient_inquiry':'Ask recipient an indirect question to inquire of recipient',
 'recipient_demonstration':'Show recipient how/where with explicit recipient preposition',
 'informational_provision':'Give informational content to provide content',
 'verification_directive':'Check an explicit proposition or verifiable artifact',
 'replacement_converse':'Replace X with Y to substitute Y for X',
 'technical_restart':'Restart a computer device to reboot that device',
 'data_ordering':'Sort data objects by a key to order them by that key',
 'quantitative_determination':'Find an explicit mathematical quantity to determine it',
 'equation_balancing':'Balance an equation to put it into balanced form',
 'text_composition':'Write a textual artifact to compose that artifact',
 'graph_drawing':'Draw a graph to produce a graph',
 'text_combination':'Combine sentences or paragraphs to join them',
 'redundancy_elimination':'Remove textual redundancy to eliminate it',
 'evidence_identification':'Identify discourse evidence to point it out',
 'negative_inclusion':'Do not include X in Y to leave X out of Y',
 'spatial_query':'Locative where question to at what location question',
 'temporal_query':'Adverbial what-time question with explicit preposition',
 'absence_predicate':'Missing information to absent information in a from-frame',
 'intransitive_change':'Nonagentive change to become different',
 'elliptical_time':'Elliptical why now/then to explicit deictic time',
 'action_repetition':'Repeat an explicit action to do that action again',
 'embedded_polar':'Finite embedded whether/if question alternation',
 'discernment_tell':'Tell whether without recipient to determine whether',
 'question_embedding':'Parsed wh-question to licensed indirect information request',
 'feasibility_query':'Existence of a way to act to practical-possibility query',
}
EXTENSIONS={'manner_question','interrogative_passive','symbolic_meaning'}
LEXICAL={'verification_directive','technical_restart','data_ordering','quantitative_determination',
 'text_composition','text_combination','redundancy_elimination','evidence_identification',
 'absence_predicate','discernment_tell','informational_provision'}
LICENSED={'indirect_information_request','recipient_information','spatial_query','temporal_query','manner_question','question_embedding','feasibility_query'}
WH={'what','which','who','where','when','why','how','whether','if'}
NP_POS={'DET','NOUN','PROPN','PRON','ADJ','NUM','ADP','CCONJ'}
ARTIFACTS={'paragraph','account','review','explanation','letter','note','report','message','story','essay','conclusion','introduction','sentence','dialogue','poem','summary'}
CONTENT={'answer','example','feedback','explanation','instruction','direction','name','form','definition','summary','description','title','reason'}
ACTIONS={'test','experiment','step','process','procedure','calculation','operation','measurement','task'}
QUANTITIES={'area','perimeter','volume','radius','diameter','length','slope','density','mass','speed','median','mean','average','probability','sum','product','ratio','percentage'}
DEVICES={'laptop','computer','server','router','workstation','device','tablet','phone'}


def edits(b,sent):
    from .additions import Edit
    ts=list(sent);w=[t.lower_ for t in ts];n=len(ts);out=[]
    def g(*words):return list(lit(*words).toks)
    def cp(a,z):return [b.tok(t) for t in ts[a:z]]
    def emit(rule,a,z,words):
        if not 0<=a<z<=n or rule in b.cfg.disabled:return
        if rule in LEXICAL and not b.cfg.synonyms:return
        if rule in LICENSED and not b.cfg.information_requests:return
        out.append(Edit(sent.start+a,sent.start+z,tuple(words),rule))
    def local(t):return t.i-sent.start
    def simple_np(a,z):
        return a<z and any(t.pos_ in {'NOUN','PROPN','PRON'} or (t.tag_=='VBG' and t.dep_=='xcomp') for t in ts[a:z]) and all(t.pos_ in NP_POS or t.tag_=='POS' or (t.tag_ in {'VBG','VBN'} and t.dep_ in {'amod','dobj','xcomp'}) for t in ts[a:z])
    def obj(t):return next((c for c in t.children if c.dep_=='dobj'),None)
    def is_directive(i):
        t=ts[i]
        if t.text.lower()!=t.lemma_.lower() and t.tag_ not in {'VB','VBP'}:return False
        if any(c.dep_ in {'nsubj','nsubjpass','aux','auxpass','neg'} for c in t.children):return False
        if t.dep_ in {'ROOT','conj'} and t.pos_=='VERB' and t.tag_ in {'VB','VBP'}:return True
        # Recover a bare dictionary-form command followed by a short noun phrase.
        # This is not general POS recovery and cannot consume a finite statement.
        return i==0 and t.lower_ in {'define','summarize'} and simple_np(i+1,n-1)
    def complement(i):
        j=i+1
        if j>=n-1:return False
        if w[j] in WH or ts[j].pos_ in {'DET','NOUN','PROPN','PRON','ADJ','NUM'} or (ts[j].tag_ in {'VBG','VBN'} and ts[j].dep_ in {'amod','dobj','xcomp'}):return True
        return w[j] in {'exactly','specifically'} and j+1<n and w[j+1] in WH
    for i,t in enumerate(ts):
        directive=is_directive(i)
        if directive and complement(i) and w[i] in NOMINALIZATIONS:
            rule,phrase=NOMINALIZATIONS[w[i]]
            emit(rule,i,i+1,g(*phrase))
        if directive and w[i]=='compare' and complement(i):
            with_=next((j for j in range(i+2,n-1) if w[j] in {'with','to'} and (ts[j].head.i==t.i or (ts[j].head.head.i==t.i and ts[j].head.dep_ in {'dobj','xcomp'}))),None)
            if with_ is not None and simple_np(i+1,with_):
                emit('comparison_request',i,with_+1,g('make','a','comparison','between')+cp(i+1,with_)+g('and'))
            elif not any(c.lower_ in {'with','to'} and c.dep_=='prep' for c in t.children):
                emit('comparison_request',i,i+1,g('make','a','comparison','of'))
        if directive and w[i] in {'tell','ask'}:
            j=next((j for j in range(i+2,min(n,i+10)) if w[j] in WH),None)
            if j is not None and simple_np(i+1,j):
                if w[i]=='tell':emit('recipient_information',i,j,g('let')+cp(i+1,j)+g('know'))
                else:emit('recipient_inquiry',i,j,g('inquire','of')+cp(i+1,j))
        if directive and w[i]=='show':
            j=next((j for j in range(i+2,min(n,i+10)) if w[j] in {'how','where'}),None)
            if j is not None and simple_np(i+1,j):
                emit('recipient_demonstration',i,j,g('demonstrate','to')+cp(i+1,j) if w[j]=='how' else g('point','out','to')+cp(i+1,j))
        o=obj(t)
        if directive and w[i]=='check' and (w[i+1:i+2] in [['whether'],['if'],['that']] or (o is not None and o.lemma_.lower() in {'spelling','calculation','answer','dimension','connection','setting','date','permission','equation'})):
            emit('verification_directive',i,i+1,g('verify'))
        if directive and w[i]=='restart' and o is not None and o.lemma_.lower() in DEVICES:
            emit('technical_restart',i,i+1,g('reboot'))
        if directive and w[i]=='sort' and o is not None and o.lemma_.lower() in {'record','row','entry','file','number','item','result'} and any(c.lower_=='by' and c.dep_=='prep' for c in t.children):
            emit('data_ordering',i,i+1,g('order'))
        if directive and w[i]=='find' and o is not None and o.lemma_.lower() in QUANTITIES and any(c.lower_=='of' for c in o.children):
            emit('quantitative_determination',i,i+1,g('determine'))
        if directive and w[i]=='balance' and o is not None and o.lemma_.lower()=='equation':
            z=o.right_edge.i-sent.start+1
            if z<n and w[z]=='for':
                reaction=next((c for c in ts[z].children if c.dep_=='pobj' and c.lemma_.lower()=='reaction'),None)
                if reaction is not None:z=local(reaction.right_edge)+1
            if o.left_edge.i==t.i+1:emit('equation_balancing',i,z,g('put')+cp(i+1,z)+g('into','balanced','form'))
        if directive and w[i]=='write' and o is not None and o.lemma_.lower() in ARTIFACTS:
            emit('text_composition',i,i+1,g('compose'))
        if directive and w[i]=='draw' and o is not None and o.lemma_.lower()=='graph':
            emit('graph_drawing',i,i+1,g('produce'))
        if directive and w[i]=='combine' and o is not None and o.lemma_.lower() in {'sentence','paragraph'}:
            emit('text_combination',i,i+1,g('join'))
        if directive and w[i]=='remove' and o is not None and o.lemma_.lower() in {'repetition','redundancy','duplication'}:
            emit('redundancy_elimination',i,i+1,g('eliminate'))
        if directive and w[i]=='identify' and o is not None and o.lemma_.lower() in {'claim','evidence','assumption','error','difference','similarity','limitation','strength','weakness'}:
            emit('evidence_identification',i,i+1,g('point','out'))
        # Informational give: direct content; or recipient followed by content.
        # Dative recovery handles a misparsed “the visitor directions”.
        if directive and w[i]=='give':
            head=next((j for j in range(i+2,min(n,i+9)) if ts[j].lemma_.lower() in CONTENT and ts[j].pos_=='NOUN'),None)
            if head is not None:
                recipient=next((c for c in t.children if c.dep_=='dative' and c.pos_!='ADP'),None)
                if recipient is not None and recipient.left_edge.i==t.i+1 and recipient.right_edge.i<sent.start+head:
                    end=local(recipient.right_edge)+1
                    emit('informational_provision',i,end,g('provide')+cp(i+1,end)+g('with'))
                elif o is not None and any(c.dep_=='compound' and c.lemma_.lower() in {'visitor','student','reader','trainee','user'} for c in o.children):
                    c=next(c for c in o.children if c.dep_=='compound' and c.lemma_.lower() in {'visitor','student','reader','trainee','user'})
                    end=local(c)+1
                    if simple_np(i+1,end):emit('informational_provision',i,end,g('provide')+cp(i+1,end)+g('with'))
                elif o is not None and not any(c.dep_=='dative' for c in t.children):
                    emit('informational_provision',i,i+1,g('provide'))
        if directive and w[i]=='replace':
            k=next((j for j in range(i+2,n-2) if w[j]=='with'),None)
            if k is not None:
                pobj=next((c for c in ts[k].children if c.dep_=='pobj'),None)
                if pobj is not None:
                    end=local(pobj.right_edge)+1
                    if simple_np(i+1,k) and simple_np(k+1,end):
                        emit('replacement_converse',i,end,g('substitute')+cp(k+1,end)+g('for')+cp(i+1,k))
        if directive and w[i]=='repeat' and o is not None:
            event=o.lemma_.lower() in ACTIONS or (o.lower_=='it' and any(x.lemma_.lower() in ACTIONS for x in ts[:i]))
            end=local(o.right_edge)+1
            if event and o.left_edge.i==t.i+1 and simple_np(i+1,end):
                emit('action_repetition',i,end,g('do')+cp(i+1,end)+g('again'))
        if t.lower_=='whether' and t.dep_=='mark' and t.head.dep_ in {'ccomp','xcomp'} and t.head.head.lemma_.lower() in {'know','check','ask','tell','determine','verify','wonder'} and i+1<n and w[i+1] not in {'to','or'} and (t.head.tag_ not in {'VB','VBG','VBN'} or any(c.dep_ in {'aux','auxpass'} and c.tag_ in {'MD','VBP','VBZ','VBD'} for c in t.head.children)):
            emit('embedded_polar',i,i+1,g('if'))
        if t.lemma_=='tell' and t.pos_=='VERB' and any(c.dep_=='ccomp' and any(x.lower_=='whether' for x in c.children) for c in t.children) and not any(c.dep_ in {'dative','dobj'} for c in t.children):
            from .morphology import TAG_TO_FORM,verb_form
            if t.tag_ in TAG_TO_FORM:emit('discernment_tell',i,i+1,g(verb_form('determine',TAG_TO_FORM[t.tag_])))
        if w[i:i+2]==['missing','from'] and i>0 and w[i-1] in {'is','are','was','were'} and {t.lemma_.lower() for t in ts[:i]} & {'information','detail','entry','data','citation','reference','field'}:
            emit('absence_predicate',i,i+1,g('absent'))
        if t.lemma_=='change' and t.dep_=='ROOT' and t.tag_ in {'VBD','VBZ'} and not any(c.dep_ in {'dobj','aux','auxpass','prt'} for c in t.children):
            sub=next((c for c in t.children if c.dep_=='nsubj'),None)
            if sub is not None and (sub.lower_=='what' or sub.lemma_.lower() in {'setting','file','schedule','result','plan','output','value'}):
                emit('intransitive_change',i,i+1,g('became' if t.tag_=='VBD' else 'becomes','different'))
    if n>6 and w[:5]==['is','there','a','way','to'] and ts[5].tag_=='VB' and w[-1]=='?':
        emit('feasibility_query',0,5,g('is','it','possible','to'))
    if n>5 and w[0]=='what' and w[1] in {'do','does','did'} and w[-1]=='?':
        k=next((i for i in range(3,n-1) if w[i]=='mean'),None)
        concepts={'word','term','idiom','phrase','symbol','expression','sign','abbreviation','sentence','passage'}
        if k is not None and w[k-1] in concepts and all(t.pos_ in {'DET','NOUN','PROPN','ADJ','NUM'} or t.tag_=='POS' or t.lower_ in concepts|{'this','that','these','those'} for t in ts[2:k]):
            emit('symbolic_meaning',0,n,g('what','was' if w[1]=='did' else 'is','the','meaning','of')+cp(2,k)+cp(k+1,n-1)+g('?'))
    # Modal requests retain their recipient and all complement content. The caller
    # must explicitly license the indirect speech-act interpretation.
    for start in range(max(0,n-3)):
        if start and w[start-1] not in {',',':'}:continue
        if w[start:start+2] in [['could','you'],['would','you'],['can','you']] and start+2<n and w[start+2] in {'explain','describe','tell','show'} and w[-1]=='?':
            emit('indirect_information_request',start,n,g('please')+cp(start+2,n-1)+g('.'))
    # Existing manner-question family, extended to modal interrogatives without
    # guessing or inflecting the main verb (also robust to noun-tagging errors).
    if n>4 and w[0]=='how' and w[1] in {'can','could','will','would','should','might'} and w[-1]=='?':
        emit('manner_question',0,1,g('in','what','way'))
    root=sent.root
    if n>4 and w[0]=='where' and w[-1]=='?' and root.lemma_.lower() in {'store','put','park','sit','wait','live','meet','save'}:
        emit('spatial_query',0,1,g('at','what','location'))
    if n>5 and w[:2]==['what','time'] and w[2] in {'should','can','will','did','does','do'} and root.lemma_.lower() in {'leave','arrive','depart','meet','start','begin','finish','return'} and w[-1]=='?':
        emit('temporal_query',0,2,g('at','what','time'))
    if w in [['why','now','?'],['why','then','?']]:
        emit('elliptical_time',1,2,g('at','this' if w[1]=='now' else 'that','time'))
    if n>5 and w[:3]==['do','not','include']:
        k=next((i for i in range(4,n-1) if w[i]=='in'),None)
        if k is not None and simple_np(3,k):
            emit('negative_inclusion',0,k+1,g('leave')+cp(3,k)+g('out','of'))
    # Explicit wh-object passive: a small transitive valency registry, with no
    # lost tail arguments and no assumptions about a mis-tagged main verb.
    if n>5 and w[0]=='what' and w[1] in {'do','does','did'} and w[-1]=='?' and w[-2] in {'represent','measure','contain','include'} and simple_np(2,n-2):
        from .morphology import verb_form
        emit('interrogative_passive',0,n,g('what','was' if w[1]=='did' else 'is',verb_form(w[-2],'pastpart'),'by')+cp(2,n-2)+g('?'))
    if n>2 and w[0] in {'what','which','who','whose','where','when','why','how'} and w[-1]=='?' and root.pos_ in {'VERB','AUX'}:
        subjects=[c for c in root.children if c.dep_ in {'nsubj','nsubjpass'}]
        compound=any(w[i] in {',',';','and','or'} and w[i+1] in {'what','which','who','where','when','why','how'} for i in range(n-1))
        if len(subjects)!=1 and not compound and root.tag_ in {'VBZ','VBP','VBD'} and root.lemma_!='be' and w[0] in {'which','what','whose'} and simple_np(0,local(root)):
            emit('question_embedding',0,n,g('tell','me')+cp(0,n-1)+g('.'))
        if len(subjects)==1 and not compound:
            subject=subjects[0];a=local(subject.left_edge);z=local(subject.right_edge)+1;r=local(root)
            deictic=root.lemma_=='be' and r+1==n-2 and w[-2] in {'this','that','these','those','it','they','he','she','you','we'}
            if deictic and w[0]!='why':
                emit('question_embedding',0,n,g('tell','me')+cp(0,r)+cp(r+1,n-1)+cp(r,r+1)+g('.'))
            if a==0 and z<=r and not deictic and (any(t.tag_ in {'WP','WP$','WDT'} for t in ts[a:z]) or w[:2] in [['how','many'],['how','much']]):
                emit('question_embedding',0,n,g('tell','me')+cp(0,n-1)+g('.'))
            elif a>1 and z<=r and not any(t.text in {',',';'} for t in ts[a:z]):
                auxes=[t for t in ts[:a] if t.dep_ in {'aux','auxpass'} and t.head.i==root.i]
                aux=auxes[0] if len(auxes)==1 else root if root.lemma_=='be' and r<a else None
                # Copular inversion has its subject after the root; handled separately below.
                if aux is not None and local(aux)==a-1:
                    k=local(aux)
                    if aux.lower_ in {'do','does','did'} and r==z and root.tag_=='VB' and not any(t.dep_=='neg' for t in ts):
                        from .morphology import verb_form
                        v=verb_form(root.lemma_,'past' if aux.lower_=='did' else 'pres3' if aux.lower_=='does' else 'base')
                        emit('question_embedding',0,n,g('tell','me')+cp(0,k)+cp(a,z)+g(v)+cp(r+1,n-1)+g('.'))
                    elif aux.tag_=='MD' and local(aux)==a-1:
                        emit('question_embedding',0,n,g('tell','me')+cp(0,k)+cp(a,z)+cp(k,k+1)+cp(z,n-1)+g('.'))
            if root.lemma_=='be' and r>0 and a==r+1 and z<=n-1 and not (w[0]=='why' and z==n-1) and not any(t.text in {',',';'} for t in ts[a:z]):
                emit('question_embedding',0,n,g('tell','me')+cp(0,r)+cp(a,z)+cp(r,r+1)+cp(z,n-1)+g('.'))
    # Preserve an addressee or conditional prefix, then use the same question
    # realizer on the main interrogative span. Recursion strictly removes a prefix.
    if n>4 and w[0] not in WH|{'whose'} and w[-1]=='?':
        start=next((i for i in range(1,n-2) if w[i] in WH|{'whose'} and w[i-1] in {',',':'}),None)
        recipient_prefix=start is not None and w[0] in {'to','for'} and simple_np(1,start-1)
        if start is not None and (sent.root.i>=sent.start+start or recipient_prefix):
            out.extend(edits(b,sent[start:]))
    return out


def inventory():
    return {'new_rule_count':len(RULES),'new_rules':[dict(id=k,name=v,requires_information_requests=k in LICENSED,requires_synonyms=k in LEXICAL) for k,v in RULES.items()],
            'extended_existing_rules':sorted(EXTENSIONS)}
