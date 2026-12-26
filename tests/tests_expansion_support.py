from rephraser.lattice import Alt,Seq
from rephraser.query_frames import recovered_verbs


def support_assertion(result,line,capability):
    if capability=='question_recovery':
        lemmas={lemma for lemma,tag in recovered_verbs(result.doc).values()}
        assert ('challenge' if line==19 else 'reshape') in lemmas
        return
    required={
        7:{'event_effect_question','shared_possessive'},
        20:{'question_splitting','policy_compound'},
        30:{'question_splitting','barrier_fall'},
        32:{'symbolic_meaning','located_light'},
        34:{'question_splitting','make_use_of'},
    }[line]
    bit={('addition:'+label):1<<i for i,label in enumerate(required)};memo={}
    def masks(node):
        if node in memo:return memo[node]
        if isinstance(node,Alt):
            values={m|bit.get(label,0) for child,label,_ in node.opts for m in masks(child)}
        elif isinstance(node,Seq):
            values={0}
            for child in node.kids:values={a|b for a in values for b in masks(child)}
        else:values={0}
        memo[node]=values;return values
    assert (1<<len(bit))-1 in masks(result.lattice),(line,required)
