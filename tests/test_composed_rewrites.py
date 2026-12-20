import random
import unittest
from types import SimpleNamespace
from rephraser.lattice import Alt, Seq, lit, decode, ChangeProfile
from rephraser.render import render
from symbolnlp.rephraser_backend import _checked_candidates, _composed_paths


def option(source,target,label):
    return Alt([(lit(source),None,0),(lit(target),label,.1)],'lex')


def result(node):
    def get(k):
        tokens,labels,cost=decode(node,k)
        return SimpleNamespace(text=render(tokens),operations=labels,cost=cost,score=0)
    return SimpleNamespace(lattice=node,count=node.count-1,doc=[1],get=get)


class CompositionTests(unittest.TestCase):
    def test_profile_addresses_every_path_exactly_once(self):
        node=Seq([option('old','new','age'),Alt([
            (option('book','volume','noun'),None,0),
            (lit('published work'),'noun phrase',.2)])])
        profile=ChangeProfile(node)
        paths=[]
        for n,count in profile.counts.items():
            for k in range(count):
                path=profile.path_index(n,k)
                self.assertEqual(len(decode(node,path)[1]),n)
                paths.append(path)
        self.assertEqual(sorted(paths),list(range(node.count)))
        with self.assertRaises(IndexError):profile.path_index(100,0)

    def test_prefers_several_compatible_changes(self):
        node=Seq([option('small','little','size'),option('house','home','noun')])
        r=result(node)
        accepted,_,attempts,info=_checked_candidates(r,r.get(0).text,candidates=1,pool=100,
            seed=2,selection='composed',max_attempts=10,identity_ok=True)
        self.assertEqual(accepted[0]['text'],'Little home')
        self.assertEqual(accepted[0]['operation_count'],2)
        self.assertEqual(info['maximum_encoded_operations'],2)
        self.assertEqual(len(attempts),1)

    def test_incompatible_structural_branches_are_not_combined(self):
        node=Alt([(lit('Original'),None,0),
                  (option('passive form','passive synonym','lexical'),'voice',.1),
                  (lit('dative form'),'dative',.1)])
        profile=ChangeProfile(node)
        self.assertEqual(max(profile.counts),2)
        for path in _composed_paths(profile,random.Random(0),100):
            labels=decode(node,path)[1]
            self.assertFalse('voice' in labels and 'dative' in labels)

    def test_rejection_falls_back_to_fewer_changes(self):
        node=Seq([lit('Write'),option('4','3','quantity'),option('examples','illustrations','noun')])
        r=result(node)
        accepted,rejected,attempts,info=_checked_candidates(r,'Write 4 examples',candidates=1,
            pool=100,seed=0,selection='composed',max_attempts=10,identity_ok=True)
        self.assertEqual(accepted[0]['text'],'Write 4 illustrations')
        self.assertEqual(accepted[0]['operation_count'],1)
        self.assertTrue(rejected)
        self.assertEqual(attempts[0]['operation_count'],2)
        self.assertEqual(attempts[0]['status'],'rejected')

    def test_huge_lattice_and_budget_have_no_repeated_paths(self):
        node=Seq([option('old','new',f'word{i}') for i in range(100)])
        profile=ChangeProfile(node)
        self.assertEqual(sum(profile.counts.values()),2**100)
        self.assertEqual(profile.counts[100],1)
        paths=list(_composed_paths(profile,random.Random(1),20))
        self.assertEqual(len(paths),20)
        self.assertEqual(len(set(paths)),20)
        self.assertEqual(len(decode(node,paths[0])[1]),100)
        self.assertEqual(list(_composed_paths(profile,random.Random(1),20)),paths)

    def test_more_changed_passing_candidate_is_selected_from_collected_alternatives(self):
        from unittest.mock import patch
        node=Seq([option('small','little','size'),option('house','home','noun')])
        r=result(node)
        with patch('symbolnlp.rephraser_backend._composed_paths',return_value=iter([1,3])):
            accepted,_,_,info=_checked_candidates(r,r.get(0).text,candidates=2,pool=100,
                seed=1,selection='composed',max_attempts=10,identity_ok=True)
        self.assertEqual([c['operation_count'] for c in accepted],[2,1])
        self.assertTrue(info['selected_reaches_encoded_maximum'])
