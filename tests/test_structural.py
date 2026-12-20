import unittest
from dataclasses import replace
from symbolnlp.structural import rewrite, analyze_clause
from symbolnlp.structural.engine import _render


class StructuralTests(unittest.TestCase):
    def test_voice_and_case(self):
        for source, expected in [
            ('Tape will cover the sharp metal edges.','The sharp metal edges will be covered by tape.'),
            ('The cat was chased by a dog.','A dog chased the cat.'),
            ('She follows him.','He is followed by her.'),
            ('Dogs chase cats.','Cats are chased by dogs.'),
            ('The dog chased the cat!','The cat was chased by the dog!')]:
            self.assertEqual(rewrite(source).text,expected)

    def test_feature_roundtrip(self):
        for source in ['She has followed him.','She was following him.',
                       'She will have followed him.','The dog does not chase the cat.',
                       'She can follow him.','She had followed him.']:
            r=rewrite(source)
            self.assertNotEqual(r.text,source)
            self.assertEqual({a.event for a in analyze_clause(source)}, {a.event for a in analyze_clause(r.text)})

    def test_dative_construction(self):
        self.assertEqual(rewrite('Tom gave a book to Mary.').text,'Tom gave Mary a book.')
        self.assertEqual(rewrite('Tom gave Mary a book.').text,'Tom gave a book to Mary.')
        # Prepositional attachment is not silently interpreted as a recipient.
        self.assertEqual(rewrite('Tom gave a book to the roof.').text,'Tom gave a book to the roof.')

    def test_lexical_rule_and_guards(self):
        r=rewrite('We help them.',seed=0)
        choices={c['text'] for c in r.report['segments'][0]['candidates']}
        self.assertIn('We assist them.',choices)
        r=rewrite('The dog helps the cat.')
        self.assertFalse(any('assist' in c['text'] for c in r.report['segments'][0]['candidates']))
        for s in ['A dog does not chase a cat.','A dog may chase a cat.',
                  'She has been following him.']:
            self.assertEqual(rewrite(s).text,s)

    def test_source_preservation_and_spans(self):
        source='  Kids love to ride roller coasters.\n\n  The dog chased the cat.  '
        result=rewrite(source)
        self.assertEqual(result.text,'  Kids love to ride roller coasters.\n\n  The cat was chased by the dog.  ')
        seg=result.report['segments'][1]
        a,b=seg['span']
        self.assertEqual(source[a:b],'The dog chased the cat.')
        for phrase in seg['syntax'][0]['phrases'].values():
            if phrase:
                a,b=phrase['span']
                self.assertEqual(source[a:b],phrase['surface'])

    def test_unsupported_never_disappears(self):
        for s in ['', '!!!', 'It costs $2.50.', 'Every dog chases some cat.',
                  'The dog chased the cat in the car.', 'What is the weather like?',
                  'The order was placed too late for delivery to arrive on Sunday.']:
            self.assertEqual(rewrite(s).text,s)

    def test_semantic_features_detect_distinct_claims(self):
        original=analyze_clause('The dog chased the cat.')[0].event
        for text in ['The cat chased the dog.','The dog chases the cat.',
                     'The dog did not chase the cat.','The dog had chased the cat.']:
            self.assertNotEqual(analyze_clause(text)[0].event,original)
