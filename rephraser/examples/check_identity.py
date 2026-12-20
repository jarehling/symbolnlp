import sys, traceback; sys.path.insert(0, ".")
from rephraser import Paraphraser
p = Paraphraser(style=sys.argv[2] if len(sys.argv) > 2 else "balanced")
bad = 0
for line in open(sys.argv[1]):
    s = line.strip()
    if not s: continue
    try:
        r = p.analyze(s)
        ident = r.get(0).text
        best = r.best(3)
        flag = "" if ident == s else "  <-- IDENTITY MISMATCH: " + ident
        if flag: bad += 1
        print(f"[{r.count:>6,}] {s}{flag}")
        for q in best: print("          ->", q.text)
    except Exception as e:
        bad += 1; print("!! CRASH", s); traceback.print_exc()
print("problems:", bad)
