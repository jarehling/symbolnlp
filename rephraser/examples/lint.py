"""Sample many rewrites per sentence and flag mechanical errors."""
import re, sys
sys.path.insert(0, ".")
from rephraser import Paraphraser

CHECKS = [
    (r"\b(\w+) \1\b", "doubled word"), (r"  ", "double space"), (r" [,.;:!?]", "space before punct"),
    (r"[,;]\s*[,.;]", "punct pile-up"), (r"\ba [aeio]\w", "a/an"), (r"\ban [bcdfgjkpqstvwz]\w", "a/an"),
    (r"[.!?] [a-z]", "lowercase sentence start"), (r"^[a-z]", "lowercase start"), (r"[^.!?\"]$", "no final punct"),
]
p = Paraphraser(style=sys.argv[1] if len(sys.argv) > 1 else "balanced")
total = issues = 0
for f in ["examples/corpus.txt", "examples/hard.txt", "examples/stress.txt", "examples/fresh.txt"]:
    for s in open(f):
        s = s.strip()
        if not s:
            continue
        r = p.analyze(s)
        outs = {q.text for q in r.candidates(pool=400, seed=3)}
        for o in outs:
            total += 1
            for pat, name in CHECKS:
                if re.search(pat, o) and not re.search(pat, s):
                    issues += 1
                    print(f"[{name}] {o}")
print(f"checked {total} rewrites, {issues} flagged")
