from rephraser.morphology import (compare, finite, indefinite_article, plural, pronoun_case,
                                  verb_form)


def test_regular_and_irregular_verbs():
    assert verb_form("stop", "past") == "stopped"
    assert verb_form("visit", "past") == "visited"
    assert verb_form("prefer", "ger") == "preferring"
    assert verb_form("make", "ger") == "making"
    assert verb_form("die", "ger") == "dying"
    assert verb_form("buy", "pastpart") == "bought"
    assert verb_form("try", "pres3") == "tries"
    assert verb_form("carry out", "past") == "carried out"


def test_agreement():
    assert finite("be", "present", 3, "sg") == "is"
    assert finite("be", "past", 3, "pl") == "were"
    assert finite("be", "present", 1, "sg") == "am"
    assert finite("have", "present", 3, "sg") == "has"
    assert finite("go", "present", 3, "sg") == "goes"


def test_nouns_adjectives_articles_pronouns():
    assert plural("analysis") == "analyses"
    assert plural("city") == "cities"
    assert compare("big", "cmp") == "bigger"
    assert compare("expensive", "cmp") == "more expensive"
    assert compare("happy", "cmp") == "happier"
    assert indefinite_article("hour") == "an"
    assert indefinite_article("university") == "a"
    assert indefinite_article("FBI") == "an"
    assert pronoun_case("he", "acc") == "him"
    assert pronoun_case("me", "nom") == "I"
