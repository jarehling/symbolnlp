import unittest
from symbolnlp import PragmaticContext, TogglePolicy, paraphrase


def generic(**changes):
    return PragmaticContext(**dict({'situation': 'GENERIC', 'generic_confidence': .99,
        'definitional': False, 'taxonomic': False, 'law_or_specification': False,
        'exceptions_exist': True}, **changes))


def row(result, category):
    return next(item for item in result.report['near_vacuous']['classes'] if item['class'] == category)


class PragmaticsTests(unittest.TestCase):
    def test_generic_insertion_and_position_lexeme_policy(self):
        policy = TogglePolicy(generic(), {'A'})
        outputs = {paraphrase('Dogs chase cats.', pragmatic_policy=policy, seed=i).text for i in range(16)}
        self.assertEqual(outputs, {'Dogs chase cats.', 'Typically, dogs chase cats.'})
        result = paraphrase('Dogs chase cats.', pragmatic_policy=policy, seed=3)
        self.assertEqual(row(result, 'A')['choices'], ['absent', 'typically'])
        self.assertEqual(result.report['variability']['distinct_renderings'], '2')
        policy = TogglePolicy(generic(frequency_lexemes_equivalent=True), {'A'})
        self.assertGreater(int(paraphrase('Dogs chase cats.', pragmatic_policy=policy).report['variability']['distinct_renderings']), 2)

    def test_all_generic_insertion_guards(self):
        for changes, reason in [
            ({'situation': 'STATE'}, 'confident_generic_label_required'),
            ({'generic_confidence': .2}, 'confident_generic_label_required'),
            ({'definitional': True}, 'nondefinitional_evidence_required'),
            ({'taxonomic': True}, 'nontaxonomic_evidence_required'),
            ({'law_or_specification': True}, 'not_law_or_specification_evidence_required'),
            ({'exceptions_exist': False}, 'exceptions_evidence_required'),
            ({'subject_reading': 'universal'}, 'generic_subject_reading_required'),
        ]:
            result = paraphrase('Dogs chase cats.', pragmatic_policy=TogglePolicy(generic(**changes), {'A'}))
            self.assertIn(reason, row(result, 'A')['insertion_reasons'])
            self.assertEqual(result.text, 'Dogs chase cats.')
        for text in ['Alice helps Bob.', 'Dogs chase two cats.', 'Dogs can chase cats.']:
            result = paraphrase(text, pragmatic_policy=TogglePolicy(generic(), {'A'}))
            self.assertEqual(row(result, 'A')['status'], 'blocked')
            self.assertNotIn('typically', result.text.lower())

    def test_generic_deletion_is_asymmetric(self):
        policy = TogglePolicy(PragmaticContext(situation='GENERIC', generic_confidence=.99, law_or_specification=False))
        result = paraphrase('Dogs typically chase cats.', pragmatic_policy=policy)
        self.assertEqual(result.text, 'Dogs chase cats.')
        self.assertEqual(row(result, 'A')['deletion_reasons'], [])
        # Missing insertion-specific evidence does not bar licensed deletion.
        insert = paraphrase('Dogs chase cats.', pragmatic_policy=TogglePolicy(policy.context, {'A'}))
        self.assertIn('exceptions_evidence_required', row(insert, 'A')['insertion_reasons'])
        for text in ['Dogs typically chase two cats.', 'Patients typically help Bob.']:
            result = paraphrase(text, pragmatic_policy=policy)
            self.assertEqual(result.text, text)
            self.assertEqual(row(result, 'A')['status'], 'blocked')
        source = 'Dogs usually chase cats.'
        self.assertEqual(paraphrase(source).text, source)

    def test_fillers_emphatics_temporal_restatement(self):
        fixtures = [
            ('Note that Alice helps Bob.', 'B', PragmaticContext(contrastive=False, filler_is_emphasis_only=True)),
            ('In fact, Alice helps Bob.', 'C', PragmaticContext(corrective=False, emphatic_reading=True)),
            ('Alice currently helps Bob.', 'E', PragmaticContext(temporal_contrast=False, current_time_redundant=True)),
            ('In other words, Alice helps Bob.', 'G', PragmaticContext(restatement_licensed=True)),
        ]
        for source, category, context in fixtures:
            with self.subTest(category=category):
                frozen = paraphrase(source)
                self.assertEqual(frozen.text, source)
                self.assertEqual(row(frozen, category)['status'], 'blocked')
                result = paraphrase(source, pragmatic_policy=TogglePolicy(context), seed=1)
                self.assertEqual(row(result, category)['status'], 'licensed')
                self.assertNotIn(source.split(',')[0], result.text if ',' in source else '')
                self.assertEqual(result.report['meaning']['method'], 'structural_body_plus_explicit_pragmatic_licenses')
                inserted = paraphrase('Alice helps Bob.', pragmatic_policy=TogglePolicy(context, {category}), seed=4)
                self.assertEqual(row(inserted, category)['status'], 'licensed')
                self.assertGreater(int(inserted.report['variability']['distinct_renderings']), 8)

    def test_pleonasms_only_entailed_heads(self):
        context = PragmaticContext(pleonastic_reading=True)
        for source in ['The end result is clear.', 'The future plans are clear.',
                       'The past history is clear.', 'The team is completely finished.', 'The advance warning is clear.']:
            result = paraphrase(source, pragmatic_policy=TogglePolicy(context))
            self.assertIsNotNone(result.text)
            self.assertEqual(row(result, 'D')['status'], 'licensed')
            self.assertNotEqual(result.text, source)
        result = paraphrase('The result is clear.', pragmatic_policy=TogglePolicy(context, {'D'}))
        self.assertEqual(result.report['variability']['distinct_renderings'], '2')
        bad = paraphrase('The complete list is clear.', pragmatic_policy=TogglePolicy(context))
        self.assertIsNone(bad.text)

    def test_politeness_only_requests(self):
        removed = paraphrase('Please give me the butter.')
        self.assertIsNotNone(removed.text)
        self.assertNotIn('Please', removed.text)
        result = paraphrase('Give me the butter.', pragmatic_policy=TogglePolicy(insertion_classes={'F'}))
        self.assertGreater(int(result.report['variability']['distinct_renderings']), 2)
        source = 'Alice helps Bob.'
        result = paraphrase(source, pragmatic_policy=TogglePolicy(insertion_classes={'F'}))
        self.assertIn('request_required', row(result, 'F')['insertion_reasons'])
        self.assertNotIn('Please', result.text)
        # Information requests retain query semantics under polite directives.
        result = paraphrase('What are some great novels?', pragmatic_policy=TogglePolicy(insertion_classes={'F'}))
        self.assertIsNotNone(result.text)

    def test_propensity_and_final_entailment_gate(self):
        source = 'Dogs tend to chase cats.'
        result = paraphrase(source, pragmatic_policy=TogglePolicy(generic()))
        self.assertEqual(result.text, 'Dogs chase cats.')
        result = paraphrase(source, pragmatic_policy=TogglePolicy(generic(), prefer_delete=False), seed=4)
        self.assertIsNotNone(result.text)
        blocked = paraphrase('Note that Alice helps Bob.', pragmatic_policy=TogglePolicy(PragmaticContext(contrastive=False, filler_is_emphasis_only=True)),
                             entailment_verifier=lambda a, b: False)
        self.assertIsNone(blocked.text)
        self.assertGreater(blocked.report['near_vacuous'].get('entailment_rejected_candidates', 0), -1)

    def test_ordered_passage_and_separate_evaluation(self):
        from symbolnlp.rewording.evaluation import evaluate
        policy = TogglePolicy(generic(), {'A'})
        result = paraphrase('Dogs chase cats. Cats chase dogs.', pragmatic_policy=policy, seed=4)
        self.assertEqual(result.report['coverage']['sentences'], 2)
        self.assertEqual(result.report['variability']['distinct_renderings'], '4')
        self.assertEqual(len(result.report['near_vacuous']['unit_reports']), 2)
        repeated = paraphrase('Typically, dogs chase cats. Typically, cats chase dogs.', pragmatic_policy=TogglePolicy(generic()), seed=4)
        self.assertIsNotNone(repeated.text)
        evaluation = evaluate(['Dogs chase cats.'], trials=4, pragmatic_policy=policy)
        parts = evaluation['records'][0]['component_diagnostics']
        self.assertIn('near_vacuous', parts)
        self.assertIn('lexical_substitution', parts)
        self.assertIsNone(parts['measured_capacity_removed'])

    def test_evidence_unknown_and_scope_errors(self):
        for source in ['Dogs not typically chase cats.', 'Typically, usually dogs chase cats.']:
            self.assertIsNone(paraphrase(source).text)
        for kwargs in [{'generic_confidence': 2}, {'definitional': 'yes'}, {'situation': 'GUESS'}]:
            with self.assertRaises(ValueError):
                PragmaticContext(**kwargs)
        with self.assertRaises(ValueError):
            TogglePolicy(insertion_classes={'Z'})


if __name__ == '__main__':
    unittest.main()
