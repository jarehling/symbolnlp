"""Construction reachability, lexical frames, and the eight observed defects."""
import pytest
from rephraser import Paraphraser
from rephraser.cooperative import RULES,LEXICAL,edits
from rephraser.builder import Builder
from rephraser.lattice import find_operations_path
from symbolnlp.rephraser_backend import _rejections

CASES=[
('locative_find','On which planet does one find Ishtar Terra?','On which planet is Ishtar Terra found?'),
('locative_find','In which continent does one find the Hongcheon River?','In which continent is the Hongcheon River found?'),
('nearest_approach','Which planet comes closest to Earth?','Which planet comes nearest to Earth?'),
('thermal_superlative','Which planet has the hottest surface temperatures?','Which planet has the highest surface temperatures?'),
('conditional_location',"If a traveler arrived, what would be that traveler's location?",'If a traveler arrived, where would that traveler be?'),
('copular_location','In which continent is the city Pokhara?','Which continent is the city Pokhara in?'),
('border_relation','Which continent shares a long land border with Europe?','Which continent has a long land border with Europe?'),
('border_relation','Which continent shares a short land border with Africa?','Which continent has a short land border with Africa?'),
('historical_home','Which continent was once home to Mesopotamia?','On which continent was Mesopotamia once located?'),
('spatial_proximity','A pantry should be close to what other room?','A pantry should be near what other room?'),
('naming_request','Identify the phylum of octopuses.','Give the name of the phylum of octopuses.'),
('taxonomic_membership','Banana slugs belong to the phylum _.','Banana slugs are members of the phylum _.'),
('taxonomic_preposition','To which phylum do scallops belong?','Which phylum do scallops belong to?'),
('taxonomic_fronting','Barnacles and squid belong to which phylum?','Which phylum do barnacles and squid belong to?'),
('taxonomic_relative','Name the phylum to which cuttlefish belong.','Name the phylum that cuttlefish belong to.'),
('taxonomic_fronting','Quahogs belong to which phylum?','Which phylum do quahogs belong to?'),
('legal_attorney','Which former President was the defense lawyer in the Boston Massacre case?','Which former President was the defense attorney in the Boston Massacre case?'),
('country_alias','Who was the second President of the United States?','Who was the second President of the U.S.?'),
('embedded_request','Tell me which planet appears brightest in the night sky.','State which planet appears brightest in the night sky.'),
('locative_passive_fronting','A microwave oven and a blender are both found in which room?','In which room are a microwave oven and a blender both found?'),
# Independently worded positive examples: no keyword files are used by these tests.
('locative_find','In which country does one find the temples?','In which country are the temples found?'),
('naming_request','Identify the genus of roses.','Give the name of the genus of roses.'),
('taxonomic_membership','A tiger belongs to the family Felidae.','A tiger is a member of the family Felidae.'),
('taxonomic_fronting','A tiger belongs to which family?','Which family does a tiger belong to?'),
('taxonomic_preposition','To which genus did these plants belong?','Which genus did these plants belong to?'),
('copular_location','In which city are the offices?','Which city are the offices in?'),
]
@pytest.fixture(scope='module')
def p():return Paraphraser(information_requests=True)

@pytest.mark.parametrize('rule,source,expected',CASES)
def test_constructed_output(p,rule,source,expected):
 r=p.analyze(source);k=find_operations_path(r.lattice,{'addition:'+rule})
 assert k is not None,(rule,source)
 assert r.get(k).text==expected
 assert not _rejections(source,expected)

@pytest.mark.parametrize('rule,source,expected',CASES[:20])
def test_individual_disable(p,rule,source,expected):
 other=Paraphraser(information_requests=True,disabled=[rule]);d=other.nlp(source)
 b=Builder(d,other.lexicon,other.config)
 assert not any(e.rule==rule for s in d.sents for e in edits(b,s))

@pytest.mark.parametrize('rule,source',[
 ('locative_find','On which planet did a scientist find evidence?'),
 ('nearest_approach','Which solution comes closest to the truth?'),
 ('thermal_superlative','Which planet has the hottest fashion?'),
 ('border_relation','Which person shares a long story with Europe?'),
 ('historical_home','Which continent was once home to my friend?'),
 ('naming_request','Identify the suspect in this photograph.'),
 ('naming_request','Identify the cause of the problem.'),
 ('taxonomic_membership','These books belong to the school.'),
 ('taxonomic_fronting','These books belong to which person?'),
 ('taxonomic_relative','Name the person to whom those books belong.'),
 ('legal_attorney','What was the lawyer doing?'),
 ('country_alias','Who was president of the United States of Mexico?'),
 ('country_alias','Who joined the United States Steel Corporation?'),
 ('country_alias','Who was president of the United States Steel Corporation?'),
 ('taxonomic_membership','Dogs hardly belong to the phylum Chordata.'),
 ('locative_passive_fronting','A missing key was not found in which room?'),
])
def test_near_miss_is_not_licensed(p,rule,source):
 d=p.nlp(source);b=Builder(d,p.lexicon,p.config)
 assert not any(e.rule==rule for s in d.sents for e in edits(b,s))

FAULTS=[
 ('Tell me which planet appears brightest in the night sky.','that which'),
 ('Tell me which continent has shorelines on both the Arctic Ocean and Indian Ocean.','that which'),
 ('Say the name of the planet that is most similar to Earth in mass.','alike to'),
 ('People usually cook in the room called their _.','prepare in'),
 ('A microwave oven and a blender are both found in which room?','ovened'),
 ("Name the room in every house that starts with a 'k.'",'commences'),
 ('Suppose that a home has the oven and refrigerator in the same room. Indicate the term for that room.','Suggest'),
 ('Which phylum is known for creatures with squishy bodies; a body plan consisting of a head, a visceral mass containing essential organs, and a foot (tentacles); and, for some classes, a protective shell?','are consisting'),
]
@pytest.mark.parametrize('source,bad',FAULTS)
def test_observed_defect_absent_from_every_encoded_path(p,source,bad):
 r=p.analyze(source)
 assert r.count<5000
 for i in range(r.count+1):
  text=r.get(i).text
  assert bad.lower() not in text.lower(),text
  if "'k.'" in source:assert " 'k.'" in text,text


def test_positive_lexical_frames_still_work(p):
 assert any('prepare rice' in c.text.lower() for c in p.analyze('They cook rice.').iter_all())
 assert any('alike' in c.text.lower() for c in p.analyze('They are similar.').iter_all())
 assert any('commences' in c.text.lower() for c in p.analyze('The meeting starts.').iter_all())


def test_request_license_and_lexical_toggle():
 q=Paraphraser();d=q.nlp('Tell me which planet is brightest.');b=Builder(d,q.lexicon,q.config)
 assert not any(e.rule=='embedded_request' for s in d.sents for e in edits(b,s))
 q=Paraphraser(synonyms=False)
 for rule,source,_ in CASES:
  if rule not in LEXICAL:continue
  d=q.nlp(source);b=Builder(d,q.lexicon,q.config)
  assert not any(e.rule==rule for s in d.sents for e in edits(b,s))


def test_registry_accounts_for_all_new_families():
 assert set(RULES)=={r for r,_,_ in CASES}-{'country_alias','spatial_proximity'}
