"""Rule-based English morphology: inflection, agreement, articles, pronoun case.

Everything here is symbolic: irregular tables plus orthographic rules.
"""
from __future__ import annotations

import re
from typing import Optional, Tuple

VOWELS = set("aeiou")

# base -> (past, past participle)
_IRREGULAR_SRC = """
arise arose arisen; awake awoke awoken; be was been; bear bore borne; beat beat beaten;
become became become; begin began begun; bend bent bent; bet bet bet; bid bid bid;
bind bound bound; bite bit bitten; bleed bled bled; blow blew blown; break broke broken;
breed bred bred; bring brought brought; broadcast broadcast broadcast; build built built;
burst burst burst; buy bought bought; cast cast cast; catch caught caught;
choose chose chosen; cling clung clung; come came come; cost cost cost; creep crept crept;
cut cut cut; deal dealt dealt; dig dug dug; do did done; draw drew drawn; drink drank drunk;
drive drove driven; eat ate eaten; fall fell fallen; feed fed fed; feel felt felt;
fight fought fought; find found found; flee fled fled; fling flung flung; fly flew flown;
forbid forbade forbidden; forecast forecast forecast; foresee foresaw foreseen;
forget forgot forgotten; forgive forgave forgiven; freeze froze frozen; get got gotten;
give gave given; go went gone; grind ground ground; grow grew grown; hang hung hung;
have had had; hear heard heard; hide hid hidden; hit hit hit; hold held held; hurt hurt hurt;
keep kept kept; kneel knelt knelt; know knew known; lay laid laid; lead led led;
leave left left; lend lent lent; let let let; lie lay lain; light lit lit; lose lost lost;
make made made; mean meant meant; meet met met; mislead misled misled;
mistake mistook mistaken; misunderstand misunderstood misunderstood;
overcome overcame overcome; oversee oversaw overseen; overtake overtook overtaken;
pay paid paid; prove proved proven; put put put; quit quit quit; read read read;
rebuild rebuilt rebuilt; rewrite rewrote rewritten; rid rid rid; ride rode ridden;
ring rang rung; rise rose risen; run ran run; say said said; see saw seen; seek sought sought;
sell sold sold; send sent sent; set set set; sew sewed sewn; shake shook shaken; shed shed shed;
shine shone shone; shoot shot shot; show showed shown; shrink shrank shrunk; shut shut shut;
sing sang sung; sink sank sunk; sit sat sat; sleep slept slept; slide slid slid;
speak spoke spoken; speed sped sped; spend spent spent; spin spun spun; spit spat spat;
split split split; spread spread spread; spring sprang sprung; stand stood stood;
steal stole stolen; stick stuck stuck; sting stung stung; strike struck struck;
strive strove striven; swear swore sworn; sweep swept swept; swim swam swum;
swing swung swung; take took taken; teach taught taught; tear tore torn; tell told told;
think thought thought; throw threw thrown; thrust thrust thrust; understand understood understood;
undergo underwent undergone; undertake undertook undertaken; upset upset upset;
uphold upheld upheld; wake woke woken; wear wore worn; weave wove woven; weep wept wept;
win won won; wind wound wound; withdraw withdrew withdrawn; withhold withheld withheld;
withstand withstood withstood; write wrote written; outdo outdid outdone; redo redid redone;
undo undid undone; overhear overheard overheard; offset offset offset; input input input;
"""
IRREGULAR_VERBS = {}
for _entry in _IRREGULAR_SRC.replace("\n", " ").split(";"):
    _p = _entry.split()
    if len(_p) == 3:
        IRREGULAR_VERBS[_p[0]] = (_p[1], _p[2])

# Verbs (2+ syllables) whose final consonant doubles: prefer -> preferred
DOUBLE_FINAL = set("""
admit commit compel confer control deter embed emit equip excel expel incur infer
occur omit patrol permit prefer propel rebel recur refer regret repel submit transfer
transmit upset acquit allot abhor concur forbid forget begin outrun outwit
""".split())

PRESENT_3SG = {"be": "is", "have": "has", "do": "does", "go": "goes"}


def _syllables(word: str) -> int:
    w = word.lower()
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups)
    if w.endswith("e") and not w.endswith(("le", "ee", "ye")) and n > 1:
        n -= 1
    return max(n, 1)


def _cvc(word: str) -> bool:
    """Consonant-vowel-consonant ending (stop, plan, but not need/show)."""
    w = word.lower()
    if len(w) < 3:
        return False
    a, b, c = w[-3], w[-2], w[-1]
    if c in VOWELS or c in "wxy" or b not in VOWELS:
        return False
    if a in VOWELS:
        # "qu" acts as a consonant cluster: quit, quiz
        return w[-4:-2] == "qu" if len(w) >= 4 else False
    return True


def _should_double(word: str) -> bool:
    if word in DOUBLE_FINAL:
        return True
    return _cvc(word) and _syllables(word) == 1


def _split_multi(lemma: str) -> Tuple[str, str]:
    """'carry out' -> ('carry', ' out')"""
    if " " in lemma:
        head, rest = lemma.split(" ", 1)
        return head, " " + rest
    return lemma, ""


def _past_regular(v: str) -> str:
    if v.endswith("e"):
        return v + "d"
    if v.endswith("y") and len(v) > 1 and v[-2] not in VOWELS:
        return v[:-1] + "ied"
    if v.endswith("c"):
        return v + "ked"  # panic -> panicked
    if _should_double(v):
        return v + v[-1] + "ed"
    return v + "ed"


def _gerund(v: str) -> str:
    if v in ("be", "see", "flee", "agree", "free", "dye", "hoe", "toe", "eye"):
        return v + "ing"
    if v.endswith("ie"):
        return v[:-2] + "ying"
    if v.endswith("ee") or v.endswith("ye") or v.endswith("oe"):
        return v + "ing"
    if v.endswith("e") and len(v) > 2:
        return v[:-1] + "ing"
    if v.endswith("c"):
        return v + "king"
    if _should_double(v):
        return v + v[-1] + "ing"
    return v + "ing"


def _third_sg(v: str) -> str:
    if v in PRESENT_3SG:
        return PRESENT_3SG[v]
    if v.endswith(("s", "sh", "ch", "x", "z", "o")):
        return v + "es"
    if v.endswith("y") and len(v) > 1 and v[-2] not in VOWELS:
        return v[:-1] + "ies"
    return v + "s"


def verb_form(lemma: str, form: str) -> str:
    """form: base | pres3 | past | pastpart | ger"""
    head, rest = _split_multi(lemma)
    h = head.lower()
    if form == "base":
        out = h
    elif form == "pres3":
        out = _third_sg(h)
    elif form == "past":
        out = IRREGULAR_VERBS[h][0] if h in IRREGULAR_VERBS else _past_regular(h)
    elif form == "pastpart":
        out = IRREGULAR_VERBS[h][1] if h in IRREGULAR_VERBS else _past_regular(h)
    elif form == "ger":
        out = _gerund(h)
    else:
        raise ValueError(form)
    return out + rest


def finite(lemma: str, tense: str, person: int, number: str) -> str:
    """Finite verb form agreeing with a subject."""
    if lemma == "be":
        if tense == "past":
            return "was" if number == "sg" and person in (1, 3) else "were"
        if number == "sg" and person == 1:
            return "am"
        return "is" if number == "sg" and person == 3 else "are"
    if tense == "past":
        return verb_form(lemma, "past")
    if number == "sg" and person == 3:
        return verb_form(lemma, "pres3")
    return verb_form(lemma, "base")


TAG_TO_FORM = {"VB": "base", "VBP": "base", "VBZ": "pres3", "VBD": "past",
               "VBN": "pastpart", "VBG": "ger"}

# --------------------------------------------------------------------------- nouns
_IRREG_PLURAL = {
    "man": "men", "woman": "women", "child": "children", "person": "people",
    "mouse": "mice", "foot": "feet", "tooth": "teeth", "goose": "geese", "ox": "oxen",
    "analysis": "analyses", "crisis": "crises", "thesis": "theses", "basis": "bases",
    "hypothesis": "hypotheses", "diagnosis": "diagnoses", "phenomenon": "phenomena",
    "criterion": "criteria", "medium": "media", "datum": "data", "life": "lives",
    "knife": "knives", "wife": "wives", "leaf": "leaves", "half": "halves",
    "wolf": "wolves", "shelf": "shelves", "thief": "thieves", "loaf": "loaves",
    "calf": "calves", "self": "selves", "hero": "heroes", "potato": "potatoes",
    "tomato": "tomatoes", "echo": "echoes", "veto": "vetoes", "sheep": "sheep",
    "fish": "fish", "deer": "deer", "series": "series", "species": "species",
    "aircraft": "aircraft", "staff": "staff", "kid": "kids", "people": "people",
}


def plural(noun: str) -> str:
    head, rest = noun, ""
    if " " in noun:  # "staff member" -> pluralise last word
        head_parts = noun.split(" ")
        return " ".join(head_parts[:-1] + [plural(head_parts[-1])])
    n = head.lower()
    if n in _IRREG_PLURAL:
        return _IRREG_PLURAL[n] + rest
    if n.endswith(("s", "sh", "ch", "x", "z")):
        return n + "es"
    if n.endswith("y") and len(n) > 1 and n[-2] not in VOWELS:
        return n[:-1] + "ies"
    return n + "s"


# ---------------------------------------------------------------------- adjectives
_IRREG_COMP = {
    "good": ("better", "best"), "bad": ("worse", "worst"), "far": ("farther", "farthest"),
    "little": ("less", "least"), "many": ("more", "most"), "much": ("more", "most"),
    "well": ("better", "best"),
}
_FORCE_MORE = {"afraid", "aware", "alive", "alone", "real", "right", "wrong", "fun",
               "tired", "bored", "pleased", "worried", "famous", "modern", "recent",
               "correct", "complete", "exact", "certain", "honest", "careful",
               "expensive", "difficult", "important", "dangerous", "pleasant", "polite"}


def compare(adj: str, degree: str) -> str:
    """degree: 'cmp' or 'sup'.  Returns 'taller' / 'more expensive'."""
    a = adj.lower()
    if a in _IRREG_COMP:
        return _IRREG_COMP[a][0 if degree == "cmp" else 1]
    suffix = "er" if degree == "cmp" else "est"
    word = "more" if degree == "cmp" else "most"
    if " " in a or "-" in a or a in _FORCE_MORE:
        return f"{word} {a}"
    syl = _syllables(a)
    if syl == 1:
        if a.endswith("e"):
            return a + suffix[1:]
        if _cvc(a):
            return a + a[-1] + suffix
        return a + suffix
    if syl == 2 and a.endswith("y") and a[-2] not in VOWELS:
        return a[:-1] + "i" + suffix
    if syl == 2 and a.endswith(("ow", "le", "er")) and a not in ("proper", "eager"):
        return (a + suffix[1:]) if a.endswith("e") else (a + suffix)
    return f"{word} {a}"


def adverb_from_adj(adj: str) -> Optional[str]:
    a = adj.lower()
    special = {"good": "well", "fast": "fast", "hard": "hard", "early": "early",
               "late": "late", "close": "closely", "public": "publicly"}
    if a in special:
        return special[a]
    if a.endswith("ic"):
        return a + "ally"
    if a.endswith("le") and len(a) > 3 and a[-3] not in VOWELS:
        return a[:-1] + "y"
    if a.endswith("y") and len(a) > 2 and a[-2] not in VOWELS:
        return a[:-1] + "ily"
    if a.endswith("ll"):
        return a + "y"
    if a.endswith("ue"):
        return a[:-1] + "ly"
    return a + "ly"


# -------------------------------------------------------------------- inflect-like
def inflect_like(lemma: str, tag: str) -> str:
    """Inflect ``lemma`` to match a Penn Treebank tag."""
    if tag in TAG_TO_FORM:
        return verb_form(lemma, TAG_TO_FORM[tag])
    if tag in ("NNS", "NNPS"):
        return plural(lemma)
    if tag in ("JJR", "RBR"):
        return compare(lemma, "cmp")
    if tag in ("JJS", "RBS"):
        return compare(lemma, "sup")
    return lemma


# ------------------------------------------------------------------------ articles
_AN_EXCEPT_PREFIX = ("uni", "use", "usu", "ute", "uti", "ufo", "eu", "ewe", "one", "once",
                     "ura", "uro", "uk")
_AN_SILENT_H = ("hour", "honest", "honor", "honour", "heir")
_AN_LETTERS = set("aefhilmnorsx")


def indefinite_article(next_word: str) -> str:
    w = next_word.strip("\"'“‘(")
    if not w:
        return "a"
    if w[0].isdigit():
        m = re.match(r"\d+", w)
        num = m.group(0) if m else w
        if num.startswith("8") or num in ("11", "18") or (num.startswith(("11", "18")) and len(num) in (4, 5)):
            return "an"
        return "a"
    if len(w) > 1 and w.isupper() and w.isalpha():  # acronym: an FBI agent
        return "an" if w[0].lower() in _AN_LETTERS else "a"
    lw = w.lower()
    if lw.startswith(_AN_SILENT_H):
        return "an"
    if lw.startswith(_AN_EXCEPT_PREFIX):
        return "a"
    return "an" if lw[0] in VOWELS else "a"


# ---------------------------------------------------------------------- pronouns
NOM_TO_ACC = {"i": "me", "he": "him", "she": "her", "we": "us", "they": "them",
              "who": "whom", "you": "you", "it": "it"}
ACC_TO_NOM = {v: k for k, v in NOM_TO_ACC.items() if k not in ("you", "it")}
ACC_TO_NOM.update({"you": "you", "it": "it"})

PRONOUN_FEATS = {
    "i": (1, "sg"), "me": (1, "sg"), "we": (1, "pl"), "us": (1, "pl"),
    "you": (2, "pl"), "he": (3, "sg"), "him": (3, "sg"), "she": (3, "sg"),
    "her": (3, "sg"), "it": (3, "sg"), "they": (3, "pl"), "them": (3, "pl"),
    "this": (3, "sg"), "that": (3, "sg"), "these": (3, "pl"), "those": (3, "pl"),
    "one": (3, "sg"), "someone": (3, "sg"), "somebody": (3, "sg"), "everyone": (3, "sg"),
    "everybody": (3, "sg"), "anyone": (3, "sg"), "anybody": (3, "sg"), "nobody": (3, "sg"),
    "something": (3, "sg"), "everything": (3, "sg"), "nothing": (3, "sg"),
    "anything": (3, "sg"), "each": (3, "sg"), "either": (3, "sg"), "neither": (3, "sg"),
    "all": (3, "pl"), "both": (3, "pl"), "many": (3, "pl"), "several": (3, "pl"),
    "few": (3, "pl"), "others": (3, "pl"), "some": (3, "pl"), "most": (3, "pl"),
}


def pronoun_case(word: str, case: str) -> str:
    """Convert a personal pronoun to 'nom' or 'acc' case, preserving 'I'."""
    lw = word.lower()
    table = NOM_TO_ACC if case == "acc" else ACC_TO_NOM
    out = table.get(lw, lw)
    return "I" if out == "i" else out


REFLEXIVES = {"myself", "yourself", "himself", "herself", "itself", "ourselves",
              "yourselves", "themselves", "oneself"}
