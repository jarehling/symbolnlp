"""Build a versioned 10,000-entry OEWN verb lexicon and table intermediates.

Run with PYTHONPATH=.build-deps python3 scripts/build_verb_lexicon.py.
Build-only dependencies: wordfreq 3.1.1, lemminflect 0.2.3 and pyinflect 0.5.1. Runtime uses stdlib.
"""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

TAGS = ('VB', 'VBZ', 'VBD', 'VBN', 'VBG')
# Supplements for explicitly sense-dependent/alternative paradigms. Facts only;
# sources and the distinction between lexical/modal paradigms are retained.
SUPPLEMENTS = {
    'lie': {'VBN': ['lain', 'lied']},
    'hang': {'VBN': ['hung', 'hanged']},
    'burn': {'VBN': ['burned', 'burnt']},
    'input': {'VBN': ['input', 'inputted']},
    'can': {'VB': ['can'], 'VBZ': ['cans'], 'VBD': ['canned'], 'VBN': ['canned'], 'VBG': ['canning']},
    'will': {'VB': ['will'], 'VBZ': ['wills'], 'VBD': ['willed'], 'VBN': ['willed'], 'VBG': ['willing']},
}


def regular(lemma):
    past = lemma + 'd' if lemma.endswith('e') else lemma[:-1] + 'ied' if re.search('[^aeiou]y$', lemma) else lemma + 'ed'
    third = lemma[:-1] + 'ies' if re.search('[^aeiou]y$', lemma) else lemma + 'es' if re.search('(s|x|z|ch|sh|o)$', lemma) else lemma + 's'
    ing = lemma[:-2] + 'ying' if lemma.endswith('ie') else lemma[:-1] + 'ing' if lemma.endswith('e') and not lemma.endswith(('ee', 'ye', 'oe')) else lemma + 'ing'
    return {'VB': [lemma], 'VBZ': [third], 'VBD': [past], 'VBN': [past], 'VBG': [ing]}


def principal_parts(lemma, get_all, get_inflection):
    raw = get_all(lemma, upos='VERB')
    notes = []
    if raw and raw.get('VBZ') and raw.get('VBG'):
        if raw.get('_source') == 'agid':
            parts = {tag: list(raw.get(tag, ())) for tag in TAGS}
            status = 'agid_dictionary'
        else:
            parts = {tag: list(get_inflection(lemma, tag=tag, inflect_oov=False)) for tag in TAGS}
            status = 'dictionary'
    elif lemma in SUPPLEMENTS:
        parts = SUPPLEMENTS[lemma].copy()
        status = 'documented_supplement'
    elif '-' in lemma and get_all(lemma.rsplit('-', 1)[-1], upos='VERB').get('VBZ'):
        prefix, head = lemma.rsplit('-', 1)
        head_parts, _, _ = principal_parts(head, get_all, get_inflection)
        parts = {tag: [prefix + '-' + form for form in values] for tag, values in head_parts.items()}
        status = 'dictionary_compound_rule'
        notes.append('Right-hand compound head inflected; compound forms not independently attested.')
    elif ' ' in lemma and not get_all(lemma.split(' ', 1)[0], upos='VERB').get('VBZ') and get_all(lemma.rsplit(' ', 1)[-1], upos='VERB').get('VBZ'):
        prefix, head = lemma.rsplit(' ', 1)
        head_parts, _, _ = principal_parts(head, get_all, get_inflection)
        parts = {tag: [prefix + ' ' + form for form in forms] for tag, forms in head_parts.items()}
        status = 'dictionary_compound_rule'
        notes.append('Right-hand verbal compound head inflected; whole-phrase forms not independently attested.')
    elif ' ' in lemma:
        head, tail = lemma.split(' ', 1)
        head_parts, head_status, _ = principal_parts(head, get_all, get_inflection)
        if head == 'lie':
            head_parts = {**head_parts, 'VBD': ['lay'], 'VBN': ['lain']}
            notes.append('Spatial lie paradigm used for registered phrasal entries; sense binding still required.')
        parts = {tag: [form + ' ' + tail for form in forms] for tag, forms in head_parts.items()}
        status = 'dictionary_head_rule' if not head_status.endswith('_unverified') else 'regular_rule_unverified'
        notes.append('Head inflection generated compositionally; whole-phrase forms are not independently attested.')
        if ' ' not in tail and get_all(tail, upos='VERB').get('VBZ') and tail not in {'up','off','out','in','on','down','over','back','away','around','through','under','about','along','across'}:
            status = 'ambiguous_head_rule_unverified'
            notes.append('Both words can be verbs; head selection requires verification.')
    else:
        parts, status = regular(lemma), 'regular_rule_unverified'
        notes.append('Regular morphology generated: not dictionary-attested; doubling/stress exceptions may require correction.')
    if lemma in SUPPLEMENTS:
        parts.update(SUPPLEMENTS[lemma])
        notes.append('Supplement: https://en.wiktionary.org/wiki/' + lemma + '#English')
    parts['VB'] = [lemma]
    # Full present forms are additional data, not a replacement for principal parts.
    present = list(raw.get('VBP', (lemma,))) if raw else [lemma]
    return {**parts, 'VBP': present}, status, notes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', default='.lexicon-sources/oewn-2025.xml.gz')
    parser.add_argument('--count', type=int, default=10000)
    args = parser.parse_args()
    if args.count != 10000:
        parser.error('This resource build is fixed at exactly 10,000 entries')
    from wordfreq import zipf_frequency
    from lemminflect import getAllInflections, getInflection
    from pyinflect import getAllInflections as agid_inflections
    def dictionaries(lemma, upos=None):
        primary = getAllInflections(lemma, upos=upos)
        if primary.get('VBZ') and primary.get('VBG'):
            return primary
        secondary = agid_inflections(lemma)
        if secondary.get('VBZ') and secondary.get('VBG'):
            return {**{tag: forms for tag, forms in secondary.items() if tag.startswith('V')}, '_source': 'agid'}
        return primary
    source = Path(args.source)
    root = ET.parse(gzip.open(source)).getroot().find('Lexicon')
    if root.get('id') != 'oewn' or root.get('version') != '2025':
        raise ValueError('Expected the pinned OEWN 2025 source')
    definitions = {}
    for syn in root.findall('Synset'):
        if syn.get('partOfSpeech') != 'v':
            continue
        definitions[syn.get('id')] = {'definition': syn.findtext('Definition', ''),
                                     'examples': [e.text or '' for e in syn.findall('Example')]}
    frames = {f.get('id'): f.get('subcategorizationFrame') for f in root.findall('SyntacticBehaviour')}
    entries = {}
    for entry in root.findall('LexicalEntry'):
        lemma = entry.find('Lemma')
        if lemma is None or lemma.get('partOfSpeech') != 'v':
            continue
        word = lemma.get('writtenForm')
        if not re.fullmatch(r"[a-z]+(?:[ '-][a-z]+)*", word):
            continue
        record = entries.setdefault(word, {'lemma': word, 'senses': [], 'source_forms': []})
        record['source_forms'].extend(f.get('writtenForm') for f in entry.findall('Form'))
        for sense in entry.findall('Sense'):
            synset = sense.get('synset')
            frame_ids = sense.get('subcat', '').split()
            record['senses'].append({'id': sense.get('id'), 'synset_id': synset,
                                     **definitions[synset], 'frame_ids': frame_ids,
                                     'frames': [frames[f] for f in frame_ids]})
    # This ranking is explicitly a word-frequency proxy, NOT POS-tagged verb counts.
    ranked = sorted(entries.values(), key=lambda r: (-zipf_frequency(r['lemma'], 'en'), r['lemma']))
    if len(ranked) < args.count:
        raise ValueError(f'Only {len(ranked)} eligible verb lemmas; cannot claim {args.count}')
    records = []
    for rank, record in enumerate(ranked[:args.count], 1):
        parts, status, notes = principal_parts(record['lemma'], dictionaries, getInflection)
        record.update(rank=rank, zipf_frequency=zipf_frequency(record['lemma'], 'en'),
                      principal_parts=parts, morphology_status=status, notes=notes)
        record['source_forms'] = sorted(set(record['source_forms']))
        record['senses'] = sorted(record['senses'], key=lambda s: s['id'])
        records.append(record)
    output = Path('symbolnlp/data')
    output.mkdir(parents=True, exist_ok=True)
    payload = '\n'.join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in records) + '\n'
    with (output / 'verbs-10000.jsonl.gz').open('wb') as raw:
        with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as out:
            out.write(payload.encode())
    manifest = {
        'schema_version': 1, 'entries': len(records), 'eligible_entries': len(ranked),
        'single_word_entries': sum(' ' not in r['lemma'] and '-' not in r['lemma'] for r in records),
        'sense_count': sum(len(r['senses']) for r in records),
        'entries_without_source_frame': sum(not any(s['frame_ids'] for s in r['senses']) for r in records),
        'ranking': 'Descending wordfreq Zipf frequency of OEWN verb lemmas; alphabetical ties. Homographs and estimated multiword frequencies included; not POS-specific verb token counts.',
        'wordnet': {'id': 'oewn', 'version': '2025', 'url': 'https://en-word.net/static/english-wordnet-2025.xml.gz',
                    'sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'license': root.get('license')},
        'frame_templates': frames,
        'build_packages': {p: importlib.metadata.version(p) for p in ['wordfreq', 'lemminflect', 'pyinflect']},
        'frequency_source': 'https://github.com/rspeer/wordfreq',
        'morphology_source': 'https://github.com/bjascob/LemmInflect',
        'supplemental_morphology_source': 'https://github.com/bjascob/pyInflect (AGID)',
        'dataset_license': 'https://creativecommons.org/licenses/by-sa/4.0/',
        'morphology_status_counts': dict(Counter(r['morphology_status'] for r in records)),
        'unverified_morphology_is_not_used_for_automatic_rewriting': True,
        'compressed_sha256': hashlib.sha256((output / 'verbs-10000.jsonl.gz').read_bytes()).hexdigest(),
    }
    (output / 'verbs-10000.manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    data = Path('data'); data.mkdir(exist_ok=True)
    # Machine-readable table intermediates for the workbook and source-controlled dataset.
    with (data / 'verbs-10000.csv').open('w', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['rank','lemma','zipf_frequency','base','third_person','past','past_participle','present_participle','sense_count','morphology_status','sense_ids','sense_definitions','notes','source_attribution','data_license'])
        for r in records:
            p = r['principal_parts']
            writer.writerow([r['rank'],r['lemma'],r['zipf_frequency'],*[ ' / '.join(p[t]) for t in TAGS],len(r['senses']),r['morphology_status'],
                             ' | '.join(s['id'] for s in r['senses']), ' | '.join(s['id'] + ': ' + s['definition'] for s in r['senses']), ' '.join(r['notes']), 'OEWN 2025 (Global WordNet Association); wordfreq 3.1.1 (Robyn Speer); SUBTLEX authors Brysbaert et al. (freely available); Wikipedia, ParaCrawl, OpenSubtitles, Leeds Internet Corpus, Google Books Ngrams; LemmInflect 0.2.3 / pyInflect 0.5.1 (Brad Jascob), NIH SPECIALIST / AGID (Kevin Atkinson); Wiktionary contributors for supplements', 'CC BY-SA 4.0 combined dataset; original OEWN senses CC BY 4.0'])
    (data / 'verbs-workbook.json').write_text(json.dumps({'manifest': manifest, 'records': records}, ensure_ascii=False))
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
