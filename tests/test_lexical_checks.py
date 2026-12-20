import unittest
from unittest.mock import Mock
from symbolnlp import LexicalPolicy, RewriteContext, paraphrase


class LexicalChecksTests(unittest.TestCase):
    def test_source_first_and_reverse_same_sense(self):
        calls = []
        def wsd(text, hint):
            calls.append((text, hint))
            return 'test-inventory:assistance'
        policy = LexicalPolicy(wsd=wsd, collocation_score=lambda text: -1.0,
                               entailment=lambda a, b: True, require_external=True)
        result = paraphrase('Alice helps Bob.', lexical_policy=policy, seed=7)
        report = result.report['lexical_substitution']
        self.assertGreater(report['accepted'], 0)
        self.assertEqual(report['checks_run']['source_wsd'], report['checks_run']['reverse_wsd'])
        self.assertGreater(report['checks_run']['collocation'], 0)
        self.assertGreater(report['checks_run']['entailment'], 0)
        self.assertEqual(calls[0][0], 'Alice helps Bob.')
        self.assertTrue(all(r['external_synset'] == 'test-inventory:assistance' for r in report['records']))

    def test_reverse_sense_mismatch(self):
        def wsd(text, hint):
            return 'assistance' if 'help' in text.lower() else 'different-sense'
        result = paraphrase('Alice helps Bob.', lexical_policy=LexicalPolicy(wsd=wsd))
        self.assertEqual(result.report['variability']['distinct_renderings'], '2')
        self.assertGreater(result.report['lexical_substitution']['rejected'], 0)
        self.assertIn('help', result.text.lower())

    def test_collocation_and_entailment_fail_closed(self):
        for policy in [
            LexicalPolicy(collocation_score=lambda text: -1.0 if 'help' in text.lower() else -10.0),
            LexicalPolicy(entailment=lambda a, b: False),
            LexicalPolicy(require_external=True),
        ]:
            result = paraphrase('Alice helps Bob.', lexical_policy=policy)
            self.assertEqual(result.report['variability']['distinct_renderings'], '2')
            self.assertGreater(result.report['lexical_substitution']['rejected'], 0)
        result = paraphrase('Alice helps Bob.')
        self.assertEqual(result.report['lexical_substitution']['checks_run']['source_wsd'], 0)
        self.assertIsNone(result.report['lexical_substitution']['held_out_nli_failure_rate'])

    def test_failure_cases_from_suggestions(self):
        for source in ['Since Tuesday, we waited.', 'You may leave.',
                       'The great height is clear.', 'The outstanding debts are clear.',
                       'We find out about him.', 'Alice supports the roof.']:
            result = paraphrase(source)
            self.assertIsNone(result.text, source)
        cold = paraphrase('A cold helps Bob.')
        self.assertIsNotNone(cold.text)
        self.assertIn('cold', cold.text)
        self.assertNotIn('chilly', cold.text)
        quality = paraphrase('What are some outstanding novels?')
        self.assertEqual(quality.report['variability']['distinct_renderings'], '6')
        self.assertGreater(quality.report['lexical_substitution']['accepted'], 0)
        # Permission/possibility are never swapped into ability.
        result = paraphrase('She can swim.')
        self.assertEqual(result.report['variability']['distinct_renderings'], '1')

    def test_catalog_lexical_methods_are_gated(self):
        result = paraphrase('We found out the truth.', lexical_policy=LexicalPolicy(require_external=True))
        self.assertEqual(result.report['variability']['distinct_renderings'], '1')
        self.assertGreater(result.report['lexical_substitution']['rejected'], 0)
        context = RewriteContext({'ability_modal_reading'})
        result = paraphrase('She can swim.', context=context, lexical_policy=LexicalPolicy(wsd=lambda text, hint: None))
        self.assertEqual(result.report['variability']['distinct_renderings'], '1')
        result = paraphrase('She can swim.', context=context)
        self.assertEqual(result.report['variability']['distinct_renderings'], '2')

    def test_invalid_policy(self):
        for fields in [dict(max_collocation_drop=-1), dict(wsd='not a function'), dict(require_external=1)]:
            with self.assertRaises(ValueError):
                LexicalPolicy(**fields)


if __name__ == '__main__':
    unittest.main()
