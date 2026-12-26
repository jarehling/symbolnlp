import argparse
import json
import sys
from .core import Document, parse, render
from .rewording import paraphrase
from .alternations import RewriteContext, inventory
from .rewording.pragmatics import PragmaticContext, TogglePolicy
from .rewording.lexical_checks import LexicalPolicy


def main():
    parser = argparse.ArgumentParser(description="Non-LLM paraphrasing with variability and fidelity reports")
    commands = parser.add_subparsers(dest="command", required=True)
    rewrite = commands.add_parser("paraphrase", help="Rewrite text and report variability and fidelity")
    rewrite.add_argument("text", nargs="?", help="Text (default: stdin)")
    rewrite.add_argument("--candidates", type=int, default=16)
    rewrite.add_argument("--seed", type=int, help="Reproducible testing only; disables private randomness")
    rewrite.add_argument("--text-only", action="store_true", help="Emit only text for the receiving agent")
    structural = commands.add_parser("rewrite", help="Rewrite with the supplied dependency-parse/lattice rephraser")
    structural.add_argument("text", nargs="?", help="Text (default: stdin)")
    structural.add_argument("--seed", type=int)
    structural.add_argument("--candidates", type=int, default=5)
    structural.add_argument("--pool", type=int, default=3000, help="Candidate pool budget for ranked selection")
    structural.add_argument("--selection", choices=["composed", "random", "ranked"], default="composed")
    structural.add_argument("--max-attempts", type=int, default=100, help="Maximum candidate attempts including rejected and duplicate paths")
    structural.add_argument("--style", choices=["conservative","balanced","creative"], default="balanced")
    structural.add_argument("--model", default="en_core_web_sm")
    structural.add_argument("--no-synonyms", action="store_true")
    structural.add_argument("--assume", action="append", default=[], help="Explicit named context license (repeatable)")
    structural.add_argument("--information-requests", action="store_true", help="License direct-question to explanation-request conversion")
    mutation = commands.add_parser("alter", help="Apply explicit V4/V5 alteration from JSON stdin")
    mutation.add_argument("kind", choices=["lexical", "syntax", "candidates", "targets"])
    lookup = commands.add_parser("verb", help="Look up any of the 10,000 sourced verb entries")
    lookup.add_argument("lemma")
    inflect = commands.add_parser("inflect", help="Get principal parts without guessing a sense")
    inflect.add_argument("lemma")
    inflect.add_argument("tag", choices=["VB", "VBZ", "VBD", "VBN", "VBG", "VBP"])
    inflect.add_argument("--sense")
    inflect.add_argument("--allow-unverified", action="store_true")
    commands.add_parser("verb-manifest", help="Show frequency, source and morphology coverage")
    frame = commands.add_parser("verb-render", help="Realize a sourced WordNet frame from JSON stdin")
    commands.add_parser("rewrite-general-rules", help="List cross-domain directive and question constructions")
    commands.add_parser("rewrite-cooperative-rules", help="List cooperative-human construction additions and extensions")
    commands.add_parser("rewrite-expansions", help="List the consolidated capabilities for the 105 expansion proposals")
    commands.add_parser("rewrite-rules", help="List the 60 named construction families and context licenses")
    commands.add_parser("alternations", help="List all 45 rules, risks, and context guards")
    rewrite.add_argument("--assume", action="append", default=[], help="Trusted context assumption (repeatable)")
    rewrite.add_argument("--toggle", action="append", choices=list("ABCDEFG"), default=[], help="Request licensed toggle insertion (repeatable)")
    rewrite.add_argument("--pragmatic-context-json", help="Trusted PragmaticContext evidence as a JSON object")
    rewrite.add_argument("--keep-licensed-markers", action="store_true", help="Sample licensed presence instead of preferring deletion")
    rewrite.add_argument("--strict-lexical", action="store_true", help="Require external evidence for lexical substitutions; configure providers through Python")
    p = commands.add_parser("parse")
    p.add_argument("text", nargs="?", help="Text (default: stdin)")
    p.add_argument("--preserve-vocabulary", action="store_true")
    r = commands.add_parser("render")
    r.add_argument("--vocabulary", choices=["canonical", "preserve", "random"], default="canonical")
    r.add_argument("--structure", choices=["active", "passive", "random"], default="active")
    r.add_argument("--seed", type=int)
    args = parser.parse_args()
    try:
        if args.command == "rewrite":
            from .rephraser_backend import rephrase as structural_rewrite
            result = structural_rewrite(args.text if args.text is not None else sys.stdin.read(), seed=args.seed, candidates=args.candidates, pool=args.pool,
                                        style=args.style, model=args.model, synonyms=not args.no_synonyms,
                                        selection=args.selection, max_attempts=args.max_attempts, information_requests=args.information_requests, assumptions=args.assume)
            print(json.dumps(result.to_dict(), indent=2))
        elif args.command == "alter":
            from .mutations import alter_lexical, alter_syntax, lexical_candidates, lexical_targets
            request = json.load(sys.stdin)
            fn = {"lexical": alter_lexical, "syntax": alter_syntax, "candidates": lexical_candidates, "targets": lexical_targets}[args.kind]
            result = fn(**request)
            print(json.dumps(result.to_dict() if hasattr(result, "to_dict") else result, indent=2))
            if hasattr(result, "status") and result.status != "ok":
                parser.exit(2)
        elif args.command in {"verb", "inflect", "verb-manifest", "verb-render"}:
            from .verb_lexicon import lookup_verb, inflect_verb, manifest, realize_verb_frame
            if args.command == 'verb':
                result = lookup_verb(args.lemma)
            elif args.command == 'inflect':
                result = inflect_verb(args.lemma, args.tag, sense_id=args.sense, allow_unverified=args.allow_unverified)
            elif args.command == 'verb-render':
                result = realize_verb_frame(**json.load(sys.stdin))
            else:
                result = manifest()
            print(json.dumps(result, indent=2))
        elif args.command == "rewrite-general-rules":
            from rephraser.general_directives import inventory as general_inventory
            print(json.dumps(general_inventory(), indent=2))
        elif args.command == "rewrite-cooperative-rules":
            from rephraser.cooperative import inventory as cooperative_inventory
            print(json.dumps(cooperative_inventory(), indent=2))
        elif args.command == "rewrite-expansions":
            from rephraser.expansion_registry import inventory as expansion_inventory
            print(json.dumps(expansion_inventory(), indent=2))
        elif args.command == "rewrite-rules":
            from rephraser.coverage import inventory as construction_inventory
            print(json.dumps(construction_inventory(), indent=2))
        elif args.command == "alternations":
            print(json.dumps(inventory(), indent=2))
        elif args.command == "paraphrase":
            policy = None
            if args.toggle or args.pragmatic_context_json or args.keep_licensed_markers:
                evidence = json.loads(args.pragmatic_context_json or '{}')
                policy = TogglePolicy(PragmaticContext(**evidence), frozenset(args.toggle), not args.keep_licensed_markers)
            result = paraphrase(args.text if args.text is not None else sys.stdin.read(),
                                candidates=args.candidates, seed=args.seed,
                                context=RewriteContext(frozenset(args.assume)), pragmatic_policy=policy,
                                lexical_policy=LexicalPolicy(require_external=True) if args.strict_lexical else None)
            if args.text_only:
                if result.text is None:
                    parser.exit(2, "symbolnlp: Unsupported passage; use JSON output for coverage details\n")
                print(result.text)
            else:
                print(json.dumps(result.to_dict(), indent=2))
                if result.text is None:
                    parser.exit(2)
        elif args.command == "parse":
            doc = parse(args.text if args.text is not None else sys.stdin.read(),
                        normalize=not args.preserve_vocabulary)
            print(json.dumps(doc.to_dict(), indent=2))
        else:
            doc = Document.from_dict(json.load(sys.stdin))
            print(render(doc, vocabulary=args.vocabulary, structure=args.structure, seed=args.seed))
    except (ValueError, KeyError, TypeError, RuntimeError) as exc:
        parser.exit(2, f"symbolnlp: {exc}\n")


if __name__ == "__main__":
    main()
