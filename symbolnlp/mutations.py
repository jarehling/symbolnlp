"""Explicit meaning-changing V4/V5 operations. Offline, with no model calls."""
from dataclasses import dataclass, asdict, replace
from functools import lru_cache
import gzip
import json
from pathlib import Path
import random
import re
from .core import Document, Entity, parse, render, render_entity, VERBS, INTRANSITIVE, split_sentences
from .verb_lexicon import analyze_verb_form, inflect_verb


@dataclass(frozen=True)
class AlterationResult:
    status: str
    text: str | None
    operation: str
    details: dict

    def to_dict(self):
        return asdict(self)


@lru_cache(maxsize=1)
def _lexicon():
    with gzip.open(Path(__file__).with_name('data') / 'mutation-lexicon.json.gz', 'rt') as f:
        data = json.load(f)
    members, children = {}, {}
    for sid, s in data['senses'].items():
        members.setdefault(s['synset'], []).append(sid)
    for sid, s in data['synsets'].items():
        for parent in s['parents']:
            children.setdefault(parent, []).append(sid)
    return data, members, children


def lexical_candidates(lemma, relation, *, sense_id=None, pos=None):
    """Sense-labeled relations, not a claim of contextual interchangeability.

    A sibling shares a direct hypernym, excluding the source synset. Antonyms
    are direct lexical antonyms; no invented antonyms or transitive inference.
    """
    if relation not in {'synonym', 'antonym', 'sibling'}:
        raise ValueError('relation must be synonym, antonym, or sibling')
    data, members, children = _lexicon()
    senses, synsets = data['senses'], data['synsets']
    sources = [(sid, s) for sid, s in senses.items()
               if s['lemma'].lower() == lemma.lower() and (pos is None or s['pos'] == pos)
               and (sense_id is None or sid == sense_id)]
    if sense_id and not sources:
        raise ValueError('Source sense does not belong to the specified lemma/POS')
    result = []
    for sid, s in sources:
        if relation == 'antonym':
            targets = s['antonyms']
        elif relation == 'synonym':
            targets = members[s['synset']]
        else:
            siblings = {child for parent in synsets[s['synset']]['parents']
                        for child in children.get(parent, ()) if child != s['synset']}
            targets = [t for synset in sorted(siblings) for t in members.get(synset, ())]
        for target in sorted(set(targets)):
            t = senses.get(target)
            if t and t['lemma'].lower() != lemma.lower() and t['pos'] == s['pos']:
                result.append({'source_sense': sid, 'target_sense': target,
                               'lemma': t['lemma'], 'pos': t['pos'],
                               'definition': synsets[t['synset']]['definition'],
                               'relation': relation})
    return result



@lru_cache(maxsize=1)
def _lemma_index():
    index = {}
    for sid, s in _lexicon()[0]['senses'].items():
        index.setdefault(s['lemma'].lower(), []).append(sid)
    return index


def lexical_targets(text):
    """Identify dictionary spans with all possible senses, without guessing WSD.

    Overlapping spans are retained. Lemma matches cover all WordNet POS;
    inflected verb matches additionally use the bundled 10,000-verb table.
    """
    tokens = list(re.finditer(r"[\w]+(?:[-'][\w]+)*", text))
    found = []
    for i, start in enumerate(tokens):
        for end in tokens[i:]:
            surface = text[start.start():end.end()]
            if len(surface) > 100:
                break
            senses = set(_lemma_index().get(surface.lower(), ()))
            analyses = analyze_verb_form(surface)
            for a in analyses:
                senses.update(a['sense_ids'])
            if senses:
                found.append({'target':surface, 'span':[start.start(),end.end()],
                              'sense_ids':sorted(senses), 'verb_analyses':analyses})
    return found


def alter_lexical(text, *, target, relation, sense_id=None, replacement=None,
                  occurrence=None, pos=None, tag=None, seed=None):
    """Replace one exact lexical span in any string, leaving all other bytes intact.

    Caller specifies source sense when ambiguous and may specify a target lemma.
    Inflected verbs use dictionary morphology; other targets must be lemma forms.
    """
    if not target or not isinstance(text, str):
        raise ValueError('Nonempty target and string text required')
    matches = list(re.finditer(r'(?<!\w)' + re.escape(target) + r'(?!\w)', text, re.I))
    if not matches:
        return AlterationResult('unsupported', None, 'lexical', {'reason': 'Target not found'})
    if occurrence is None and len(matches) != 1:
        return AlterationResult('ambiguous', None, 'lexical', {'reason': 'Specify zero-based occurrence', 'occurrences': len(matches)})
    index = 0 if occurrence is None else occurrence
    if type(index) is not int or not 0 <= index < len(matches):
        raise ValueError('Invalid occurrence')
    lemma = target.lower()
    if pos == 'v' or tag:
        analyses = [a for a in analyze_verb_form(target) if tag is None or a['tag'] == tag]
        if sense_id:
            analyses = [a for a in analyses if sense_id in a['sense_ids']]
        choices = {(a['lemma'], a['tag']) for a in analyses}
        # VB and VBP have the same lexical realization.
        choices = {(l, 'VB' if t == 'VBP' else t) for l, t in choices}
        if len(choices) != 1:
            return AlterationResult('ambiguous', None, 'lexical', {'reason': 'Specify source sense and verb tag'})
        lemma, tag = next(iter(choices))
        pos = 'v'
    candidates = lexical_candidates(lemma, relation, sense_id=sense_id, pos=pos)
    # Include senses with no matching relation: absence of candidates is not WSD.
    data = _lexicon()[0]
    all_sources = {sid for sid, s in data['senses'].items() if s['lemma'].lower() == lemma
                   and (pos is None or pos == s['pos'])}
    if sense_id is None and len(all_sources) > 1:
        return AlterationResult('ambiguous', None, 'lexical', {'reason': 'Specify source sense', 'sense_ids': sorted(all_sources)})
    if replacement:
        candidates = [c for c in candidates if c['lemma'].lower() == replacement.lower()]
    viable = []
    for c in candidates:
        surface = c['lemma']
        if tag:
            try:
                surface = inflect_verb(surface, tag, sense_id=c['target_sense'])[0]
            except (ValueError, KeyError):
                continue
        viable.append((c, surface))
    if not viable:
        return AlterationResult('unsupported', None, 'lexical', {'reason': 'No sourced relation with supported morphology'})
    c, surface = (random.Random(seed) if seed is not None else random.SystemRandom()).choice(viable)
    m = matches[index]
    original = m.group()
    if original.isupper():
        surface = surface.upper()
    elif original[0].isupper():
        surface = surface[0].upper() + surface[1:]
    output = text[:m.start()] + surface + text[m.end():]
    return AlterationResult('ok', output, 'lexical', {**c, 'span': [m.start(), m.end()],
        'candidate_count': len(viable), 'meaning_preservation': 'not_assessed',
        'contextual_fit': 'caller_review_required', 'source': 'Open English WordNet 2025'})


def alter_syntax(text, *, operation, value=None, sentence=0, role='agent', permutation=None):
    """Edit a specified proposition; no heuristic string substitution on parse failure."""
    allowed = {'negation', 'number', 'voice', 'tense', 'person', 'order'}
    if operation not in allowed:
        raise ValueError('Unknown syntactic operation')
    try:
        doc = parse(text, normalize=False)
        propositions = list(doc.propositions)
        if type(sentence) is not int or not 0 <= sentence < len(propositions):
            raise ValueError('Invalid zero-based sentence index')
        p = propositions[sentence]
        voices = ['passive' if re.search(r'\b(?:am|is|are|was|were|be)\b.*\bby\b', s, re.I) else 'active' for s in split_sentences(text)]
        structure = voices[sentence]
        if operation == 'order' and permutation is not None:
            if sorted(permutation) != list(range(len(propositions))) or any(type(i) is not int for i in permutation):
                raise ValueError('permutation must contain every proposition index once')
            propositions = [propositions[i] for i in permutation]
            voices = [voices[i] for i in permutation]
        elif operation == 'negation':
            if value not in {None, 'insert', 'remove', 'toggle'}:
                raise ValueError('Negation value must be insert, remove, or toggle')
            p = replace(p, negated=not p.negated if value in {None, 'toggle'} else value == 'insert')
        elif operation == 'tense':
            if value not in {'past', 'present', 'future'}:
                raise ValueError('Tense must be past, present, or future')
            if p.modal:
                raise ValueError('Modal tense alteration requires a resolved modal reading')
            p = replace(p, tense=value)
        elif operation == 'voice':
            if value not in {'active', 'passive'}:
                raise ValueError('Voice must be active or passive')
            if p.sense not in VERBS or p.sense in INTRANSITIVE or p.agent is None or p.patient is None or p.mood != 'declarative':
                raise ValueError('Voice requires a supported declarative transitive with explicit agent and patient')
            structure = value
        elif operation in {'number', 'person'}:
            if role not in {'agent', 'patient', 'subject', 'recipient', 'related_to', 'complement', 'experiencer'}:
                raise ValueError('Unknown entity role')
            e = getattr(p, role)
            if e is None or e.variable:
                raise ValueError('Role must identify a concrete entity')
            if operation == 'person':
                if value not in {'i', 'you', 'he', 'she', 'it', 'we', 'they'}:
                    raise ValueError('Person value must specify a subject pronoun lemma')
                e = Entity(pronoun=value, number='plural' if value in {'we', 'they'} else 'singular')
            else:
                if value not in {'singular', 'plural'}:
                    raise ValueError('Number must be singular or plural')
                if e.mass or e.nominalized_adjective or e.named_instance or not (e.noun or e.pronoun):
                    raise ValueError('Number requires a supported count noun or pronoun')
                if e.pronoun:
                    pairs = {'i':'we', 'we':'i', 'he':'they', 'she':'they', 'it':'they'}
                    if e.number != value:
                        if e.pronoun not in pairs:
                            raise ValueError('Specify person explicitly for ambiguous pronoun number')
                        e = Entity(pronoun=pairs[e.pronoun], number=value)
                else:
                    det = e.determiner
                    det = ({'a':None, 'an':None, 'this':'these', 'that':'those'}.get(det, det)
                           if value == 'plural' else {'these':'this', 'those':'that'}.get(det, det))
                    e = replace(e, text=None, number=value, determiner=det,
                                quantity=(1 if value == 'singular' else 2) if e.quantity is not None else None)
            p = replace(p, **{role:e})
        elif operation == 'order':
            if value != 'swap_roles' or p.agent is None or p.patient is None or p.sense not in VERBS or p.sense in INTRANSITIVE:
                raise ValueError('Order requires permutation or value=swap_roles on a supported transitive')
            p = replace(p, agent=p.patient, patient=p.agent)
        if not (operation == 'order' and permutation is not None):
            propositions[sentence] = p
        # Render individually: a requested voice applies only to the chosen sentence.
        outputs = [render(Document((q,)), vocabulary='preserve',
                          structure=(structure if i == sentence and operation != 'order' else voices[i])) for i,q in enumerate(propositions)]
        output = ' '.join(outputs)
        return AlterationResult('ok', output, operation, {'sentence':sentence, 'role':role,
            'value':value, 'permutation':permutation, 'changed':output != text,
            'meaning_preservation':'not_assessed', 'scope':'bounded symbolic grammar'})
    except (ValueError, KeyError, TypeError) as exc:
        return AlterationResult('unsupported', None, operation, {'reason':str(exc)})
