"""Command line interface.

    python -m rephraser "The committee rejected the proposal because it was too costly."
    python -m rephraser -n 20 --explain --style creative "..."
    python -m rephraser --all --limit 200 "..."
    python -m rephraser            # interactive mode
"""
from __future__ import annotations

import argparse
import sys

from .engine import Paraphraser

RULES = ["voice", "dative", "particle", "existential", "antonym", "comparative", "extraposition",
         "gerund", "relative", "mark", "adjuncts", "lexeme", "phrasal", "prepverb", "lightverb",
         "converse", "linking", "reporting", "cleft", "possessive", "unless", "complementizer",
         "connectives"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rephraser", description="Symbolic sentence paraphraser")
    ap.add_argument("text", nargs="*", help="sentence(s) to rewrite; omit for interactive mode")
    ap.add_argument("-n", type=int, default=10, help="number of rewrites to show (default 10)")
    ap.add_argument("--style", choices=["conservative", "balanced", "creative"], default="balanced")
    ap.add_argument("--explain", action="store_true", help="show which rules produced each rewrite")
    ap.add_argument("--all", action="store_true", help="list rewrites in lattice order instead of ranking")
    ap.add_argument("--limit", type=int, default=100, help="cap for --all")
    ap.add_argument("--sample", action="store_true", help="random sample instead of ranked selection")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--no-synonyms", action="store_true", help="structural rewrites only")
    ap.add_argument("--disable", default="", help=f"comma-separated rules to switch off: {', '.join(RULES)}")
    ap.add_argument("--lexicon", help="extra lexicon file in the rule DSL (see README)")
    ap.add_argument("--model", default="en_core_web_sm",
                    help="spaCy model (en_core_web_md/lg/trf parse more accurately)")
    ap.add_argument("--information-requests", action="store_true")
    ap.add_argument("--assume", action="append", default=[])
    args = ap.parse_args(argv)

    extra = open(args.lexicon, encoding="utf-8").read() if args.lexicon else None
    disabled = [d.strip() for d in args.disable.split(",") if d.strip()]
    para = Paraphraser(style=args.style, model=args.model, extra_lexicon=extra, disabled=disabled,
                       synonyms=not args.no_synonyms, information_requests=args.information_requests, assumptions=args.assume)

    def run(text: str) -> None:
        r = para.analyze(text)
        print(f"\n{text}")
        print(f"  ≈ {r.count:,} rewrites encoded\n")
        if args.all:
            items = list(r.iter_all(limit=args.limit))
        elif args.sample:
            items = r.sample(args.n, seed=args.seed)
        else:
            items = r.best(args.n, seed=args.seed)
        for i, p in enumerate(items, 1):
            print(f"{i:>3}. {p.text}")
            if args.explain and p.operations:
                print("       └ " + "; ".join(p.operations))

    if args.text:
        run(" ".join(args.text))
        return 0
    print("rephraser - type a sentence (empty line to quit)")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            break
        run(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
