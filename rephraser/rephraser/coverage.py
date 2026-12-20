"""One-to-one accounting for the user's sixty named construction families."""
from .additions import RULES
from .remaining import FAMILIES,LICENSES,LEXICAL

PREVIOUS = {
'density_comparative':'Analytic comparative formation',
'appearance_predicate':'Appearance-verb substitution',
'strength_threshold':'Complementary degree construction',
'difference_question':'Difference-noun to verb',
'example_including':'Example-introducer substitution',
'musical_bridge':'Figurative light-verb construction',
'institutional_young':'Historical-state description',
'explanation_request':'Instructional question conversion',
'intellectual_views':'Intellectual-topic construction',
'material_instruction':'Material-construction restructuring',
'shared_possessive':'Possessive construction',
'alliance_system':'Relational noun-compound formation',
'resultative_transform':'Resultative construction substitution',
'role_question':'Role-question nominalization',
'symbolic_stand_for':'Sense-specific phrasal substitution',
}
assert set(PREVIOUS)==set(RULES)
assert len(PREVIOUS)==15 and len(FAMILIES)==45
assert not set(PREVIOUS)&set(FAMILIES)


def inventory():
    return [dict(id=key,name=name,status='implemented_bounded',
                 phase='previous_15' if key in PREVIOUS else 'additional_45',
                 required_assumption=LICENSES.get(key),
                 requires_information_requests=key=='explanation_request')
            for key,name in sorted({**PREVIOUS,**FAMILIES}.items(),key=lambda item:item[1])]
