"""Print ranked rewrites for every sentence in a corpus file."""
import sys, time, traceback
sys.path.insert(0, ".")
from rephraser import Paraphraser

path = sys.argv[1] if len(sys.argv) > 1 else "examples/corpus.txt"
n = int(sys.argv[2]) if len(sys.argv) > 2 else 8
style = sys.argv[3] if len(sys.argv) > 3 else "balanced"
p = Paraphraser(style=style)
for line in open(path):
    s = line.strip()
    if not s or s.startswith("#"):
        continue
    t = time.time()
    try:
        r = p.analyze(s)
        best = r.best(n)
    except Exception:
        print("!!", s); traceback.print_exc(); continue
    print(f"\n### {s}   [{r.count:,} rewrites, {time.time()-t:.2f}s]")
    for q in best:
        print("   -", q.text, "   {" + "; ".join(q.operations) + "}")
