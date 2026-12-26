"""Cross-domain positives and near misses, independent of benchmark line IDs."""
import pytest
from rephraser import Paraphraser
from rephraser.builder import Builder
from rephraser.general_directives import RULES,LICENSED,LEXICAL,edits
from rephraser.lattice import find_operations_path
from symbolnlp.rephraser_backend import _rejections

CASES=[
('directive_explanation','Explain why the switch is open.','Provide an explanation of why the switch is open.'),
('directive_description','Describe how to pack the equipment.','Provide a description of how to pack the equipment.'),
('directive_summary','Summarize the report.','Provide a summary of the report.'),
('directive_definition','Define entropy.','Give a definition of entropy.'),
('directive_listing','List the required tools.','Provide a list of the required tools.'),
('directive_translation','Translate this notice into French.','Provide a translation of this notice into French.'),
('directive_prediction','Predict whether the water will freeze.','Make a prediction about whether the water will freeze.'),
('directive_revision','Revise the abstract.','Make revisions to the abstract.'),
('directive_statement','State the assumptions.','Provide a statement of the assumptions.'),
('comparison_request','Compare the sample with the control.','Make a comparison between the sample and the control.'),
('comparison_request','Compare melting with freezing.','Make a comparison between melting and freezing.'),
('indirect_information_request','Would you describe the route?','Please describe the route.'),
('recipient_information','Tell the student where the samples are stored.','Let the student know where the samples are stored.'),
('recipient_inquiry','Ask Morgan whether the bus is late.','Inquire of Morgan whether the bus is late.'),
('recipient_demonstration','Show the assistant how to open the enclosure.','Demonstrate to the assistant how to open the enclosure.'),
('recipient_demonstration','Show the visitor where the exit is.','Point out to the visitor where the exit is.'),
('informational_provision','Give an explanation of the result.','Provide an explanation of the result.'),
('verification_directive','Check whether the gate is locked.','Verify whether the gate is locked.'),
('replacement_converse','Replace the broken switch with a new switch.','Substitute a new switch for the broken switch.'),
('technical_restart','Restart the workstation.','Reboot the workstation.'),
('data_ordering','Sort the rows by size.','Order the rows by size.'),
('quantitative_determination','Find the perimeter of the rectangle.','Determine the perimeter of the rectangle.'),
('equation_balancing','Balance the equation for this reaction.','Put the equation for this reaction into balanced form.'),
('text_composition','Write a letter to the editor.','Compose a letter to the editor.'),
('graph_drawing','Draw a graph of temperature against time.','Produce a graph of temperature against time.'),
('text_combination','Combine the following paragraphs.','Join the following paragraphs.'),
('redundancy_elimination','Remove the duplication in this paragraph.','Eliminate the duplication in this paragraph.'),
('evidence_identification','Identify the assumptions in the proof.','Point out the assumptions in the proof.'),
('negative_inclusion','Do not include addresses in the public summary.','Leave addresses out of the public summary.'),
('spatial_query','Where can we park the van?','At what location can we park the van?'),
('temporal_query','What time will the guests arrive?','At what time will the guests arrive?'),
('absence_predicate','Which details are missing from the reference?','Which details are absent from the reference?'),
('intransitive_change','Which settings changed?','Which settings became different?'),
('elliptical_time','Why then?','Why at that time?'),
('action_repetition','Repeat the calculation.','Do the calculation again.'),
('embedded_polar','Determine whether the motor runs.','Determine if the motor runs.'),
('embedded_polar','Check whether the machine can restart.','Check if the machine can restart.'),
('discernment_tell','Can you tell whether the fruit is ripe?','Can you determine whether the fruit is ripe?'),
('question_embedding','Which filter traps the dust?','Tell me which filter traps the dust.'),
('question_embedding','Which file should we open?','Tell me which file we should open.'),
('question_embedding','Where did they put the boxes?','Tell me where they put the boxes.'),
('question_embedding','Whose keys are these?','Tell me whose keys these are.'),
('question_embedding','What is the point of this exercise?','Tell me what the point of this exercise is.'),
('question_embedding','Who can explain the result?','Tell me who can explain the result.'),
('question_embedding','How many measurements need correction?','Tell me how many measurements need correction.'),
('question_embedding','For the editor: which draft is ready?','For the editor: tell me which draft is ready.'),
('question_embedding','To the coordinator, which team needs transport?','To the coordinator, tell me which team needs transport.'),
('feasibility_query','Is there a way to recover the draft?','Is it possible to recover the draft?'),
('symbolic_meaning','What does this term mean in the report?','What is the meaning of this term in the report?'),
('symbolic_meaning','What does this idiom mean?','What is the meaning of this idiom?'),
('question_embedding','Which systems are not ready?','Tell me which systems are not ready.'),
('manner_question','How might the diagram help?','In what way might the diagram help?'),
('interrogative_passive','What does this arrow represent?','What is represented by this arrow?'),
]
@pytest.fixture(scope='module')
def para():return Paraphraser(information_requests=True)

@pytest.mark.parametrize('rule,source,expected',CASES)
def test_reachable_construction(para,rule,source,expected):
 r=para.analyze(source);k=find_operations_path(r.lattice,{'addition:'+rule})
 assert k is not None,(rule,source)
 assert r.get(k).text==expected
 assert not _rejections(source,expected)

@pytest.mark.parametrize('rule,source,_',CASES)
def test_rule_can_be_disabled(rule,source,_):
 p=Paraphraser(information_requests=True,disabled=[rule]);d=p.nlp(source);b=Builder(d,p.lexicon,p.config)
 assert not any(e.rule==rule for s in d.sents for e in edits(b,s))

@pytest.mark.parametrize('rule,source',[
 ('indirect_information_request','Could you carry this box?'),
 ('directive_explanation','She explains the rules.'),
 ('directive_definition','Define prices rose yesterday.'),
 ('directive_explanation','Do not explain the answer.'),
 ('comparison_request','The measurements compare well with the prediction.'),
 ('verification_directive','Check on the patient.'),
 ('quantitative_determination','Find a quiet area near the lake.'),
 ('technical_restart','Restart the lesson.'),
 ('data_ordering','Sort the argument out.'),
 ('equation_balancing','Balance the tray.'),
 ('text_composition','Write the value to disk.'),
 ('informational_provision','Give the visitor a bicycle.'),
 ('informational_provision','Give form to the clay.'),
 ('recipient_inquiry','Ask the driver to wait.'),
 ('recipient_information','Tell the truth.'),
 ('recipient_demonstration','Show the diagram.'),
 ('recipient_demonstration','Show them what happened.'),
 ('replacement_converse','Do not replace the battery with a capacitor.'),
 ('text_combination','Combine the two chemicals.'),
 ('redundancy_elimination','Remove the lid.'),
 ('negative_inclusion','Do not include the formula.'),
 ('absence_predicate','Who is missing from class?'),
 ('intransitive_change','Who changed the settings?'),
 ('intransitive_change','Who changed?'),
 ('action_repetition','Repeat the password.'),
 ('embedded_polar','Check whether to leave.'),
 ('embedded_polar','Check whether or not the lock works.'),
 ('spatial_query','Where are you from?'),
 ('temporal_query','What time should she reserve?'),
 ('feasibility_query','Is there a way to the station?'),
 ('symbolic_meaning','What does the editor mean?'),
 ('symbolic_meaning','What does the author of the idiom mean?'),
 ('question_embedding','Where should we go, and why?'),
])
def test_near_miss(para,rule,source):
 d=para.nlp(source);b=Builder(d,para.lexicon,para.config)
 assert not any(e.rule==rule for s in d.sents for e in edits(b,s))


def test_licenses_and_synonym_switch():
 for rule,source,_ in CASES:
  if rule not in LICENSED|LEXICAL:continue
  p=Paraphraser(information_requests=False,synonyms=False);d=p.nlp(source);b=Builder(d,p.lexicon,p.config)
  assert not any(e.rule==rule for s in d.sents for e in edits(b,s))


def test_every_family_has_a_positive_fixture():
 assert set(RULES)=={r for r,_,_ in CASES}-{'manner_question','interrogative_passive','symbolic_meaning'}

@pytest.mark.parametrize('source,bad',[
 ('Show me how to fold the paper.','demonstrate me how'),
 ('Help us finish the task.','assist us finish'),
 ('Give an example of an adaptation that helps an animal survive in a desert.','assists an animal survive'),
 ('Why is a safety margin included in the specification?','specification is'),
 ('Why is a safety margin included in the specification?','margin which is included'),
 ('Why is genetic variation important in a population?','population is'),
 ('Draw a still life using only straight lines.','which is employing'),
 ('A book is resting on the table.','taking a rest'),
 ('Who approves access to the account?','accepts access'),
 ('Who maintains the roads?','routes'),
 ('Explain the price of the product.','cost of'),
 ('Two odd integers have an even sum.','unusual integers'),
 ('How many rows are empty?','how numerous'),
 ('Schedule the job without extra privileges.','position'),
 ('Describe life in this coastal town.','city'),
 ('I would like you to explain the delay.','like you providing'),
 ('State the conditions under which the rule applies.','which under which'),
])
def test_observed_legacy_defects_are_not_encoded(para,source,bad):
 r=para.analyze(source)
 assert r.count<10000
 assert all(bad.lower() not in r.get(i).text.lower() for i in range(r.count+1))


def test_generalization_does_not_require_benchmark_files():
 from rephraser import general_directives
 import inspect
 source=inspect.getsource(general_directives)
 assert 'prompts_codex' not in source and 'Path(' not in source
