import unittest
from unittest.mock import patch
from types import SimpleNamespace
from symbolnlp.rephraser_backend import rephrase


class AdapterTests(unittest.TestCase):
    def fake(self, texts):
        result=SimpleNamespace(doc=[1],count=9,get=lambda k:SimpleNamespace(text='Original.',operations=[],cost=0,score=0),
                               best=lambda *args,**kwargs:[SimpleNamespace(text=t,operations=['voice'],cost=.1,score=.2) for t in texts])
        return SimpleNamespace(analyze=lambda text:result,nlp=SimpleNamespace(meta={'version':'test'}))

    def test_adapts_distinct_candidates_without_inventing_confidence(self):
        with patch('symbolnlp.rephraser_backend._engine',return_value=self.fake(['Changed.','Changed.','Original.'])),patch('symbolnlp.rephraser_backend.import_module',return_value=SimpleNamespace(__version__='test')):
            r=rephrase('Original.',seed=2,selection='ranked')
        self.assertEqual(r.text,'Changed.')
        self.assertEqual(len(r.report['candidates']),1)
        self.assertEqual(r.report['variability']['nonidentity_lattice_paths'],9)
        self.assertIsNone(r.report['meaning']['similarity'])
        self.assertFalse(r.report['meaning']['independently_verified'])

    def test_no_candidate_preserves_raw_input(self):
        with patch('symbolnlp.rephraser_backend._engine',return_value=self.fake([])),patch('symbolnlp.rephraser_backend.import_module',return_value=SimpleNamespace(__version__='test')):
            r=rephrase('Original.  ',selection='random')
        self.assertEqual(r.text,'Original.  ')
        self.assertEqual(r.report['status'],'unchanged')
        self.assertFalse(r.report['identity']['matches_original'])

    def test_invalid_arguments(self):
        for kw in [dict(candidates=0),dict(pool=0),dict(style='unknown'),dict(seed='bad'),dict(max_attempts=0),dict(max_attempts=True),dict(selection='invalid')]:
            with self.assertRaises(ValueError):rephrase('Original.',**kw)

    def test_rejects_changes_to_quoted_instructions(self):
        from symbolnlp.rephraser_backend import _rejections
        self.assertIn('quoted_text_changed',_rejections('Say "do not".', 'Say "do not the".'))
        self.assertIn('identifiers_changed',_rejections('Account_123 has a file.','Account_124 has a file.'))
        self.assertIn('numeric_tokens_changed',_rejections('Write 4 examples.','Write 3 examples.'))
        self.assertEqual(_rejections('Say "no" and write 4 examples.','Write 4 examples and say "no".'),[])

    def test_rejects_selected_relative_defects(self):
        from symbolnlp.rephraser_backend import _rejections
        self.assertIn('duplicated_relative_pronoun',_rejections('A city from which they left.','A city which from which they left.'))
        self.assertIn('progressive_contain_from_stative_relative',_rejections('A box containing tools.','A box which is containing tools.'))
