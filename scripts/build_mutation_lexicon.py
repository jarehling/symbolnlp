"""Extract OEWN lexical relations; run offline after downloading the licensed source."""
import gzip
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def main():
    source = Path('.lexicon-sources/oewn-2025.xml.gz')
    lexicon = ET.parse(gzip.open(source)).getroot().find('Lexicon')
    senses = {}
    for entry in lexicon.findall('LexicalEntry'):
        lemma = entry.find('Lemma')
        for sense in entry.findall('Sense'):
            senses[sense.attrib['id']] = {
                'lemma': lemma.attrib['writtenForm'], 'pos': lemma.attrib['partOfSpeech'],
                'synset': sense.attrib['synset'],
                'antonyms': [r.attrib['target'] for r in sense.findall('SenseRelation')
                             if r.attrib['relType'] == 'antonym']}
    synsets = {s.attrib['id']: {
        'definition': s.findtext('Definition'),
        'parents': [r.attrib['target'] for r in s.findall('SynsetRelation')
                    if r.attrib['relType'] == 'hypernym']}
        for s in lexicon.findall('Synset')}
    target = Path('symbolnlp/data/mutation-lexicon.json.gz')
    with target.open('wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', mtime=0) as zipped:
        zipped.write(json.dumps({'source': 'Open English WordNet 2025',
                                 'senses': senses, 'synsets': synsets}, separators=(',', ':')).encode())


if __name__ == '__main__':
    main()
