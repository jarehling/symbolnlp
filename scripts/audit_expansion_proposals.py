"""Produce one explicit witness for each of the 105 schoolwork proposals.

This is a controlled, licensed example audit, not automatic context inference.
"""
import argparse
import hashlib
import json
from pathlib import Path
from rephraser import Paraphraser
from rephraser.expansion_registry import PROPOSALS,LICENSES,SUPPORT,inventory
from rephraser.lattice import find_operations_path
from rephraser.query_frames import recovered_verbs
from symbolnlp.rephraser_backend import _rejections

COMPOSITIONS={7:{'event_effect_question','shared_possessive'},20:{'question_splitting','policy_compound'},
              30:{'question_splitting','barrier_fall'},32:{'symbolic_meaning','located_light'},
              34:{'question_splitting','make_use_of'}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=Path('data/prompts_schoolwork.txt'))
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--example-licenses',action='store_true',help='Explicitly apply the declared licenses to the original schoolwork examples')
    args=p.parse_args()
    if not args.example_licenses:p.error('This controlled audit requires --example-licenses; ordinary batch rewriting does not assume them.')
    lines=args.input.read_text().splitlines();rows=[];engines={}
    for line,ids in PROPOSALS.items():
        source=lines[line-1]
        for pos,key in enumerate(ids,1):
            flags={LICENSES[key]} if key in LICENSES else set()
            if key=='event_adjective_relative':flags.add('poster_relative_attachment')
            if key=='slot_composition' and line==7:flags.add('generic_reference')
            config=tuple(sorted(flags))
            if config not in engines:engines[config]=Paraphraser(information_requests=True,assumptions=config)
            result=engines[config].analyze(source)
            candidate=None;operations=[];problems=[];path=None
            if key=='question_recovery':
                expected='challenge' if line==19 else 'reshape'
                ok=expected in {lemma for lemma,tag in recovered_verbs(result.doc).values()}
            else:
                targets=COMPOSITIONS[line] if key=='slot_composition' else {key}
                path=find_operations_path(result.lattice,{'addition:'+x for x in targets})
                ok=path is not None
                if ok:
                    value=result.get(path);candidate=value.text;operations=value.operations
                    problems=_rejections(source,candidate);ok=not problems
            rows.append({'line':line,'proposal':pos,'capability':key,
                         'kind':'support' if key in SUPPORT else 'rewrite',
                         'input':source,'candidate':candidate,'operations':operations,
                         'assumptions':list(config),'information_requests':True,
                         'path_index':path,'mechanical_rejections':problems,
                         'status':'verified_example' if ok else 'failed',
                         'meaning_independently_verified':False})
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'witnesses.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    (args.output/'review.txt').write_text('\n\n'.join(
        f"Line {r['line']}, proposal {r['proposal']}: {r['capability']}\nINPUT: {r['input']}\nOUTPUT: {r['candidate'] if r['candidate'] is not None else '(analysis-support witness)'}\nASSUMPTIONS: {', '.join(r['assumptions']) or '(none)'}\nSTATUS: {r['status']}" for r in rows)+'\n')
    summary={'proposals':len(rows),'verified_examples':sum(r['status']=='verified_example' for r in rows),
             'consolidated_capabilities':inventory()['consolidated_capabilities'],
             'input_sha256':hashlib.sha256(args.input.read_bytes()).hexdigest(),
             'interpretation':'Explicitly licensed construction examples, not a semantic-accuracy evaluation.'}
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
    if summary['verified_examples']!=len(rows):raise SystemExit(1)


if __name__=='__main__':main()
