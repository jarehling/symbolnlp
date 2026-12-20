"""Run V4 discovery/alterations and V5 operations on each nonempty input line."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
from symbolnlp import lexical_targets, alter_lexical, alter_syntax


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    rows = []
    readable = []
    with (args.output / 'results.jsonl').open('w') as results:
        for line_number, text in enumerate(args.input.read_text().splitlines(), 1):
            if not text.strip():
                continue
            targets = lexical_targets(text)
            attempts = []
            # Keep each discovered occurrence separate, without guessing its sense.
            for target in targets:
                surface = target['target']
                matches = list(re.finditer(r'(?<!\w)' + re.escape(surface) + r'(?!\w)', text, re.I))
                occurrence = next((i for i, m in enumerate(matches) if m.start() == target['span'][0]), None)
                if occurrence is None:
                    continue
                for relation in ('synonym', 'antonym', 'sibling'):
                    result = alter_lexical(text, target=surface, relation=relation, occurrence=occurrence)
                    attempts.append({'version':'V4', 'target':surface, 'span':target['span'],
                                     'relation':relation, **result.to_dict()})
            for operation, value in [('negation','toggle'), ('number','plural'),
                                     ('voice','passive'), ('tense','past'),
                                     ('person','we'), ('order','swap_roles')]:
                result = alter_syntax(text, operation=operation, value=value)
                attempts.append({'version':'V5', 'requested_value':value, **result.to_dict()})
            record = {'line':line_number, 'input':text, 'targets':targets, 'attempts':attempts}
            results.write(json.dumps(record, ensure_ascii=False) + '\n')
            for version in ('V4','V5'):
                subset = [a for a in attempts if a['version'] == version]
                successful = [a for a in subset if a['status'] == 'ok' and a['text'] != text]
                counts[version + '_attempts'] += len(subset)
                counts[version + '_successful_attempts'] += len(successful)
                counts[version + '_lines_with_output'] += bool(successful)
                for a in subset:
                    counts[version + '_' + a['status']] += 1
                for a in subset:
                    rows.append({'line':line_number, 'version':version, 'operation':a.get('relation',a['operation']),
                                 'target':a.get('target',''), 'status':a['status'], 'input':text,
                                 'output':a['text'] or '', 'reason':a['details'].get('reason','')})
            readable.append(f'Line {line_number}: {text}')
            seen = set()
            for a in attempts:
                if a['status'] == 'ok' and a['text'] != text and a['text'] not in seen:
                    seen.add(a['text'])
                    readable.append(f"  {a['version']} {a.get('relation', a['operation'])}: {a['text']}")
            if not seen:
                readable.append('  No supported alteration produced.')
            readable.append('  V5: ' + ', '.join(a['operation'] + '=' + a['status'] for a in attempts if a['version'] == 'V5'))
            readable.append('')
            counts['lines'] += 1
    with (args.output / 'attempts.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=['line','version','operation','target','status','input','output','reason'])
        writer.writeheader()
        writer.writerows(rows)
    (args.output / 'rewrites.txt').write_text('\n'.join(readable))
    summary = {'input':str(args.input), 'counts':dict(counts),
               'selection':'No source-sense guessing; OS randomness among eligible related lemmas.',
               'scope':'V4 dictionary relation only, contextual fit unverified; V5 bounded parser.',
               'V5_defaults':{'negation':'toggle','number':'plural agent','voice':'passive','tense':'past','person':'we agent','order':'swap_roles'}}
    (args.output / 'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
