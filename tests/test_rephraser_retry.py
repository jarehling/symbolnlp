import random
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from symbolnlp.rephraser_backend import _checked_candidates, _random_paths


def lattice(source, texts):
    values=[source]+texts
    return SimpleNamespace(count=len(texts),doc=[1],get=lambda k:SimpleNamespace(
        text=values[k],operations=['test_rule'] if k else [],cost=.1,score=0))


def run(result,source,**kwargs):
    defaults=dict(candidates=2,pool=3000,seed=0,selection='random',max_attempts=100,identity_ok=True)
    defaults.update(kwargs)
    return _checked_candidates(result,source,**defaults)


class RetryTests(unittest.TestCase):
    def test_first_failure_generates_a_second_candidate(self):
        source='Write 4 examples.'
        result=lattice(source,['Write 3 examples.','Compose 4 examples.'])
        with patch('symbolnlp.rephraser_backend._random_paths',return_value=iter([1,2])):
            accepted,rejected,attempts,report=run(result,source,candidates=1)
        self.assertEqual(accepted[0]['text'],'Compose 4 examples.')
        self.assertEqual(rejected[0]['reasons'],['numeric_tokens_changed'])
        self.assertEqual([a['status'] for a in attempts],['rejected','accepted'])
        self.assertEqual(report['attempted_paths'],2)
        self.assertEqual(report['stop_reason'],'requested_candidates_reached')

    def test_duplicate_texts_not_rechecked_or_returned(self):
        result=lattice('Original.',['Alpha.','Alpha.','Bravo.'])
        with patch('symbolnlp.rephraser_backend._random_paths',return_value=iter([1,2,3])):
            accepted,_,attempts,report=run(result,'Original.')
        self.assertEqual([a['text'] for a in accepted],['Alpha.','Bravo.'])
        self.assertEqual(report['duplicates_skipped'],1)
        self.assertEqual(report['distinct_texts_checked'],2)

    def test_path_exhaustion_returns_no_invalid_alternative(self):
        source='Say "exact words".'
        result=lattice(source,['Say "different words".','Repeat "other words".'])
        accepted,rejected,_,report=run(result,source)
        self.assertEqual(accepted,[])
        self.assertEqual(len(rejected),2)
        self.assertEqual(report['stop_reason'],'path_space_exhausted')

    def test_attempt_budget_includes_rejected_and_identity_outputs(self):
        source='Write 4 examples.'
        result=lattice(source,[source,'Write 3 examples.','Compose 4 examples.'])
        # Exercise the real sampler with a reproducible order.
        seed=next(s for s in range(100) if list(_random_paths(3,random.Random(s),2))==[1,2])
        accepted,_,attempts,report=run(result,source,max_attempts=2,seed=seed)
        self.assertEqual(accepted,[])
        self.assertEqual(len(attempts),2)
        self.assertEqual(report['identity_outputs_skipped'],1)
        self.assertEqual(report['stop_reason'],'attempt_budget_exhausted')

    def test_random_choices_and_reproducibility(self):
        result=lattice('Original.',['Alpha.','Bravo.','Charlie.'])
        self.assertEqual(run(result,'Original.',seed=19),run(result,'Original.',seed=19))
        outputs={run(result,'Original.',candidates=1,seed=s)[0][0]['text'] for s in range(30)}
        self.assertEqual(outputs,{'Alpha.','Bravo.','Charlie.'})
        with patch('symbolnlp.rephraser_backend.random.SystemRandom',return_value=random.Random(1)) as os_rng:
            run(result,'Original.',seed=None)
            os_rng.assert_called_once_with()

    def test_huge_lattices_sample_without_materializing_path_space(self):
        paths=list(_random_paths(10**80,random.Random(1),100))
        self.assertEqual(len(set(paths)),100)
        self.assertTrue(all(1<=p<=10**80 for p in paths))
        self.assertEqual(sorted(_random_paths(5,random.Random(2),100)),[1,2,3,4,5])

    def test_failed_identity_prevents_retrying_a_broken_analysis(self):
        result=lattice('Original.',['Alpha.'])
        accepted,_,attempts,report=run(result,'Original.',identity_ok=False)
        self.assertEqual(accepted,[])
        self.assertEqual(attempts,[])
        self.assertEqual(report['stop_reason'],'identity_reconstruction_failed')
