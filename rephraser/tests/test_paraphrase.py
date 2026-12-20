import os

import pytest

from rephraser import Paraphraser

HERE = os.path.dirname(__file__)
EXAMPLES = os.path.join(HERE, "..", "examples")


@pytest.fixture(scope="module")
def para():
    return Paraphraser()


def rewrites(para, s, limit=20000):
    return {p.text for p in para.analyze(s).iter_all(limit=limit)}


def corpus(name):
    with open(os.path.join(EXAMPLES, name)) as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


@pytest.mark.parametrize("name", ["corpus.txt", "hard.txt", "stress.txt"])
def test_path_zero_reproduces_input(para, name):
    """The safety invariant: the identity path always reproduces the input."""
    for s in corpus(name):
        assert para.analyze(s).get(0).text == s


EXPECTED = [
    ("The board rejected the proposal.", "The proposal was rejected by the board."),
    ("The proposal was rejected by the board yesterday.", "Yesterday, the board rejected the proposal."),
    ("John gave Mary the book.", "John gave the book to Mary."),
    ("John gave Mary the book.", "Mary was given the book by John."),
    ("John gave Mary the book.", "Mary received the book from John."),
    ("She picked up the box.", "She picked the box up."),
    ("John left because he was tired.", "John was tired, so he left."),
    ("John left because he was tired.", "Because he was tired, John left."),
    ("He was tired, so he left early.", "He left early because he was tired."),
    ("Unless it rains, we will play.", "If it does not rain, we will play."),
    ("If you do not hurry, you will miss the train.", "You will miss the train unless you hurry."),
    ("Tom is taller than Jerry.", "Jerry is shorter than Tom."),
    ("This car is more expensive than that one.", "That one is less expensive than this car."),
    ("The task is not possible.", "The task is impossible."),
    ("The task is impossible.", "The task is not possible."),
    ("There is a cat on the mat.", "A cat is on the mat."),
    ("He said that the store was closed.", "According to him, the store was closed."),
    ("I think he left.", "I think that he left."),
    ("The man standing near the door is my brother.", "The man who is standing near the door is my brother."),
    ("The man who is standing there is my uncle.", "The man standing there is my uncle."),
    ("The book that I read was boring.", "The book I read was boring."),
    ("It was raining, but we went outside.", "Although it was raining, we went outside."),
    ("It was raining, but we went outside.", "It was raining. However, we went outside."),
    ("The scientists conducted an analysis of the samples.", "The scientists analyzed the samples."),
    ("He decided to leave the company.", "He made a decision to leave the company."),
    ("The company's annual profits rose sharply.", "The annual profits of the company rose sharply."),
    ("He started to work at a bank.", "He started working at a bank."),
    ("They didn't finish the project on time.", "They did not finish the project on time."),
    ("Apple owns the patent.", "The patent belongs to Apple."),
    ("The book on the table belongs to my brother.", "My brother owns the book on the table."),
    ("She carefully read the letter.", "She read the letter carefully."),
    ("It is important to remember the rules.", "To remember the rules is important."),
    ("The engineers carried out a thorough investigation of the accident.",
     "The engineers conducted a thorough investigation of the accident."),
    ("Someone stole my bike last night.", "My bike was stolen last night."),
    ("In spite of the rain, the concert continued.", "The concert continued despite the rain."),
]


@pytest.mark.parametrize("src,expected", EXPECTED)
def test_expected_rewrites(para, src, expected):
    assert expected in rewrites(para, src)


FORBIDDEN = [
    # quantifier/negation scope must not change
    ("The researchers who conducted the study found that many patients did not take their medication regularly.",
     "by many patients"),
    # VP ellipsis must keep its antecedent in front
    ("He can't swim, but his sister can.", "His sister can,"),
    # possessive pronoun must not precede its antecedent
    ("She told me that she had lost her keys.", "by her"),
    # never manufacture double negatives
    ("It is important to remember the rules.", "unimportant"),
    # tense of 'read' is past here
    ("The book that I read was boring.", "is read"),
    # pronoun must not precede the name it refers to
    ("John left because he was tired.", "He was tired, so John"),
]


@pytest.mark.parametrize("src,bad", FORBIDDEN)
def test_forbidden_rewrites(para, src, bad):
    assert not any(bad in r for r in rewrites(para, src))


def test_complex_sentences_have_many_rewrites(para):
    r = para.analyze("Although the committee had carefully reviewed the proposal, "
                     "the board rejected it because the costs were too high.")
    assert r.count > 500
    best = r.best(10)
    assert len(best) == 10 and len({b.text for b in best}) == 10


def test_styles_are_ordered():
    s = "Although the committee had carefully reviewed the proposal, the board rejected it because the costs were too high."
    counts = [Paraphraser(style=st).analyze(s).count for st in ("conservative", "balanced", "creative")]
    assert counts[0] < counts[1] <= counts[2]


def test_disable_rules():
    p = Paraphraser(disabled=["voice"])
    assert not any("by the board" in r for r in rewrites(p, "The board rejected the proposal."))


def test_extra_lexicon():
    p = Paraphraser(extra_lexicon="[nouns]\nproposal > plan*0.1\n")
    assert "The board rejected the plan." in rewrites(p, "The board rejected the proposal.")


def test_sampling_and_ranking_return_distinct_rewrites(para):
    r = para.analyze("The manager quickly reviewed the report before the meeting started.")
    s = r.sample(15, seed=1)
    assert len(s) == len({x.text for x in s}) and r.original not in {x.text for x in s}
    assert all(p.operations for p in r.best(5))
