"""Small tour of the Python API.  Run from the project root:  python examples/demo.py"""
import sys

sys.path.insert(0, ".")

from rephraser import Paraphraser  # noqa: E402

p = Paraphraser(style="balanced")

sentence = ("Although the committee had carefully reviewed the proposal, "
            "the board rejected it because the costs were too high.")
r = p.analyze(sentence)
print(sentence)
print(f"{r.count:,} rewrites encoded\n")

print("Ranked, diverse selection:")
for q in r.best(8):
    print("  •", q.text)
    print("      ", "; ".join(q.operations))

print("\nRandom sample:")
for q in r.sample(5, seed=7):
    print("  •", q.text)

print("\nStructural rewrites only (no synonyms):")
for q in Paraphraser(synonyms=False).analyze(sentence).best(5):
    print("  •", q.text)

print("\nWith a custom lexicon entry:")
custom = Paraphraser(extra_lexicon="[nouns]\nproposal > plan*0.1, motion*0.2\n")
for q in custom.analyze("The board rejected the proposal.").best(5):
    print("  •", q.text)
