"""Compare paired rewrite logs without treating a changed string as verified fidelity."""
import argparse
from collections import Counter
import json
from pathlib import Path


def read_run(path):
    records=[json.loads(line) for line in (path/'results.jsonl').read_text().splitlines()]
    rows={r['line']:r for r in records}
    if len(rows)!=len(records):raise ValueError('Duplicate source line numbers')
    for r in records:
        if r['report']['changed']!=(r['text']!=r['input']):raise ValueError('Inconsistent changed flag')
    return rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline',type=Path)
    parser.add_argument('updated',type=Path)
    parser.add_argument('--manifest',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    before=read_run(args.baseline);after=read_run(args.updated)
    if set(before)!=set(after):raise ValueError('Source line sets differ')
    manifest=json.loads(args.manifest.read_text()) if args.manifest else {}
    meta={r['line']:r for r in manifest.get('rows',[])}
    changes=[]
    for line,a in sorted(before.items()):
        b=after[line]
        if a['input']!=b['input']:raise ValueError(f'Input differs on line {line}')
        if meta and meta[line]['prompt']!=a['input']:raise ValueError(f'Manifest mismatch on line {line}')
        old=a['report']['changed'];new=b['report']['changed']
        status='changed_both' if old and new else 'newly_changed' if new else 'newly_unchanged' if old else 'unchanged_both'
        changes.append(dict(line=line,topic=meta.get(line,{}).get('topic','unspecified'),split=meta.get(line,{}).get('split','unspecified'),
                            input=a['input'],before=a['text'],after=b['text'],status=status,
                            selected_rules=b['report'].get('candidates',[{}])[0].get('operations',[]) if b['report'].get('candidates') else [],
                            remaining_reason=b['report'].get('reason') if not new else None,
                            nonidentity_paths=b['report'].get('variability',{}).get('nonidentity_lattice_paths')))
    def stats(rows):
        ids=[r['line'] for r in rows]
        return dict(prompts=len(ids),before_changed=sum(before[i]['report']['changed'] for i in ids),after_changed=sum(after[i]['report']['changed'] for i in ids),
                    before_errors=sum(before[i]['report']['status']=='error' for i in ids),after_errors=sum(after[i]['report']['status']=='error' for i in ids))
    summary={'overall':stats(changes),'transitions':dict(Counter(r['status'] for r in changes)),
             'by_split':{s:stats([r for r in changes if r['split']==s]) for s in sorted({r['split'] for r in changes})},
             'by_topic':{s:stats([r for r in changes if r['topic']==s]) for s in sorted({r['topic'] for r in changes})},
             'quality':'Surface change and rule coverage only; no independent semantic-fidelity evaluation.',
             'split_policy':manifest.get('split_policy'),
             'validation_caveat':'The reserved slice was inspected after the first rule freeze; subsequent coverage additions and correctness fixes used reviewed outputs. Final counts are development coverage, not untouched held-out results.'}
    out=args.output;out.mkdir(parents=True,exist_ok=True)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (out/'comparison.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in changes))
    gaps=[r for r in changes if r['status']!='changed_both']
    (out/'coverage-gaps.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in gaps))
    for name,field in [('unchanged_before.txt','before'),('unchanged_after.txt','after')]:
        (out/name).write_text(''.join(f"{r['line']}. {r['input']}\n" for r in changes if r[field]==r['input']))
    review=[]
    for r in changes:
        review += [f"{r['line']}. INPUT: {r['input']}",f"   BEFORE: {r['before']}",f"   AFTER: {r['after']}",f"   STATUS: {r['status']}",'   RULES: '+'; '.join(r['selected_rules']),'']
    (out/'review.txt').write_text('\n'.join(review))
    md=['# Cross-domain rewrite comparison','',summary['quality'],'',summary['validation_caveat'],'',
        '| Subset | Prompts | Before changed | After changed |','|---|---:|---:|---:|']
    for name,s in [('All',summary['overall'])]+list(summary['by_split'].items()):
        md.append(f"| {name} | {s['prompts']} | {s['before_changed']} | {s['after_changed']} |")
    md += ['', '## Transitions','']+[f'- {name}: {count}' for name,count in sorted(summary['transitions'].items())]
    md += ['', '## Remaining unchanged prompts','']
    for r in changes:
        if r['after']==r['input']:md += [f"- Line {r['line']}: {r['input']}",f"  - Encoded alternatives: {r['nonidentity_paths']}; reason: {r['remaining_reason']}."]
    md += ['', '## Coverage by topic','', '| Topic | Before | After | Total |','|---|---:|---:|---:|']
    for topic,s in summary['by_topic'].items():md.append(f"| {topic} | {s['before_changed']} | {s['after_changed']} | {s['prompts']} |")
    md += ['', 'Full inputs, before/after outputs, transitions and selected rules are in review.txt and comparison.jsonl. Initial failures and every new non-rewrite are retained in coverage-gaps.jsonl. A loss of an unsafe alternative is recorded as newly_unchanged rather than hidden.','']
    (out/'comparison.md').write_text('\n'.join(md))
    print(json.dumps({'overall':summary['overall'],'transitions':summary['transitions'],'by_split':summary['by_split']},indent=2))


if __name__=='__main__':main()
