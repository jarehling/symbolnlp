import pytest
from rephraser import Paraphraser
from rephraser.expansion_registry import NAMES,SUPPORT,LICENSES,PROPOSALS,EXTRA_LICENSES
from rephraser.remaining import LICENSES as OLD_LICENSES
from rephraser.additions import edits
from rephraser.builder import Builder
from rephraser.lattice import Alt,Seq

# One actual generated output per consolidated rewrite capability. Additional
# variants for shared reference and composition are covered below.
CASES=[
('bound_reference',"What happens to an atom's atomic number when it undergoes alpha decay?","What happens to an atom's atomic number when the atom undergoes alpha decay?"),
('possessor_distribution',"What happens to an atom's atomic number and mass number?","What happens to an atom's atomic number and that same atom's mass number?"),
('paired_correlative',"What happens to an atom's atomic number and mass number?","What happens to both an atom's atomic number and mass number?"),
('participant_event',"What happens to an atom's atomic number when it undergoes alpha decay?","What happens to an atom's atomic number when alpha decay occurs in the atom?"),
('base_order','How does the sequence of bases in DNA matter?','How does the order of bases in DNA matter?'),
('dna_sequence','How does the sequence of bases in DNA matter?','How does the DNA base sequence matter?'),
('embedded_selection_passive','How does DNA determine which proteins a cell makes?','How does DNA determine which proteins are made by a cell?'),
('protein_production','How does DNA determine which proteins a cell makes?','How does DNA determine which proteins a cell produces?'),
('selection_identity','How does DNA determine which proteins a cell makes?','How does DNA determine the identity of the proteins that a cell makes?'),
('vertical_direction','A ball was thrown straight up.','A ball was thrown vertically upward.'),
('trajectory','What is the acceleration of a ball at the top of its path?','What is the acceleration of a ball at the top of its trajectory?'),
('apex_location','What is the acceleration of a ball at the top of its path?','What is the acceleration of a ball at the highest point of its path?'),
('launch_scenario','When a ball is thrown straight up, what happens?','For a ball thrown straight up, what happens?'),
('why_ellipsis','When a ball is thrown straight up, what is its acceleration, and why?','When a ball is thrown straight up, what is its acceleration, and what explains that acceleration?'),
('political_governance','What grievances against British rule mattered?','What grievances against British governance mattered?'),
('motivational_prompt','The grievances led the colonies to declare independence.','The grievances prompted the colonies to declare independence.'),
('independence_declaration','The colonies declared independence.','The colonies made a declaration of independence.'),
('year_unit','They acted in 1776.','They acted in the year 1776.'),
('wh_subject_identification','What grievances against British rule led the colonies to declare independence?','What were the grievances against British rule that led the colonies to declare independence?'),
('significance_nominal','The proclamation was significant.','The proclamation was of significance.'),
('declare_copula','Which people did it declare free?','Which people did it declare to be free?'),
('wh_np_passive','Which enslaved people did it actually declare free?','Which enslaved people were actually declared free by it?'),
('wh_np_splitting','Why was the proclamation significant, and which people did it declare free?','Why was the proclamation significant? Which people did it declare free?'),
('driving_factors','What factors drove the industrialization of the country?','What were the driving factors behind the industrialization of the country?'),
('process_head','The rapid industrialization continued.','The rapid process of industrialization continued.'),
('causal_factor_passive','What factors drove the industrialization of the country?','By what factors was the industrialization of the country driven?'),
('late_period','It mattered in the late 1800s.','It mattered in the latter part of the 1800s.'),
('complex_temporal_fronting','What happened in the late 1800s?','In the late 1800s, what happened?'),
('institutional_possessive',"How did the Supreme Court's decision matter?",'How did the decision of the Supreme Court matter?'),
('event_year_modifier','The French Revolution of 1789 mattered.','The 1789 French Revolution mattered.'),
('legal_case_relation','The decision in Brown v. Board of Education mattered.','The decision in the case of Brown v. Board of Education mattered.'),
('resolved_court_alias','The Supreme Court decided.','The U.S. Supreme Court decided.'),
('policy_compound','What was the policy of containment?','What was the containment policy?'),
('copular_embedding','What was the policy of containment?','Explain what the policy of containment was.'),
('figurative_shape','How did it shape foreign policy?','How did it give shape to foreign policy?'),
('named_period','It mattered during the Cold War.','It mattered in the Cold War period.'),
('named_event_century','The Black Death of the 14th century mattered.','The 14th-century Black Death mattered.'),
('economy_reference','They studied European society and its economy.','They studied European society and the economy of that society.'),
('coordinated_passive','How did the event reshape society and its economy?','How were society and its economy reshaped by the event?'),
('importance_degree','What were the main causes?','What were the most important causes?'),
('chief_cause','What were the main causes of the revolution?','What chiefly caused the revolution?'),
('causal_existential','What were the main causes of the revolution?','What main causes were there for the revolution?'),
('barrier_fall','The Berlin Wall fell.','The Berlin Wall came down.'),
('collapse_significance','What did its collapse mean for the Soviet bloc?','What was the significance of its collapse for the Soviet bloc?'),
('causal_bring_about','Ambition leads to downfall.','Ambition brings about downfall.'),
('title_character',"It caused the title character's downfall.","It caused the downfall of the character named in the title."),
('author_work',"In Shakespeare's Macbeth, ambition matters.",'In Macbeth by Shakespeare, ambition matters.'),
('scoped_literary_placement','How does Alice use irony in The Crucible?','How does Alice, in The Crucible, use irony?'),
('prefixed_embedding',"In Shakespeare's Macbeth, how does ambition lead to failure?","In Shakespeare's Macbeth, explain how ambition leads to failure."),
('located_light','The light at the dock mattered.','The light located at the dock mattered.'),
('endpoint_location',"The light at the end of Daisy's dock mattered.","The light where Daisy's dock ends mattered."),
('wh_patient_passive','What does the flag symbolize?','What is symbolized by the flag?'),
('symbolic_representation','What does the flag symbolize?','What does the flag represent symbolically?'),
('make_use_of','How does Alice use examples?','How does Alice make use of examples?'),
('commentary_means','How does Alice use a story to comment on politics?','How does Alice comment on politics using a story?'),
('purpose_fronting','How does Alice use a story to comment on politics?','To comment on politics, how does Alice use a story?'),
('commentary_nominal','She wanted to comment on politics.','She wanted to provide commentary on politics.'),
('event_place','The Salem witch trials mattered.','The witch trials in Salem mattered.'),
('modified_uniqueness','Draw at a single vanishing point.','Draw at one vanishing point.'),
('participial_distributive','Every receding line meets there.','Each receding line meets there.'),
('geometric_convergence','Draw in perspective, with lines meeting at a point.','Draw in perspective, with lines converging at a point.'),
('drawing_light','Draw a street.','Make a drawing of a street.'),
('disjunctive_article','Draw a street or hallway.','Draw a street or a hallway.'),
('hand_lettering','Use hand lettering.','Use lettering done by hand.'),
('combine_coordination','It combines lettering with illustration.','It combines lettering and illustration.'),
('event_adjective_relative','Design a poster for a real or imagined event.','Design a poster for an event that is real or imagined.'),
('design_light','Design a poster.','Create a design for a poster.'),
('poster_purpose','Design a poster for an event.','Design a poster intended for an event.'),
('cardinal_rendering','Paint it three times.','Paint it 3 times.'),
('palette_medium','Paint it in warm colors.','Paint it using warm colors.'),
('gray_tones','Paint it in shades of gray.','Paint it in gray tones.'),
('palette_ellipsis','Paint the same still life three times: once in warm colors, once in cool colors and once in shades of gray.','Paint the same still life three times: paint it once in warm colors, paint it once in cool colors and paint it once in shades of gray.'),
('palette_category','Paint it in warm colors.','Paint it in colors classified as warm.'),
('spatial_proximity','Choose a tree near your home.','Choose a tree close to your home.'),
('take_note','Choose a tree, noting any signs of life.','Choose a tree, taking note of any signs of life.'),
('sketch_means','Choose a tree and sketch its shape.','Choose a tree and depict its shape by sketching.'),
('imperative_splitting','Choose a tree and sketch its shape.','Choose a tree. Sketch its shape.'),
('tracking_light','Track the Moon every night.','Keep track of the Moon every night.'),
('night_frequency','Track the Moon every night.','Track the Moon on each night.'),
('coordinate_wh_expansion','Track the Moon, noting when and where in the sky you saw it.','Track the Moon, noting when you saw it and where in the sky you saw it.'),
('adjunct_instructions','Track the Moon, drawing its shape and noting when you saw it.','Track the Moon; while doing so, draw its shape and note when you saw it.'),
('container_partition','Plant bean seeds in two pots, one in sunlight and one in shade.','Plant bean seeds in two pots, one pot in sunlight and the other pot in shade.'),
('measurement_light','Plant bean seeds and measure their growth every few days.','Plant bean seeds and take measurements of their growth every few days.'),
('vague_interval','Measure it every few days.','Measure it at intervals of a few days.'),
('measurement_duration','Plant bean seeds and measure their growth every few days for three weeks.','Plant bean seeds. Over three weeks, measure their growth every few days.'),
]

@pytest.fixture(scope='module')
def para():return Paraphraser(information_requests=True,assumptions=set(LICENSES.values())|set(OLD_LICENSES.values())|EXTRA_LICENSES)


def path_for(node,label,memo=None):
    # Minimize unrelated operations, so a positive case tests its own rule even
    # when the target is also reachable inside a composed outer transformation.
    memo={}
    def visit(x):
        if x in memo:return memo[x]
        if isinstance(x,Alt):
            paths={};offset=0
            for child,name,_ in x.opts:
                for mask,(cost,k) in visit(child).items():
                    key=mask or name==label
                    candidate=(cost+int(bool(name)),offset+k)
                    if key not in paths or candidate<paths[key]:paths[key]=candidate
                offset+=child.count
        elif isinstance(x,Seq):
            paths={False:(0,0)}
            for child in x.kids:
                new={}
                for a,(ac,k) in paths.items():
                    for c,(cc,j) in visit(child).items():
                        key=a or c;candidate=(ac+cc,k*child.count+j)
                        if key not in new or candidate<new[key]:new[key]=candidate
                paths=new
        else:paths={False:(0,0)}
        memo[x]=paths;return paths
    found=visit(node).get(True)
    return found[1] if found else None


@pytest.mark.parametrize('rule,source,expected',CASES)
def test_each_consolidated_rewrite_generates_output(para,rule,source,expected):
    r=para.analyze(source)
    path=path_for(r.lattice,'addition:'+rule)
    assert path is not None,(rule,[(t.text,t.pos_,t.dep_) for t in r.doc])
    assert r.get(path).text==expected,(rule,r.get(path).text)


def test_every_proposal_has_an_implemented_capability():
    assert len(PROPOSALS)==21 and sum(map(len,PROPOSALS.values()))==105
    assert set(NAMES)-SUPPORT=={r for r,*_ in CASES}


@pytest.mark.parametrize('rule,source,expected',[c for c in CASES if c[0] in LICENSES])
def test_context_requirements_are_off_by_default(rule,source,expected):
    p=Paraphraser(information_requests=True);d=p.nlp(source);b=Builder(d,p.lexicon,p.config)
    assert not any(e.rule==rule for sent in d.sents for e in edits(b,sent))


@pytest.mark.parametrize('rule,source,expected',CASES)
def test_every_rule_is_disableable(para,rule,source,expected):
    old=para.config.disabled
    try:
        para.config.disabled=frozenset({rule})
        d=para.nlp(source);b=Builder(d,para.lexicon,para.config)
        assert not any(e.rule==rule for sent in d.sents for e in edits(b,sent))
    finally:para.config.disabled=old

@pytest.mark.parametrize('source,rule',[
('They walked a path through the park.','trajectory'),
('A ball lay beside the path through the park.','trajectory'),
('They studied a British rule for punctuation.','political_governance'),
('They led the people to the village.','motivational_prompt'),
('Draw a card from the deck.','drawing_light'),
('Draw a conclusion.','drawing_light'),
('There are shades of gray in ethics.','gray_tones'),
('The late 1800s were important.','late_period'),
('They chose a sequence of bases for military visits.','base_order'),
('He asked which recipes a chef makes.','embedded_selection_passive'),
])
def test_semantic_counterexamples(para,source,rule):
    d=para.nlp(source);b=Builder(d,para.lexicon,para.config)
    assert not any(e.rule==rule for s in d.sents for e in edits(b,s))

@pytest.fixture(scope='module')
def schoolwork_results(para):
    from pathlib import Path
    lines=(Path(__file__).parents[1]/'data/prompts_schoolwork.txt').read_text().splitlines()
    return {line:para.analyze(lines[line-1]) for line in PROPOSALS}

@pytest.mark.parametrize('line,position,capability',[(line,i+1,key) for line,ids in PROPOSALS.items() for i,key in enumerate(ids)])
def test_all_105_proposals_are_reachable_on_their_original_inputs(schoolwork_results,line,position,capability):
    from tests_expansion_support import support_assertion
    r=schoolwork_results[line]
    if capability in SUPPORT:
        support_assertion(r,line,capability)
    else:
        assert path_for(r.lattice,'addition:'+capability) is not None,(line,position,capability)
