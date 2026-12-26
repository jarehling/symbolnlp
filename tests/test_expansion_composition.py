import pytest
from rephraser import Paraphraser
from rephraser.expansion_registry import LICENSES
from rephraser.remaining import LICENSES as OLD_LICENSES
from rephraser.lattice import Alt,Seq
from symbolnlp.rephraser_backend import _rejections


def combined_path(node,labels):
    bits={label:1<<i for i,label in enumerate(labels)};memo={}
    def visit(x):
        if x in memo:return memo[x]
        if isinstance(x,Alt):
            paths={};offset=0
            for child,label,_ in x.opts:
                for mask,k in visit(child).items():paths.setdefault(mask|bits.get(label,0),offset+k)
                offset+=child.count
        elif isinstance(x,Seq):
            paths={0:0}
            for child in x.kids:
                new={}
                for a,k in paths.items():
                    for c,j in visit(child).items():new.setdefault(a|c,k*child.count+j)
                paths=new
        else:paths={0:0}
        memo[x]=paths;return paths
    return visit(node).get((1<<len(labels))-1)

@pytest.fixture(scope='module')
def para():return Paraphraser(information_requests=True,assumptions=set(LICENSES.values())|set(OLD_LICENSES.values()))

@pytest.mark.parametrize('source,labels',[
('What was the policy of containment, and how did it shape U.S. foreign policy during the Cold War?',{'question_splitting','policy_compound','country_alias'}),
("What happens to an atom's atomic number and mass number when it undergoes alpha decay?",{'event_effect_question','shared_possessive'}),
('What does the green light at the dock symbolize?',{'symbolic_meaning','located_light'}),
("In Shakespeare's Macbeth, how does ambition lead to the title character's downfall?",{'author_work','causal_bring_about','title_character'}),
('Paint the same still life three times: once in warm colors, once in cool colors and once in shades of gray.',{'cardinal_rendering','palette_medium','gray_tones'}),
])
def test_compatible_rules_survive_inside_restructured_slots(para,source,labels):
    r=para.analyze(source)
    path=combined_path(r.lattice,{'addition:'+x for x in labels})
    assert path is not None
    candidate=r.get(path)
    assert not _rejections(source,candidate.text),(candidate.text,_rejections(source,candidate.text))
    assert all('addition:'+x in candidate.operations for x in labels)

@pytest.mark.parametrize('labels',[
{'shared_possessive','possessor_distribution'},
{'shared_condition_questions','possessor_distribution'},
])
def test_incompatible_binding_rewrites_are_not_stacked(para,labels):
    r=para.analyze("What happens to an atom's atomic number and mass number when it undergoes alpha decay?")
    assert combined_path(r.lattice,{'addition:'+x for x in labels}) is None


def test_question_slot_does_not_receive_a_directive(para):
    r=para.analyze('What was the policy of containment, and how did it shape foreign policy?')
    assert combined_path(r.lattice,{'addition:question_splitting','addition:copular_embedding'}) is None


def test_quantity_audit_accepts_value_preserving_cardinal_spelling_only():
    assert not _rejections('Paint it three times.','Paint it 3 times.')
    assert not _rejections('Paint it 3 times.','Paint it three times.')
    assert 'numeric_tokens_changed' in _rejections('Paint it three times.','Paint it 4 times.')
    assert 'numeric_tokens_changed' in _rejections('Identifier 0012.','Identifier 12.')


def test_bad_legacy_senses_and_pos_are_not_reintroduced(para):
    r=para.analyze('What grievances against British rule led the colonies to declare independence?')
    assert not any('regulation' in x.text for x in r.sample(100,seed=0))
    r=para.analyze('Plant bean seeds and measure their growth.')
    assert not any('expansion' in x.text for x in r.sample(100,seed=0))
    r=para.analyze('How did the printing press help ideas spread?')
    assert not any('assistance' in x.text for x in r.sample(100,seed=0))


def test_embedded_selection_does_not_turn_into_a_relative(para):
    r=para.analyze('How does DNA determine which proteins a cell makes?')
    assert not any('determine that proteins' in x.text for x in r.sample(100,seed=0))


def test_poster_relative_attachment_requires_resolution():
    from rephraser.builder import Builder
    from rephraser.additions import edits
    source='Design a poster for a real or imagined event that combines hand lettering with an original illustration.'
    p=Paraphraser(assumptions=['event_classification'])
    d=p.nlp(source);b=Builder(d,p.lexicon,p.config)
    assert not any(e.rule=='event_adjective_relative' for s in d.sents for e in edits(b,s))
    p=Paraphraser(assumptions=['event_classification','poster_relative_attachment'])
    r=p.analyze(source)
    path=combined_path(r.lattice,{'addition:event_adjective_relative'})
    assert path is not None
    assert r.get(path).text.startswith('For an event that is real or imagined, design a poster that combines')


def test_measurement_plural_is_not_inserted_for_a_single_unquantified_event():
    from rephraser.builder import Builder
    from rephraser.additions import edits
    p=Paraphraser();d=p.nlp('Measure its growth once.');b=Builder(d,p.lexicon,p.config)
    assert not any(e.rule=='measurement_light' for s in d.sents for e in edits(b,s))


def test_unresolved_why_ellipsis_is_not_misparsed_as_a_copular_subject(para):
    from rephraser.builder import Builder
    from rephraser.additions import edits
    source='When a ball is thrown straight up, what is its acceleration at the top of its path, and why?'
    d=para.nlp(source);b=Builder(d,para.lexicon,para.config)
    assert not any(e.rule=='copular_embedding' for s in d.sents for e in edits(b,s))
    r=para.analyze(source)
    assert combined_path(r.lattice,{'addition:why_ellipsis','addition:trajectory'}) is not None


def test_intransitive_phrasal_synonyms_do_not_acquire_invalid_passive_arguments(para):
    r=para.analyze("Why weren't they caused by the distance?")
    assert not any('led to by' in x.text or 'resulted in by' in x.text for x in r.sample(100,seed=0))


def test_political_rise_does_not_become_numeric_increase(para):
    for source in ['How did Napoleon rise to power?',"The rise of Stalin changed society.","Stalin's rise changed society."]:
        r=para.analyze(source)
        assert not any('increase' in x.text for x in r.sample(100,seed=0))


def test_operation_witness_search_does_not_enumerate_a_huge_lattice():
    from rephraser.lattice import Alt,Seq,lit,decode,find_operations_path
    node=Seq([Alt([(lit('old'),None,0),(lit('new'),f'change{i}',.1)]) for i in range(100)])
    path=find_operations_path(node,{'change0','change99'})
    assert path is not None
    assert set(decode(node,path)[1])=={'change0','change99'}
    assert find_operations_path(node,{'unknown'}) is None
    with pytest.raises(ValueError):find_operations_path(node,{str(i) for i in range(9)})


def test_operation_witness_does_not_combine_competing_branches():
    from rephraser.lattice import Alt,lit,find_operations_path
    node=Alt([(lit('original'),None,0),(lit('first'),'first',.1),(lit('second'),'second',.1)])
    assert find_operations_path(node,{'first','second'}) is None


def test_numeric_rise_still_has_a_valid_increase_alternative(para):
    r=para.analyze('The prices rose sharply.')
    assert any('increased' in x.text for x in r.sample(100,seed=0))


def test_versus_title_is_not_automatically_a_legal_case(para):
    from rephraser.builder import Builder
    from rephraser.additions import edits
    d=para.nlp('The story was set in Spy v. Spy.');b=Builder(d,para.lexicon,para.config)
    assert not any(e.rule=='legal_case_relation' for s in d.sents for e in edits(b,s))


@pytest.mark.parametrize('source,not_verb',[
    ('How did the stone bridge change?','bridge'),
    ('How did the use of symbols change?','use'),
])
def test_nominal_material_inside_a_subject_is_not_recovered_as_the_main_verb(para,source,not_verb):
    from rephraser.query_frames import frames
    d=para.nlp(source)
    assert not any(d[q.verb].lower_==not_verb for s in d.sents for q in frames(s) if q.verb is not None)
