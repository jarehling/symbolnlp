import gzip
import hashlib
import json
from pathlib import Path
import unittest

from symbolnlp import Document, parse, render, paraphrase
from symbolnlp.verb_lexicon import (DATA, AmbiguousVerbSense, _load, analyze_verb_form,
    decode_verb_frame, frame_slots, inflect_verb, lookup_verb, manifest, realize_verb_frame)


class VerbLexiconTests(unittest.TestCase):
    def test_all_10000_have_forms_senses_and_provenance(self):
        entries = _load()[0]
        metadata = manifest()
        self.assertEqual(len(entries), 10000)
        self.assertEqual(sorted(r['rank'] for r in entries.values()), list(range(1, 10001)))
        self.assertEqual(hashlib.sha256((DATA / 'verbs-10000.jsonl.gz').read_bytes()).hexdigest(), metadata['compressed_sha256'])
        ids = set()
        for entry in entries.values():
            self.assertTrue(entry['senses'])
            for tag in ('VB', 'VBZ', 'VBD', 'VBN', 'VBG'):
                self.assertTrue(entry['principal_parts'][tag], (entry['lemma'], tag))
                # Explicit opt-in can inspect generated forms, never mistaken for attested data.
                self.assertTrue(inflect_verb(entry['lemma'], tag, allow_unverified=True))
            for sense in entry['senses']:
                self.assertTrue(sense['id'].startswith('oewn-'))
                self.assertTrue(sense['synset_id'].startswith('oewn-'))
                self.assertTrue(sense['definition'])
                self.assertNotIn(sense['id'], ids)
                ids.add(sense['id'])
                self.assertEqual(len(sense['frames']), len(sense['frame_ids']))
        self.assertEqual(len(ids), metadata['sense_count'])

    def test_every_verb_can_realize_a_declared_source_frame(self):
        samples = {'subject': 'Alice', 'object': 'the report', 'recipient': 'Bob',
                   'prepositional_object': 'the box', 'predicate': 'clear',
                   'prepositional_phrase': 'in the school', 'infinitive': 'run',
                   'gerund': 'running', 'gerund_object': 'the report', 'clause': 'the test failed'}
        total = 0
        for entry in _load()[0].values():
            usable = [(sense, frame) for sense in entry['senses'] for frame in sense['frame_ids']]
            if not usable:
                continue  # Source does not supply a syntactic frame; do not invent one.
            sense, frame = usable[0]
            _, slots = frame_slots(sense['id'], frame)
            args = {slot['name']: samples[slot['name']] for slot in slots}
            out = realize_verb_frame(sense['id'], frame, args, allow_unverified=True)
            self.assertTrue(out.endswith('.'))
            self.assertNotIn('----', out)
            total += 1
        self.assertGreater(total, 9900)

    def test_all_39_source_frame_types(self):
        entries = _load()[0]
        covered = set()
        values = {'subject': 'Alice', 'object': 'the report', 'recipient': 'Bob',
                  'prepositional_object': 'the box', 'predicate': 'clear',
                  'prepositional_phrase': 'in the school', 'infinitive': 'run',
                  'gerund': 'running', 'gerund_object': 'the report', 'clause': 'the test failed'}
        for entry in entries.values():
            for sense in entry['senses']:
                for frame in sense['frame_ids']:
                    if frame in covered:
                        continue
                    _, slots = frame_slots(sense['id'], frame)
                    args = {s['name']: values[s['name']] for s in slots}
                    for tense in ['present','past','future']:
                        out = realize_verb_frame(sense['id'], frame, args, tense=tense, negated=True, allow_unverified=True)
                        self.assertNotIn('----', out)
                        self.assertIn('not', out)
                    covered.add(frame)
        self.assertEqual(covered, set(manifest()['frame_templates']))

    def test_irregulars_and_sense_sensitive_forms(self):
        self.assertEqual(inflect_verb('write', 'VBD'), ('wrote',))
        self.assertEqual(inflect_verb('write', 'VBN'), ('written',))
        self.assertEqual(inflect_verb('die', 'VBG'), ('dying',))
        self.assertIn('were', inflect_verb('be', 'VBD'))
        self.assertIn('canned', inflect_verb('can','VBD'))
        self.assertIn('willed', inflect_verb('will','VBD'))
        for s in lookup_verb('lie')['senses']:
            self.assertEqual(inflect_verb('lie','VBN',sense_id=s['id']), ('lied',) if 'untruth' in s['definition'] else ('lain',))
        analyses = analyze_verb_form('saw')
        self.assertIn('see', [a['lemma'] for a in analyses])
        self.assertIn('saw', [a['lemma'] for a in analyses])
        compound = lookup_verb('hand-build')
        self.assertIn('hand-built', compound['principal_parts']['VBD'])

    def test_unverified_forms_are_not_automatic(self):
        entry = next(r for r in _load()[0].values() if r['morphology_status'].endswith('_unverified'))
        with self.assertRaises(ValueError):
            inflect_verb(entry['lemma'], 'VBD')
        self.assertTrue(inflect_verb(entry['lemma'],'VBD',allow_unverified=True))

    def test_decoder_refuses_first_sense_guessing(self):
        with self.assertRaises(AmbiguousVerbSense):
            decode_verb_frame('Alice ran.')
        entry=lookup_verb('run')
        sense=next(s for s in entry['senses'] if 'via' in s['frame_ids'])
        event=decode_verb_frame('Alice ran.',sense_resolver=lambda text,candidates:sense['id'])
        self.assertEqual(event['sense'], sense['id'])
        doc = parse('The door creaked.')
        self.assertTrue(doc.propositions[0].sense.startswith('oewn-'))
        self.assertEqual(render(doc), 'The door creaked.')
        self.assertEqual(Document.from_dict(json.loads(json.dumps(doc.to_dict()))), doc)

    def test_original_biographical_example(self):
        source='Virginia Woolf died of a cerebral hemorrhage on 2 March 1941 at the age of 56.'
        doc=parse(source)
        p=doc.propositions[0]
        self.assertEqual(p.external_slots['__date'],'1941-03-02')
        self.assertEqual(p.external_slots['__age'],'56')
        self.assertEqual(p.external_slots['__cause'],'a cerebral hemorrhage')
        self.assertEqual(render(doc),source)
        r=paraphrase(source,seed=1)
        self.assertEqual(r.report['variability']['distinct_renderings'],'1')
        self.assertEqual(r.report['meaning']['score'],1)
        with self.assertRaises(ValueError):
            parse(source.replace('2 March','32 March'))

    def test_resource_copy_and_argument_validation(self):
        record=lookup_verb('write')
        record['senses'].clear()
        self.assertTrue(lookup_verb('write')['senses'])
        with self.assertRaises(KeyError):
            lookup_verb('not-a-real-verb')
        sense=lookup_verb('amputate')['senses'][0]['id']
        with self.assertRaises(ValueError):
            realize_verb_frame(sense,'via',{'subject':'Alice'})
        with self.assertRaises(ValueError):
            realize_verb_frame(sense,'vtai',{'subject':'Alice','object':'the leg. Bob left'})


if __name__=='__main__':
    unittest.main()
