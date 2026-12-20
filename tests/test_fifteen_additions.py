import pytest
from rephraser import Paraphraser
from rephraser.additions import RULES, edits
from rephraser.builder import Builder

CASES=[
('role_question','What role does sleep play in learning?','What is the role of sleep in learning?','What role might sleep play in learning?'),
('appearance_predicate','The leaves look green.','The leaves appear green.','Look at the green leaves.'),
('density_comparative','These solids are denser.','These solids are more dense.','These solids are dense.'),
('difference_question','What is the difference between a cat and a dog?','How do a cat and a dog differ?','What is the difference between a cat or a dog?'),
('shared_possessive',"What happens to an atom's atomic number and mass number?",'What happens to the atomic number and mass number of an atom?',"Tom's mother and John's father arrived."),
('strength_threshold','The system is too weak to govern.','The system is not strong enough to govern.','The system is not too weak to govern.'),
('institutional_young','The young republic prospered.','The republic in its early years prospered.','The young child prospered.'),
('example_including','Artists such as Monet painted.','Artists including Monet painted.','It was such a day as we remembered.'),
('intellectual_views','They challenged earlier views of the universe.','They challenged earlier views about the universe.','They admired clear views of the garden.'),
('alliance_system','The system of alliances failed.','The alliance system failed.','The system of pipes failed.'),
('resultative_transform','They turned a conflict into a war.','They transformed a conflict into a war.','Turn the car into the driveway.'),
('symbolic_stand_for','What does the flag symbolize?','What does the flag stand for?','They discussed the word "symbolize".'),
('musical_bridge',"How did Beethoven's music bridge the Classical and Romantic periods?","How did Beethoven's music form a bridge between the Classical and Romantic periods?",'They bridged the river.'),
('material_instruction','Sculpt a small animal from clay.','Use clay to sculpt a small animal.','Sculpt a small animal without clay.'),
('explanation_request','How did the board reject the proposal?','Explain how the board rejected the proposal.','Why did the board not reject the proposal?'),
]

@pytest.fixture(scope='module')
def para():return Paraphraser(information_requests=True)

@pytest.mark.parametrize('rule,source,expected,negative',CASES)
def test_positive_integrated_lattice(para,rule,source,expected,negative):
    result=para.analyze(source)
    assert result.get(0).text==source
    found=[p for p in result.iter_all(limit=20000) if 'addition:'+rule in p.operations]
    assert expected in {p.text for p in found},(rule,[(p.text,p.operations) for p in found][:8])

@pytest.mark.parametrize('rule,source,expected,negative',CASES)
def test_negative_and_disabled_guards(para,rule,source,expected,negative):
    doc=para.nlp(negative)
    builder=Builder(doc,para.lexicon,para.config)
    assert not any(e.rule==rule for sent in doc.sents for e in edits(builder,sent))
    old=para.config.disabled
    try:
        para.config.disabled=frozenset({rule})
        doc=para.nlp(source)
        builder=Builder(doc,para.lexicon,para.config)
        assert not any(e.rule==rule for sent in doc.sents for e in edits(builder,sent))
    finally:para.config.disabled=old


def test_exactly_fifteen_rules_and_explicit_request_license():
    assert len(RULES)==15
    assert set(RULES)=={r for r,*_ in CASES}
    p=Paraphraser()
    doc=p.nlp('How did the board reject the proposal?')
    b=Builder(doc,p.lexicon,p.config)
    assert not any(e.rule=='explanation_request' for sent in doc.sents for e in edits(b,sent))


def test_nonoverlapping_new_rules_compose(para):
    r=para.analyze('What role does sleep play in learning, and why do leaves look green?')
    found=[p for p in r.iter_all(limit=20000) if {'addition:role_question','addition:appearance_predicate'}<=set(p.operations)]
    assert found
