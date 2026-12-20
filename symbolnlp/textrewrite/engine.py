"""Lossless local construction analysis, independent of the old sentence grammar.

Rules preserve explicit construction features under their listed conditions.
This is not a full semantic parser or an entailment model.
"""
from dataclasses import dataclass, asdict
import random
import re

TOKEN = re.compile(r'```[\s\S]*?(?:```|$)|`[^`]*(?:`|$)|"[^"]*(?:"|$)|“[^”]*(?:”|$)|https?://[^\s]+|[A-Za-z_][A-Za-z_0-9]*(?:[\'’][A-Za-z]+)?|\d+(?:\.\d+)?|[^\s]', re.UNICODE)
INFORMATION = {'password','name','names','address','addresses','answer','answers','date','dates',
               'number','numbers','details','information','description','descriptions','title','titles',
               'location','locations','reason','reasons'}
GENRES = {'haiku','haikus','poem','poems','palindrome','palindromes','essay','essays',
          'song','songs','story','stories','letter','letters'}
# Predicate-infinitive complements make the purpose construction identifiable.
BASE_VERBS = {'design','build','find','protect','save','keep','make','use','get','know','learn',
              'understand','avoid','prevent','help','reach','reduce','improve','write','read','answer',
              'identify','describe','explain','test','check','show','tell','provide','report'}
CONTRACTIONS = {"cannot":"can't", "do not":"don't", "does not":"doesn't", "did not":"didn't",
                "will not":"won't", "would not":"wouldn't", "should not":"shouldn't",
                "could not":"couldn't", "must not":"mustn't", "is not":"isn't",
                "are not":"aren't", "was not":"wasn't", "were not":"weren't",
                "have not":"haven't", "has not":"hasn't", "had not":"hadn't"}


@dataclass(frozen=True)
class Token:
    text: str
    start: int
    end: int
    kind: str

    @property
    def lower(self): return self.text.lower().replace('’', "'")


@dataclass(frozen=True)
class Edit:
    start: int
    end: int
    source: str
    replacement: str
    rule: str
    level: str
    features: dict
    conditions: tuple[str,...]


@dataclass(frozen=True)
class RewriteResult:
    text: str
    report: dict

    def to_dict(self): return asdict(self)


def analyze(text):
    """Tokenize without normalization; quoted/code/URL/identifier spans are opaque."""
    if not isinstance(text,str): raise TypeError('text must be a string')
    tokens=[]
    for m in TOKEN.finditer(text):
        value=m.group()
        kind=('literal' if value.startswith(('"','“','`','http://','https://')) else
              'identifier' if '_' in value else 'word' if value[0].isalpha() else
              'number' if value[0].isdigit() else 'punctuation')
        tokens.append(Token(value,m.start(),m.end(),kind))
    return tuple(tokens)


def _case(replacement,source):
    if source.isupper(): return replacement.upper()
    if source[0].isupper(): return replacement[0].upper()+replacement[1:]
    return replacement


def _head(tokens,index,heads):
    """A small NP-prefix grammar; do not consume unknown complements as phrases."""
    # Optional determiner/quantity, possessive or name+possessive, then head.
    for j in range(index,min(index+5,len(tokens))):
        token=tokens[j]
        if token.lower in heads: return j
        if token.lower in {'the','a','an','some','one','two','three','four','five','your','their','my','his','her','our'}: continue
        if token.kind=='number': continue
        if token.text.endswith(("'s",'’s')): continue
        return None
    return None


def _edits(text,tokens,orthography):
    edits=[]
    def add(i,j,replacement,rule,level,features,conditions,copy_slots=False):
        start,end=tokens[i].start,tokens[j-1].end
        # Never rewrite literals or identifiers, or replace through a line boundary.
        if not copy_slots and any(t.kind in {'literal','identifier'} for t in tokens[i:j]): return
        if '\n' in text[start:end] or '\r' in text[start:end]: return
        source=text[start:end]
        replacement=_case(replacement,source)
        if replacement!=source:
            edits.append(Edit(start,end,source,replacement,rule,level,features,tuple(conditions)))
    def seq(i,words):
        return [t.lower for t in tokens[i:i+len(words)]]==words and all(t.kind=='word' for t in tokens[i:i+len(words)])
    for i,t in enumerate(tokens):
        if t.kind!='word': continue
        # Definite information-value question: identify a slot, copy its NP whole.
        # Excludes definitional 'What is a ...?' and all open-domain questions.
        boundary=i==0 or tokens[i-1].text in {'.','!','?'}
        if boundary and (seq(i,['what','is']) or seq(i,['what','are'])):
            h=_head(tokens,i+2,INFORMATION)
            if h is not None:
                prefix=tokens[i+2:h+1]
                definite=bool(prefix) and (prefix[0].lower in {'the','your','their','my','his','her','our'} or
                                          any(x.text.endswith(("'s",'’s')) for x in prefix))
                q=next((j for j in range(h+1,len(tokens)) if tokens[j].text in {'.','!','?'} or tokens[j].kind=='literal'),None)
                if definite and q is not None and tokens[q].text=='?' and all(x.lower not in {'or','and'} for x in tokens[i+2:q]):
                    complement=text[tokens[i+2].start:tokens[q].start]
                    add(i,q+1,'tell me '+complement+'.','information_question_to_request','syntax',
                        {'speech_act':'request_information','answer_slot':text[tokens[i+2].start:tokens[q].start],
                         'number':tokens[i+1].lower},
                        ['standalone present copular question','definite informational noun phrase','information-request reading'],copy_slots=True)
                    add(i,q+1,'provide me with '+complement+'.','information_question_to_request','syntax',
                        {'speech_act':'request_information','answer_slot':complement,'number':tokens[i+1].lower},
                        ['standalone present copular question','definite informational noun phrase','information-request reading'],copy_slots=True)
        # A restrictive relative marker can be varied without moving its clause.
        # Require an explicit nominal head and a finite relative subject predicate.
        if t.lower in {'that','which'} and i>=2 and tokens[i+1:i+2] and tokens[i+1].lower in {'is','are','was','were','can','could','would','will','must','should'}:
            # Local NP island: determiner + supported nonhuman nominal head.
            nonhuman={'substance','chemical','drug','location','place','food','foods','dish','book','report','device','building','car','tool','system','rule','method','thing','things'}
            if tokens[i-1].lower in nonhuman and tokens[i-2].lower in {'a','an','the','some','one','two'}:
                add(i,i+1,'which' if t.lower=='that' else 'that','restrictive_relative_marker','syntax',
                    {'relative':'restrictive','antecedent':tokens[i-1].text,'clause':'unchanged'},
                    ['nonhuman nominal antecedent with determiner','finite subject-relative predicate','no comma introduced'])
        if seq(i,['in','response','to']):
            add(i,i+3,'in reply to','response_relation','lexical',{'relation':'response'},['same prepositional complement'])

        # Local frame: tell + recipient + informational object. Complement unchanged.
        if seq(i,['tell','me']) and _head(tokens,i+2,INFORMATION) is not None:
            add(i,i+2,'provide me with','information_request','construction',
                {'speech_act':'request_information','recipient':'speaker','complement':'unchanged'},
                ['base-form tell + me','informational nominal complement; no quoted speech'])
        if seq(i,['provide','me','with']) and _head(tokens,i+3,INFORMATION) is not None:
            add(i,i+3,'tell me','information_request','construction',
                {'speech_act':'request_information','recipient':'speaker','complement':'unchanged'},
                ['base-form provide + me + with','informational nominal complement'])
        # Compose/write takes an authored-text genre rather than arbitrary objects.
        if t.lower in {'write','compose'} and _head(tokens,i+1,GENRES) is not None:
            # Exclude declarative bare-form uses: an imperative or an infinitive only.
            boundary=i==0 or tokens[i-1].text in {'.','!','?',',',':',';'} or tokens[i-1].lower=='to'
            if boundary:
                add(i,i+1,'compose' if t.lower=='write' else 'write','authored_text','lexical',
                    {'predicate':'author_text','form':'base','object':'unchanged'},
                    ['imperative or infinitive','object head is an authored-text genre'])
        # Purpose adjunct with infinitive; do not touch noun 'order' constructions.
        if seq(i,['in','order','to']) and i+3<len(tokens) and tokens[i+3].lower in BASE_VERBS:
            add(i,i+3,'to','purpose_infinitive','syntax',
                {'relation':'purpose','complement':'same infinitive'},
                ['in order to + known base-form verb'])
        # Construction synonym with identical negated infinitive complement.
        for first,second in [(['be','careful','not','to'],['take','care','not','to']),
                             (['take','care','not','to'],['be','careful','not','to'])]:
            if seq(i,first) and i+4<len(tokens) and tokens[i+4].kind=='word':
                # Only under an explicit modal; excludes unparsed finite agreement.
                if i>0 and tokens[i-1].lower in {'must','should','would','could','may','might','can','will'}:
                    add(i,i+4,' '.join(second),'caution_complement','construction',
                        {'predicate':'exercise_caution','negation_scope':'infinitive','modal':'unchanged'},
                        ['explicit modal governor','negative infinitive complement unchanged'])
        # Multiword connective alternatives preserve position and complement.
        for words,replacement,rule in [(['for','example'],'for instance','exemplification'),
                                       (['for','instance'],'for example','exemplification')]:
            if seq(i,words):
                add(i,i+len(words),replacement,rule,'lexical',{'relation':'example'},['same connective slot'])
        if orthography:
            for expanded,contracted in CONTRACTIONS.items():
                words=expanded.split()
                if seq(i,words):
                    add(i,i+len(words),contracted,'contraction','orthography',{'polarity':'negative'},['unambiguous auxiliary contraction'])
                if t.lower==contracted:
                    add(i,i+1,expanded,'contraction','orthography',{'polarity':'negative'},['unambiguous auxiliary contraction'])
    return edits


def rewrite(text, *, seed=None, orthography=False):
    """Choose a nonoverlapping set of local edits; preserve all other source bytes.

    Reports distinguish construction/syntax/lexical changes from orthography.
    No dictionary sense or whole-sentence parse is silently guessed.
    """
    tokens=analyze(text)
    edits=_edits(text,tokens,orthography)
    # Group by exact source interval; keep alternative realizations at that site.
    sites={}
    for e in edits: sites.setdefault((e.start,e.end),[]).append(e)
    rng=random.SystemRandom() if seed is None else random.Random(seed)
    chosen=[]
    cursor=0
    for (start,end),choices in sorted(sites.items()):
        if start<cursor: continue
        chosen.append(rng.choice(choices))
        cursor=end
    output=[]
    cursor=0
    for e in chosen:
        if text[e.start:e.end]!=e.source: raise ValueError('Invalid source span')
        output.extend([text[cursor:e.start],e.replacement])
        cursor=e.end
    output.append(text[cursor:])
    result=''.join(output)
    # Independent mechanical invariants: literals/identifiers and numeric tokens
    # must survive in order; negation scope is a rule feature, not a token count.
    protected=lambda ts: [t.text for t in ts if t.kind in {'literal','identifier','number'}]
    passed=protected(tokens)==protected(analyze(result))
    if not passed:
        result=text
        chosen=[]
    return RewriteResult(result,{
        'engine':'local_construction_transducer_v1','changed':result!=text,
        'edits':[asdict(e) for e in chosen], 'available_edits':[asdict(e) for e in edits],
        'protected_spans':[asdict(t) for t in tokens if t.kind in {'literal','identifier','number'}],
        'verification':{'protected_tokens_equal':passed,'untouched_text':'copied directly from source',
                        'meaning':'construction-rule conditions only; not independently established'},
        'variability':{'sites':len(sites),'candidate_edits':len(edits),
                       'substantive_sites':len({(e.start,e.end) for e in edits if e.level!='orthography'}),
                       'interpretation':'Local opportunities; no claim of independent global variant count.'},
        'status':'rewritten' if result!=text else 'unchanged',
        'reason':None if result!=text else 'no_licensed_local_construction',
        'limitations':['Local analyses only; no general semantic representation or equivalence proof.',
                       'Quotes, code, identifiers and numbers are opaque.',
                       'Rule coverage is incomplete; unchanged text is not a successful rewrite.']})
