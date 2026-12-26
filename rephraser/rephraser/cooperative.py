"""Bounded question and naming frames; no answer keywords or LLM calls.

All matches use source tokens. New rules remain individually disableable.
The two reused IDs extend existing spatial-proximity and country-alias rules.
"""
from .lattice import lit

RULES={
 'locative_find':'Generic locative find-question passive',
 'nearest_approach':'Physical nearest-approach vocabulary',
 'thermal_superlative':'Literal temperature superlative vocabulary',
 'conditional_location':'Possessive location-query realization',
 'copular_location':'Copular locative wh-preposition stranding',
 'border_relation':'Geographical shared-border realization',
 'historical_home':'Historical civilization-location realization',
 'naming_request':'Taxonomic naming-request realization',
 'taxonomic_membership':'Taxonomic membership predicate',
 'taxonomic_preposition':'Taxonomic wh-preposition stranding',
 'taxonomic_fronting':'In-situ taxonomic question fronting',
 'taxonomic_relative':'Embedded taxonomic relative stranding',
 'legal_attorney':'Legal defense-lawyer vocabulary',
 'embedded_request':'Embedded identification-request verb',
 'locative_passive_fronting':'In-situ passive location-question fronting',
}
LEXICAL={'nearest_approach','thermal_superlative','border_relation','legal_attorney','spatial_proximity','country_alias'}
RANKS={'phylum','class','order','family','genus','species','kingdom'}
PLACES={'planet','continent','country','city','room','region','island'}
CIVILIZATIONS={'mesopotamia','sumer','babylonia','assyria'}


def edits(b,sent):
    from .additions import Edit
    ts=list(sent);w=[t.lower_ for t in ts];n=len(ts);out=[]
    def g(*words):return list(lit(*words).toks)
    def cp(a,z):return [b.tok(t) for t in ts[a:z]]
    def emit(rule,a,z,replacement):
        if rule in b.cfg.disabled or rule in LEXICAL and not b.cfg.synonyms:return
        out.append(Edit(sent.start+a,sent.start+z,tuple(replacement),rule))
    def nominal(a,z):
        return a<z and all(t.pos_ in {'NOUN','PROPN','PRON','DET','ADJ','NUM','CCONJ'} or t.tag_=='POS' or (t.lower_=='oven' and t.i>sent.start and b.doc[t.i-1].lower_=='microwave') for t in ts[a:z])
    def number(a,z):
        return 'pl' if any(t.lower_=='and' or t.tag_ in {'NNS','NNPS'} for t in ts[a:z]) else 'sg'
    # Bare source find is locative only in a geographical PP + generic one frame.
    if n>7 and w[0] in {'on','in'} and w[1]=='which' and w[2] in PLACES and w[3:6]==['does','one','find'] and w[-1]=='?' and nominal(6,n-1):
        emit('locative_find',3,n-1,g('are' if number(6,n-1)=='pl' else 'is')+cp(6,n-1)+g('found'))
    if n>6 and w[:3]==['which','planet','comes'] and w[3:5]==['closest','to'] and w[-1]=='?' and nominal(5,n-1):
        emit('nearest_approach',3,4,g('nearest'))
    for i,t in enumerate(ts):
        if w[i:i+3]==['hottest','surface','temperatures'] or w[i:i+2]==['hottest','temperatures']:
            emit('thermal_superlative',i,i+1,g('highest'))
        if w[i:i+2]==['shares','a'] and i+5<n and w[i+2] in {'long','short'} and w[i+3:i+6]==['land','border','with'] and set(w[:i]) & {'continent','country','state','region'}:
            emit('border_relation',i,i+1,g('has'))
        if w[i:i+2]==['close','to'] and i>0 and w[i-1]=='be' and 'should' in w[:i] and set(w[:i]) & {'pantry','kitchen','room','bedroom','building','school','house','hospital'} and w[i+2:i+5]==['what','other','room']:
            emit('spatial_proximity',i,i+2,g('near'))
        if w[i:i+2]==['defense','lawyer'] and set(w)&{'case','trial','court'}:
            emit('legal_attorney',i+1,i+2,g('attorney'))
        # Registered proper-name alias, in political-office frames. Exclude extensions
        # such as “United States of Mexico” and names of corporations/organizations.
        if w[i:i+2]==['united','states'] and i>0 and w[i-1]=='the' and set(w[:i]) & {'president','vice','senator','government'} and (i+2==n or w[i+2]!='of') and t.text=='United' and ts[i+1].text=='States' and not (i+2<n and ts[i+2].pos_=='PROPN'):
            emit('country_alias',i,i+2,g('U.S.'))
    # Retain the exact hypothetical prefix and possessor; no pronoun resolution.
    for k in range(n-7):
        if (k==0 or w[k-1]==',') and w[k:k+3]==['what','would','be'] and w[-2:] == ['location','?']:
            possessive=n-3
            if w[possessive] in {"'s",'’s'} and nominal(k+3,possessive):
                emit('conditional_location',k,n,g('where','would')+cp(k+3,possessive)+g('be','?'))
    if n>5 and w[:2]==['in','which'] and w[2] in PLACES and w[3] in {'is','are','was','were'} and nominal(4,n-1) and w[-1]=='?':
        emit('copular_location',0,n,cp(1,4)+cp(4,n-1)+g('in','?'))
    if n==8 and w[:6]==['which','continent','was','once','home','to'] and w[6] in CIVILIZATIONS and w[-1]=='?':
        emit('historical_home',0,n,g('on','which','continent','was')+cp(6,7)+g('once','located','?'))
    if n>4 and w[:2]==['identify','the'] and w[2] in RANKS and w[3]=='of' and nominal(4,n-1) and w[-1]=='.':
        emit('naming_request',0,1,g('give','the','name','of'))
    if b.cfg.information_requests and n>5 and w[:3]==['tell','me','which'] and w[3] in PLACES:
        emit('embedded_request',0,2,g('state'))
    # Taxonomic surface slots recover these explicit constructions even when a
    # biological name is tagged as a verb. Only genuinely nominal slots qualify.
    for k,t in enumerate(ts):
        if w[k] not in {'belong','belongs'}:continue
        singular=w[k]=='belongs'
        if k>0 and nominal(0,k) and w[k+1:k+3]==['to','the'] and k+3<n and w[k+3] in RANKS and w[-1]=='.':
            emit('taxonomic_membership',k,k+2,g('is' if singular else 'are','a','member','of') if singular else g('are','members','of'))
        if k>0 and nominal(0,k) and w[k+1:k+3]==['to','which'] and k+4==n-1 and w[k+3] in RANKS and w[-1]=='?':
            emit('taxonomic_fronting',0,n,g('which')+cp(k+3,k+4)+g('does' if singular else 'do')+cp(0,k)+g('belong','to','?'))
    if n>6 and w[:2]==['to','which'] and w[2] in RANKS and w[3] in {'do','does','did'} and w[-2:] == ['belong','?'] and nominal(4,n-2):
        emit('taxonomic_preposition',0,n,cp(1,n-1)+g('to','?'))
    if n>7 and w[:2]==['name','the'] and w[2] in RANKS and w[3:5]==['to','which'] and w[-2] in {'belong','belongs'} and w[-1]=='.' and nominal(5,n-2):
        emit('taxonomic_relative',3,n-1,g('that')+cp(5,n-1)+g('to'))
    # Explicit are/is ... found in which room frame. Preserve both and subject.
    if n>7 and w[-5:]==['found','in','which','room','?']:
        k=n-5
        aux=next((i for i in range(k) if w[i] in {'is','are','was','were'}),None)
        if aux and nominal(0,aux) and (aux+1==k or w[aux+1:k]==['both']):
            emit('locative_passive_fronting',0,n,g('in','which','room')+cp(aux,aux+1)+cp(0,aux)+cp(aux+1,k)+g('found','?'))
    return out


def inventory():
    return {'new_rule_count':len(RULES),
            'new_rules':[{'id':key,'name':name,'status':'implemented_bounded',
                          'requires_information_requests':key=='embedded_request',
                          'requires_synonyms':key in LEXICAL} for key,name in RULES.items()],
            'extended_existing_rules':['country_alias','spatial_proximity']}
