"""Run a selected rewriter independently on every input line, retaining reports."""
import argparse
from collections import Counter
import json
from pathlib import Path
from symbolnlp.rephraser_backend import rephrase
from symbolnlp.textrewrite import rewrite as local_rewrite


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--engine',choices=['rephraser','local'],default='rephraser')
    parser.add_argument('--prompt-tsv',action='store_true',help='Rewrite only text before the first tab; never pass or save keyword columns')
    parser.add_argument('--seed',type=int)
    parser.add_argument('--skip-blank-lines',action='store_true',help='Skip empty/whitespace-only lines while retaining source line numbers')
    parser.add_argument('--style',choices=['conservative','balanced','creative'],default='balanced')
    parser.add_argument('--model',default='en_core_web_sm')
    parser.add_argument('--candidates',type=int,default=5)
    parser.add_argument('--pool',type=int,default=3000)
    parser.add_argument('--selection',choices=['composed','random','ranked'],default='composed')
    parser.add_argument('--max-attempts',type=int,default=100)
    parser.add_argument('--no-synonyms',action='store_true')
    parser.add_argument('--information-requests',action='store_true')
    parser.add_argument('--assume',action='append',default=[])
    parser.add_argument('--orthography',action='store_true',help='Local engine only')
    args=parser.parse_args()
    if args.orthography and args.engine!='local':parser.error('--orthography requires --engine local')
    records=[]
    source_lines=args.input.read_text().splitlines()
    if args.prompt_tsv:
        for line,text in enumerate(source_lines,1):
            if args.skip_blank_lines and not text.strip():continue
            if '\t' not in text or not text.partition('\t')[0].strip():
                parser.error(f'Expected nonempty prompt followed by a tab on line {line}')
        source_lines=[text.partition('\t')[0] for text in source_lines]
    for line,text in enumerate(source_lines,1):
        if args.skip_blank_lines and not text.strip():
            continue
        try:
            if args.engine=='rephraser':
                result=rephrase(text,seed=args.seed,style=args.style,model=args.model,
                                candidates=args.candidates,pool=args.pool,synonyms=not args.no_synonyms,selection=args.selection,max_attempts=args.max_attempts,information_requests=args.information_requests,assumptions=args.assume)
            else:
                result=local_rewrite(text,seed=args.seed,orthography=args.orthography)
            record={'line':line,'input':text,**result.to_dict()}
        except Exception as exc:
            record={'line':line,'input':text,'text':text,
                    'report':{'status':'error','changed':False,'error':f'{type(exc).__name__}: {exc}'}}
        records.append(record)
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'results.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records))
    (args.output/'rewrites.txt').write_text('\n'.join(r['text'] for r in records)+'\n')
    review=[]
    for r in records:
        review.extend([f"{r['line']}. INPUT: {r['input']}",f"   OUTPUT: {r['text']}"])
        for i,c in enumerate(r['report'].get('candidates',[]),1):
            review.append(f"   Candidate {i}: {c['text']}")
            review.append('     Rules: '+'; '.join(c['operations']))
        selection=r['report'].get('selection')
        if selection:
            review.append(f"   Attempts: {selection['attempted_paths']}; rejected: {selection['rejected']}; stop: {selection['stop_reason']}")
            for rejected in r['report'].get('rejected_candidates',[]):
                review.append('   Rejected: '+rejected['text'])
                review.append('     Reasons: '+', '.join(rejected['reasons']))
        if r['report'].get('error'):review.append('   ERROR: '+r['report']['error'])
        review.append('')
    (args.output/'review.txt').write_text('\n'.join(review))
    changed=[r for r in records if r['text']!=r['input']]
    operations=Counter()
    if args.engine=='rephraser':
        for r in changed:
            c=r['report']['candidates']
            if c:operations.update(c[0]['operations'])
    else:
        operations.update(e['rule'] for r in changed for e in r['report']['edits'])
    summary={'engine':args.engine,'lines':len(records),'changed':len(changed),
             'unchanged':sum(r['report']['status']=='unchanged' for r in records),
             'errors':sum(r['report']['status']=='error' for r in records),
             'changed_lines':[r['line'] for r in changed], 'selected_operations':dict(operations),
             'configuration':{'input_format':'prompt_tsv' if args.prompt_tsv else 'lines','seed':args.seed,'style':args.style,'model':args.model,'pool':args.pool,
                              'candidates':args.candidates,'synonyms':not args.no_synonyms,
                              'selection':args.selection,'max_attempts':args.max_attempts,
                              'information_requests':args.information_requests,'assumptions':args.assume},
             'quality':'Coverage only; no independent meaning-preservation assessment.'}
    if args.engine=='rephraser':
        operation_counts=[len(r['report']['candidates'][0]['operations']) for r in changed if r['report'].get('candidates')]
        summary['selected_operation_counts']=dict(sorted(Counter(operation_counts).items()))
        summary['selected_with_multiple_operations']=sum(n>=2 for n in operation_counts)
        summary['mean_selected_operations']=sum(operation_counts)/len(operation_counts) if operation_counts else 0
        selections=[r['report'].get('selection',{}) for r in records]
        summary['retry_totals']={key:sum(s.get(key,0) for s in selections) for key in
                                 ['attempted_paths','distinct_texts_checked','rejected','accepted','duplicates_skipped','identity_outputs_skipped']}
        recovered=0
        for r in records:
            rejected_before_acceptance=False
            for attempt in r['report'].get('attempts',[]):
                if attempt['status']=='rejected':rejected_before_acceptance=True
                if attempt['status']=='accepted':
                    recovered+=int(rejected_before_acceptance)
                    break
        summary['prompts_recovered_after_rejection']=recovered
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
    if summary['errors']:raise SystemExit(1)


if __name__=='__main__':main()
