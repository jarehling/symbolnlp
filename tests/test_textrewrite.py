import unittest
from symbolnlp.textrewrite import rewrite, analyze


class LocalRewriteTests(unittest.TestCase):
    def assertOneOf(self,source,expected):
        self.assertIn(rewrite(source,seed=5).text,expected)

    def test_question_request_without_touching_slot(self):
        self.assertOneOf("What is Account_553's address?", ["Tell me Account_553's address.","Provide me with Account_553's address."])
        self.assertOneOf('What are the dates of the festival?', ['Tell me the dates of the festival.','Provide me with the dates of the festival.'])
        for s in ['What is a star?', 'What is good?', 'Who is the teacher?', 'If it rains, what is the date?', 'What was the address?']:
            self.assertEqual(rewrite(s).text,s)

    def test_information_frames(self):
        for s,out in [('Tell me the name of the author.','Provide me with the name of the author.'),
                      ('Please tell me your address.','Please provide me with your address.'),
                      ('Do not tell me the answer.','Do not provide me with the answer.'),
                      ('Provide me with the title.','Tell me the title.')]:
            self.assertEqual(rewrite(s).text,out)
        for s in ['Tell me a story.', 'Tell me that you understand.', 'Tell me about the book.', 'Tell me of a city.']:
            self.assertEqual(rewrite(s).text,s)

    def test_genre_selection_and_verb_position(self):
        self.assertEqual(rewrite('Write three songs about rivers.').text,'Compose three songs about rivers.')
        for s in ['Write the answer.', 'Write down the address.', 'We write letters.', 'Write to the teacher.']:
            self.assertEqual(rewrite(s).text,s)

    def test_local_syntax_without_full_sentence_parser(self):
        self.assertEqual(rewrite('In order to improve it, we need better tests.').text,'To improve it, we need better tests.')
        self.assertEqual(rewrite('She would be careful not to disturb the birds.').text,'She would take care not to disturb the birds.')
        self.assertEqual(rewrite('A device that can open the door is required.').text,'A device which can open the door is required.')
        for s in ['I know that she can swim.', 'The order to leave arrived.', 'She is careful not to disturb the birds.','A person that can open the door is required.']:
            self.assertEqual(rewrite(s).text,s)

    def test_opaque_literals_identifiers_numbers(self):
        for s in ['Say "Tell me your name." twice.', 'Use `tell me the name` as the example.',
                  '```\nTell me the name.\n```', 'Say "Write three songs.\nTell me the name."',
                  'Say "Tell me the name.', 'https://example.org/Tell-me-the-name']:
            self.assertEqual(rewrite(s).text,s)
        s='Tell me User_92\'s name and quote "do not write" 3 times.'
        r=rewrite(s)
        self.assertIn('User_92\'s',r.text)
        self.assertIn('"do not write" 3',r.text)
        self.assertTrue(r.report['verification']['protected_tokens_equal'])

    def test_edits_are_local_and_replayable(self):
        s='\tFor example, tell me the title.\n\nUnrecognized syntax: x=y!  '
        r=rewrite(s)
        cursor=0;chunks=[]
        for e in r.report['edits']:
            self.assertEqual(s[e['start']:e['end']],e['source'])
            chunks.extend([s[cursor:e['start']],e['replacement']]);cursor=e['end']
        chunks.append(s[cursor:])
        self.assertEqual(''.join(chunks),r.text)
        self.assertTrue(r.text.endswith('\n\nUnrecognized syntax: x=y!  '))
        self.assertEqual(rewrite('').text,'')

    def test_orthography_is_opt_in_and_separate(self):
        s='They will not return.'
        self.assertEqual(rewrite(s).text,s)
        r=rewrite(s,orthography=True)
        self.assertEqual(r.text,"They won't return.")
        self.assertEqual(r.report['variability']['substantive_sites'],0)
        self.assertEqual(rewrite('They do not return.',orthography=True).text,"They don't return.")
