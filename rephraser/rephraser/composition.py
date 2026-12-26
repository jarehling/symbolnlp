"""Compile copied source slots into editable sub-lattices, without text recursion."""
from .lattice import Alt, Lit, Seq

# A copied question slot cannot become a directive under a question wrapper.
MOOD_CHANGERS={'explanation_request','copular_embedding','prefixed_embedding','question_embedding'}
INCOMPATIBLE_CHILDREN={
    'shared_possessive':{'possessor_distribution'},
    'shared_condition_questions':{'possessor_distribution','paired_correlative'},
}


def compile_sentence(b,sent,original,edits):
    if not edits:return original
    cache={}
    def interval(start,end,parent=None):
        key=(start,end,parent.rule if parent else None,parent.start if parent else None,parent.end if parent else None)
        if key in cache:return cache[key]
        suffix={end:Lit(())}
        for i in range(end-1,start-1,-1):
            token=b.doc[i]
            base=b.word(token) if token.pos_ in {'NOUN','VERB','ADJ','ADV'} else Lit([b.tok(token)])
            opts=[(Seq([base,suffix[i+1]]),None,0)]
            for e in edits:
                if e.start!=i or e.end>end:continue
                if parent and (e.start,e.end)==(parent.start,parent.end):continue
                if parent and (e.rule in MOOD_CHANGERS or e.rule in INCOMPATIBLE_CHILDREN.get(parent.rule,set())):continue
                opts.append((Seq([replacement(e),suffix[e.end]]),'addition:'+e.rule,.1))
            suffix[i]=Alt(opts,'struct') if len(opts)>1 else opts[0][0]
        cache[key]=suffix[start]
        return suffix[start]
    def replacement(e):
        parts=[];i=0
        while i<len(e.tokens):
            t=e.tokens[i]
            if t.orig is None or t.text!=b.doc[t.orig].text:
                parts.append(Lit([t]));i+=1;continue
            j=i+1
            while j<len(e.tokens) and e.tokens[j].orig==e.tokens[j-1].orig+1 and e.tokens[j].text==b.doc[e.tokens[j].orig].text:j+=1
            start=t.orig;end=e.tokens[j-1].orig+1
            # Strict containment is the termination/compatibility invariant.
            if e.start<=start<end<=e.end:
                parts.append(interval(start,end,e))
            else:parts.append(Lit(e.tokens[i:j]))
            i=j
        return Seq(parts)
    return Alt([(original,None,0),(interval(sent.start,sent.end),None,0)],'struct')
