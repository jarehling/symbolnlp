import unittest
from symbolnlp import alter_lexical, alter_syntax, lexical_candidates


class MutationTests(unittest.TestCase):
    def test_all_syntax_operations(self):
        cases = [('negation','insert','Dogs do not chase cats.'),
                 ('number','singular','A dog chases cats.'),
                 ('tense','past','Dogs chased cats.'),
                 ('voice','passive','Cats are chased by dogs.'),
                 ('person','we','We chase cats.'),
                 ('order','swap_roles','Cats chase dogs.')]
        for op, value, expected in cases:
            with self.subTest(op=op):
                self.assertEqual(alter_syntax('Dogs chase cats.', operation=op, value=value).text, expected)

    def test_negation_remove_and_question_agreement(self):
        self.assertEqual(alter_syntax('Dogs do not chase cats.',operation='negation',value='remove').text,'Dogs chase cats.')
        self.assertEqual(alter_syntax('Does the dog chase cats?',operation='person',value='we').text,'Do we chase cats?')

    def test_order_and_voice_scope(self):
        text='The cat was chased by a dog. Dogs help cats.'
        r=alter_syntax(text,operation='tense',value='future',sentence=1)
        self.assertEqual(r.text,'The cat was chased by a dog. Dogs will help cats.')
        r=alter_syntax(text,operation='order',permutation=[1,0])
        self.assertEqual(r.text,'Dogs help cats. The cat was chased by a dog.')

    def test_fail_closed(self):
        for kwargs in [dict(operation='voice',value='passive'),dict(operation='number',value='plural')]:
            self.assertEqual(alter_syntax('Rice was cooked in the steamer.',**kwargs).status,'unsupported')
        self.assertEqual(alter_syntax('Kids love to ride roller coasters.',operation='negation').status,'unsupported')
        self.assertEqual(alter_syntax('Dogs chase cats.',operation='order',permutation=[0,0]).status,'unsupported')

    def test_wordnet_relations_and_ambiguity(self):
        c=lexical_candidates('hot','antonym',pos='a')[0]
        r=alter_lexical('Is it hot?',target='hot',relation='antonym',sense_id=c['source_sense'],pos='a')
        self.assertEqual(r.text,'Is it cold?')
        self.assertEqual(alter_lexical('hot',target='hot',relation='antonym').status,'ambiguous')
        self.assertTrue(lexical_candidates('dog','sibling',pos='n'))
        self.assertTrue(lexical_candidates('help','synonym',pos='v'))

    def test_span_selection_and_inflection(self):
        candidates=lexical_candidates('help','synonym',pos='v')
        c=next(c for c in candidates if c['lemma']=='assist')
        r=alter_lexical('Dogs helped cats.',target='helped',relation='synonym',pos='v',tag='VBD',sense_id=c['source_sense'],replacement='assist')
        self.assertEqual(r.text,'Dogs assisted cats.')
        self.assertEqual(alter_lexical('hot hot',target='hot',relation='antonym').status,'ambiguous')
        r=alter_lexical('HOT hot',target='hot',relation='antonym',occurrence=0,sense_id='oewn-hot__3.00.01..',pos='a')
        self.assertEqual(r.text,'COLD hot')
