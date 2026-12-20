import pytest
from rephraser import Paraphraser
from rephraser.builder import Builder
from rephraser.additions import edits
from rephraser.remaining import FAMILIES,LICENSES
from rephraser.coverage import inventory
from rephraser.lattice import Seq,Alt

CASES=[
('accompanying_condition','Draw a diagram, with every line meeting at one point.','Draw a diagram, ensuring that every line meets at one point.','Walk with a dog barking.'),
('art_production','Make a series of drawings.','Create a series of drawings.','Make the room tidy.'),
('pose_attachment','Make drawings of your hand in different poses.','Make drawings of your hand with your hand in different poses.','Photograph a model in different poses.'),
('conditional_fronting','What happens when water freezes?','When water freezes, what happens?','What happens when it freezes?'),
('contrastive_when','Why does ice float when solids are denser than liquids?','Why does ice float although solids are denser than liquids?','Ice melts when spring arrives.'),
('controlled_adjunct','Sculpt an animal, paying close attention to its texture.','Sculpt an animal, while paying close attention to its texture.','We talked while paying close attention.'),
('question_splitting','What is light, and why does it travel?','What is light? Why does it travel?','What is light or sound?'),
('date_modifier','The architecture of the 18th century changed.','The 18th-century architecture changed.','The end of the 18th century arrived.'),
('depiction_relation','Drawings of your hand are useful.','Drawings depicting your hand are useful.','Paintings of Monet sold.'),
('distinguishing_question','What is the difference between a cat and a dog?','What distinguishes a cat from a dog?','What distinguishes cats from dogs?'),
('distributive_each','Every student passed.','Each student passed.','Every other student passed.'),
('event_nominalization','Why did the bridge collapse in 1989?','What explains the collapse of the bridge in 1989?','Why did Alice leave?'),
('event_effect_question',"What happens to an atom's mass number when it undergoes alpha decay?","What effects, if any, does alpha decay have on an atom's mass number?",'What happens when an atom decays?'),
('existential_difference','What is the difference between a cat and a dog?','What difference is there between a cat and a dog?','What is a cat?'),
('expletive_question','Why were the rules weak?','Why was it that the rules were weak?','Why was it that the rules were weak?'),
('explicit_antecedent','What was the policy, and how did it work?','What was the policy, and how did the policy work?','What was a policy, and how did it work?'),
('explicit_possessive','They studied society and its economy.',"They studied society and that society's economy.",'They studied people and their economy.'),
('generic_plural','What is the difference between a cat and a dog?','What is the difference between cats and dogs?','What is the difference between Alice and Bob?'),
('question_order','What is light, and why do plants grow?','Why do plants grow? What is light?','What is the policy, and why does it matter?'),
('instruction_frame','Draw a tree.','Your task is to draw a tree.','The students draw a tree.'),
('interrogative_passive','How did the board reject the proposal?','How was the proposal rejected by the board?','How did Alice sleep?'),
('attention_reduction','She was paying close attention to the birds.','She was attending closely to the birds.','She drew close to the birds.'),
('literary_fronting','What does the light mean in Macbeth?','In Macbeth, what does the light mean?','They stored a wallet in a drawer.'),
('manner_question','How did the board reject the proposal?','In what way did the board reject the proposal?','How many proposals did they reject?'),
('means_construction','How does Alice use examples to explain grammar?','How does Alice explain grammar using examples?','How does Alice use examples that explain grammar?'),
('movement_membership','Impressionist painters experimented.','Painters of the Impressionist movement experimented.','Modern painters experimented.'),
('country_alias','U.S. foreign policy changed.','United States foreign policy changed.','Please help us.'),
('narrative_perspective',"The narrator's point of view matters.","The narrator's perspective matters.",'The point of view from the hill is clear.'),
('continuous_contact','Draw shapes without lifting your pencil from the paper.','Draw shapes while keeping your pencil on the paper.','Draw shapes without moving your chair.'),
('negative_fronting','Draw shapes without lifting your pencil from the paper.','Without lifting your pencil from the paper, draw shapes.','Draw shapes and paint figures without lifting your pencil.'),
('numerical_one','Use a single point.','Use one point.','Help a single parent.'),
('physical_state','Materials are denser as solids than as liquids.',('Materials are denser in solid form than as liquids.','Materials are denser as solids than in liquid form.'),'The worker acted as a guide.'),
('density_property','Solids are denser than liquids.','Solids have greater density than liquids.','Solids are dense.'),
('reason_question','Why did the bridge fall?','For what reason did the bridge fall?','I asked why the bridge fell.'),
('perspective_alias','Draw in one-point perspective.','Draw in single-point perspective.','Draw a single point.'),
('social_reshape','The plague reshaped society.','The plague transformed society.','The tool reshaped metal.'),
('shared_condition_questions',"What happens to an atom's atomic number and mass number when it undergoes alpha decay?","What happens to an atom's atomic number when it undergoes alpha decay? What happens to an atom's mass number when it undergoes alpha decay?","What happens to an atom's atomic number when it undergoes alpha decay?"),
('period_coordination','The Classical and Romantic periods differed.','The Classical period and the Romantic period differed.','The red and blue cars differed.'),
('causal_fronting','We waited because the road was closed.','Because the road was closed, we waited.','We waited because she asked.'),
('symbolic_meaning','What does the flag symbolize?','What is the symbolic meaning of the flag?','What does Alice mean?'),
('comparison_order','What is the difference between a cat and a dog?','What is the difference between a dog and a cat?','Which cat is larger than the dog?'),
('temporal_prior','They challenged earlier views.','They challenged prior views.','They arrived earlier.'),
('temporal_fronting','Why did the wall fall in 1989?','In 1989, why did the wall fall?','They stored it in a box.'),
('feature_order','Study its texture and proportions.','Study its proportions and texture.','Wash and dry the dishes.'),
('target_order','Compare atomic number and mass number.','Compare mass number and atomic number.','Compare speed and mass.'),
]

@pytest.fixture(scope='module')
def para():return Paraphraser(assumptions=set(LICENSES.values()))


def path_for(node,label):
    if isinstance(node,Alt):
        offset=0
        for child,name,_ in node.opts:
            if name==label:return offset
            path=path_for(child,label)
            if path is not None:return offset+path
            offset+=child.count
    elif isinstance(node,Seq):
        for i,child in enumerate(node.kids):
            path=path_for(child,label)
            if path is not None:
                for rest in node.kids[i+1:]:path*=rest.count
                return path
    return None


@pytest.mark.parametrize('rule,source,expected,negative',CASES)
def test_each_family_reaches_real_lattice_output(para,rule,source,expected,negative):
    r=para.analyze(source)
    path=path_for(r.lattice,'addition:'+rule)
    assert path is not None,(rule,[(t.text,t.pos_,t.dep_,t.head.text) for t in r.doc])
    candidate=r.get(path)
    assert candidate.text in (expected if isinstance(expected,tuple) else (expected,)),(rule,candidate.text)
    assert 'addition:'+rule in candidate.operations


@pytest.mark.parametrize('rule,source,expected,negative',CASES)
def test_each_family_negative_and_disable(para,rule,source,expected,negative):
    doc=para.nlp(negative);b=Builder(doc,para.lexicon,para.config)
    assert not any(e.rule==rule for s in doc.sents for e in edits(b,s)),rule
    old=para.config.disabled
    try:
        para.config.disabled=frozenset({rule})
        doc=para.nlp(source);b=Builder(doc,para.lexicon,para.config)
        assert not any(e.rule==rule for s in doc.sents for e in edits(b,s))
    finally:para.config.disabled=old


def test_complete_one_to_one_inventory():
    items=inventory()
    assert len(items)==len({x['name'] for x in items})==60
    assert len(FAMILIES)==len(CASES)==45
    assert set(FAMILIES)=={x[0] for x in CASES}
    assert sum(x['phase']=='previous_15' for x in items)==15
    assert sum(x['phase']=='additional_45' for x in items)==45


@pytest.mark.parametrize('rule,source,expected,negative',[c for c in CASES if c[0] in LICENSES])
def test_licenses_are_not_assumed(rule,source,expected,negative):
    p=Paraphraser();doc=p.nlp(source);b=Builder(doc,p.lexicon,p.config)
    assert not any(e.rule==rule for s in doc.sents for e in edits(b,s))

@pytest.mark.parametrize('source,rule',[
    ('Make the students create drawings.','art_production'),
    ('What is the difference between 5 and 3?','comparison_order'),
    ('What is the difference between 5 and 3?','distinguishing_question'),
    ('Who asked what it was and why it mattered?','question_splitting'),
    ('We read a book that failed because the road closed.','causal_fronting'),
    ('They met a teacher who worked in 1989.','temporal_fronting'),
    ('The art of the 18th century painter sold.','date_modifier'),
    ('How do you do?','manner_question'),
])
def test_scope_and_sense_counterexamples(para,source,rule):
    doc=para.nlp(source);b=Builder(doc,para.lexicon,para.config)
    assert not any(e.rule==rule for s in doc.sents for e in edits(b,s))


def test_passive_pronoun_case_and_agreement(para):
    r=para.analyze('How does Alice help me?')
    path=path_for(r.lattice,'addition:interrogative_passive')
    assert path is not None
    assert r.get(path).text=='How am I helped by Alice?'


def test_context_license_does_not_allow_editing_quoted_material(para):
    doc=para.nlp('Say "Use a single point."')
    b=Builder(doc,para.lexicon,para.config)
    assert not any(e.rule in FAMILIES for s in doc.sents for e in edits(b,s))


def test_unknown_licenses_are_rejected():
    with pytest.raises(ValueError):Paraphraser(assumptions=['made_up_license'])
    with pytest.raises(ValueError):Paraphraser(assumptions='generic_reference')
