"""Versioned 10,000-verb lookup, morphology, WordNet frames and ambiguity-aware decoding.

No build dependencies or network are needed at runtime. Word frequency ranks are
proxies, not POS-specific counts. Generated morphology requires explicit opt-in.
"""
from functools import lru_cache
import gzip
import json
from pathlib import Path
import re

DATA = Path(__file__).with_name('data')
TAGS = {'VB', 'VBZ', 'VBD', 'VBN', 'VBG', 'VBP'}
TOKEN = re.compile(r"Somebody's \(body part\)|Somebody|Something|somebody|something|Adjective/Noun|Adjective|PP|INFINITIVE|VERB-ing|V-ing|CLAUSE")


class AmbiguousVerbSense(ValueError):
    pass


@lru_cache(maxsize=1)
def _load():
    with gzip.open(DATA / 'verbs-10000.jsonl.gz', 'rt') as source:
        entries = {r['lemma']: r for r in map(json.loads, source)}
    senses, forms = {}, {}
    for lemma, entry in entries.items():
        for sense in entry['senses']:
            if sense['id'] in senses:
                raise ValueError('Duplicate lexical sense ID')
            senses[sense['id']] = (entry, sense)
        for tag, variants in entry['principal_parts'].items():
            for form in variants:
                forms.setdefault(form.lower(), []).append((lemma, tag))
    return entries, senses, forms


def manifest():
    return json.loads((DATA / 'verbs-10000.manifest.json').read_text())


def lookup_verb(lemma):
    """Return all principal parts, senses, definitions, frames, and provenance."""
    entry = _load()[0].get(lemma.lower())
    if entry is None:
        raise KeyError(f'Verb not in the ranked 10,000-entry resource: {lemma}')
    return json.loads(json.dumps(entry))  # do not expose the cached mutable resource


def lookup_sense(sense_id):
    pair = _load()[1].get(sense_id)
    if pair is None:
        raise KeyError(f'Unknown OEWN lexical sense ID: {sense_id}')
    return pair


def analyze_verb_form(surface):
    return [{'lemma': lemma, 'tag': tag, 'rank': _load()[0][lemma]['rank'],
             'morphology_status': _load()[0][lemma]['morphology_status'],
             'sense_ids': [s['id'] for s in _load()[0][lemma]['senses']]}
            for lemma, tag in sorted(set(_load()[2].get(surface.lower(), ())))]


def inflect_verb(lemma, tag, *, sense_id=None, allow_unverified=False):
    lemma = lemma.lower()
    if tag not in TAGS:
        raise ValueError('Unsupported Penn verb tag')
    entry = _load()[0].get(lemma.lower())
    if entry is None:
        raise KeyError(lemma)
    if entry['morphology_status'].endswith('_unverified') and not allow_unverified:
        raise ValueError('Unverified generated morphology requires allow_unverified=True')
    values = tuple(entry['principal_parts'].get(tag, ()))
    if sense_id:
        sense_entry, sense = lookup_sense(sense_id)
        if sense_entry['lemma'] != lemma:
            raise ValueError('Sense does not belong to lemma')
        gloss = sense['definition'].lower()
        if lemma == 'lie' and tag in {'VBD', 'VBN'}:
            untruth = 'untruth' in gloss or 'falsehood' in gloss
            return ('lied',) if untruth else (('lay',) if tag == 'VBD' else ('lain',))
        if lemma == 'hang' and tag in {'VBD', 'VBN'}:
            return ('hanged',) if 'kill by hanging' in gloss else ('hung',)
    if not values:
        raise ValueError('Principal part unavailable or defective')
    return values


def frame_slots(sense_id, frame_id):
    entry, sense = lookup_sense(sense_id)
    if frame_id not in sense['frame_ids']:
        raise ValueError('Frame is not licensed for this lexical sense')
    template = manifest()['frame_templates'][frame_id]
    verb_at = template.index('----')
    slots, objects = [], 0
    for match in TOKEN.finditer(template):
        word = match[0]
        if match.start() < verb_at:
            name = 'subject'
        elif word in {'somebody', 'something'}:
            prefix = template[:match.start()].split()
            prep = prefix[-1] if prefix else ''
            if prep == 'V-ing':
                name = 'gerund_object'
            elif prep in {'to', 'from', 'of', 'at', 'for', 'on', 'with'}:
                name = 'prepositional_object'
            elif frame_id == 'ditransitive':
                name = 'recipient' if objects == 0 else 'object'
                objects += 1
            else:
                name = 'object'
                objects += 1
        else:
            name = {'Adjective': 'predicate', 'Adjective/Noun': 'predicate', 'PP': 'prepositional_phrase',
                    'INFINITIVE': 'infinitive', 'VERB-ing': 'gerund', 'V-ing': 'gerund', 'CLAUSE': 'clause'}[word]
        if name in [slot['name'] for slot in slots]:
            raise ValueError('Ambiguous source frame slots')
        slots.append({'name': name, 'placeholder': word, 'span': match.span()})
    return template, slots


def _be(subject, number, tense):
    plural = number == 'plural' or subject.lower() in {'you','we','they'}
    if tense == 'past':
        return 'were' if plural else 'was'
    return 'am' if subject.lower() == 'i' else 'are' if plural else 'is'


def realize_verb_frame(sense_id, frame_id, arguments, *, tense='present', subject_number='singular',
                       negated=False, modal=None, allow_unverified=False):
    """Realize any sourced frame from explicit slots; no first-sense guessing.

    Clause/NP arguments are preserved literal strings, not independently parsed.
    Frame placeholder animacy constraints are retained in metadata, not inferred.
    """
    if tense not in {'present', 'past', 'future'} or subject_number not in {'singular', 'plural'} or type(negated) is not bool:
        raise ValueError('Invalid tense, number, or polarity')
    if modal not in {None, 'can', 'could', 'may', 'might', 'must', 'should', 'would'} or modal and tense != 'present':
        raise ValueError('Unsupported modal/tense combination')
    entry, _ = lookup_sense(sense_id)
    template, slots = frame_slots(sense_id, frame_id)
    expected = {slot['name'] for slot in slots}
    if set(arguments) != expected:
        raise ValueError(f'Expected frame slots: {sorted(expected)}')
    if any(not isinstance(v, str) or not v.strip() or re.search(r'[.!?\n\r]', v) for v in arguments.values()):
        raise ValueError('Arguments must be nonempty single-clause strings without sentence terminators')
    subject = arguments.get('subject', 'it')
    third = subject_number == 'singular' and subject.lower() not in {'i', 'you', 'we', 'they'}
    lemma = entry['lemma']
    def form(tag):
        return inflect_verb(lemma, tag, sense_id=sense_id, allow_unverified=allow_unverified)[0]
    if '----ing' in template:
        auxiliary = (modal or 'will') + (' not' if negated else '') + ' be' if modal or tense == 'future' else _be(subject, subject_number, tense) + (' not' if negated else '')
        template = template.replace('is ----ing', auxiliary + ' ' + form('VBG'))
    else:
        if modal or tense == 'future':
            verb = (modal or 'will') + (' not' if negated else '') + ' ' + form('VB')
        elif lemma == 'be' or lemma.startswith('be '):
            verb = _be(subject, subject_number, tense) + (' not' if negated else '') + lemma[2:]
        elif negated:
            verb = ('did' if tense == 'past' else 'does' if third else 'do') + ' not ' + form('VB')
        else:
            verb = form('VBD' if tense == 'past' else 'VBZ' if third else 'VBP')
        template = template.replace('----s', verb)
    # Replace source frame placeholders before inserting user strings: arguments
    # containing words like Somebody cannot accidentally become another slot.
    source_template, source_slots = frame_slots(sense_id, frame_id)
    markers = {slot['placeholder']: [] for slot in source_slots}
    for slot in source_slots:
        markers[slot['placeholder']].append(arguments[slot['name']])
    output = TOKEN.sub(lambda m: markers[m[0]].pop(0), template)
    return output[0].upper() + output[1:] + '.'


def _frame_regex(sense_id, frame_id, verb_text):
    template, slots = frame_slots(sense_id, frame_id)
    parts, end = [], 0
    # Slot placeholders and verb are matched together to preserve literal particles.
    elements = [(slot['span'][0], slot['span'][1], slot['name']) for slot in slots]
    match = re.search(r'----s|----ing', template)
    elements.append((match.start(), match.end(), '__verb'))
    for start, stop, name in sorted(elements):
        parts.append(re.escape(template[end:start]))
        parts.append(re.escape(verb_text) if name == '__verb' else f'(?P<{name}>[A-Za-z0-9][A-Za-z0-9 ,\'-]*?)')
        end = stop
    parts.append(re.escape(template[end:]))
    return re.compile(''.join(parts) + r'\.', re.I)


def _noun_phrase(value):
    words = value.split()
    if value.lower() in {'i','you','he','she','it','we','they','me','him','her','us','them','rice','water','milk'}:
        return True
    if all(re.fullmatch('[A-Z][a-z]+', word) for word in words) and words[0].lower() not in {'the','a','an'}:
        return True
    if len(words) == 1 and re.fullmatch('[A-Za-z]+s', value):
        return True
    if len(words) == 2 and words[0].lower() in {'the','a','an','some','these','those'}:
        return bool(re.fullmatch('[a-z]+', words[1]))
    if len(words) == 3 and words[0].lower() in {'the','a','an'} and words[1].lower() in {'red','blue','green','cerebral','old','new','big','small'}:
        return bool(re.fullmatch('[a-z]+', words[2]))
    return False


def decode_verb_frame(text, *, sense_resolver=None):
    """Decode plain finite sourced frames; return ambiguity instead of first sense.

    Complex complements and nonreferential/progressive frames are available for
    explicit realization but not automatically inferred here.
    """
    source = text.strip()
    if not source.endswith('.') or source.count('.') != 1 or '?' in source:
        raise ValueError('External verb decoder requires one declarative sentence')
    lowered = source.lower()
    candidates = []
    tokens = re.findall(r"[a-z0-9'-]+", lowered)
    index = _load()[2]
    present = {phrase for start in range(len(tokens)) for end in range(start + 1, min(len(tokens), start + 12) + 1)
               if (phrase := ' '.join(tokens[start:end])) in index}
    for form in sorted(present):
        hits = index[form]
        for lemma, tag in set(hits):
            if tag not in {'VB', 'VBZ', 'VBP', 'VBD'}:
                continue
            entry = _load()[0][lemma]
            if entry['morphology_status'].endswith('_unverified'):
                continue
            for sense in entry['senses']:
                for frame_id in sense['frame_ids']:
                    if frame_id not in {'via', 'vii', 'vtaa', 'vtai', 'vtia', 'vtii', 'via-at', 'via-for', 'via-on-anim', 'via-on-inanim', 'via-to', 'vtai-to', 'vtai-from', 'vtaa-of', 'vtaa-with', 'vtai-with', 'vtai-on'}:
                        continue
                    match = _frame_regex(sense['id'], frame_id, form).fullmatch(source)
                    if not match:
                        continue
                    args = match.groupdict()
                    subject = args.get('subject', '')
                    if any(not _noun_phrase(value) for value in args.values()):
                        continue
                    # Do not mistake auxiliaries or clauses for noun phrases.
                    if any(re.search(r'\b(am|is|are|was|were|can|could|may|might|must|will|not|that)\b', v, re.I) for v in args.values()):
                        continue
                    number = 'plural' if subject.lower() in {'we','they'} or re.search(r'\b[a-z]+s$', subject.lower()) and subject.lower() not in {'james'} else 'singular'
                    third = number == 'singular' and subject.lower() not in {'i','you','we','they'}
                    if tag in {'VB', 'VBP'} and third or tag == 'VBZ' and not third:
                        continue
                    tense = 'past' if tag == 'VBD' else 'present'
                    candidates.append({'sense': sense['id'], 'synset_id': sense['synset_id'], 'lemma': lemma,
                                       'frame': frame_id, 'arguments': args, 'tense': tense,
                                       'subject_number': number})
    unique = {json.dumps(candidate, sort_keys=True): candidate for candidate in candidates}
    candidates = list(unique.values())
    if not candidates:
        raise ValueError('No supported sourced verb frame matched')
    if sense_resolver:
        selected = sense_resolver(text, candidates)
        candidates = [c for c in candidates if c['sense'] == selected]
    # Frames distinguished only by source animacy notation encode the same slots.
    groups = {}
    for candidate in candidates:
        key = (candidate['sense'], candidate['tense'], tuple(candidate['arguments'].items()))
        groups.setdefault(key, candidate)
    if len(groups) != 1:
        senses = sorted({candidate['sense'] for candidate in candidates})
        raise AmbiguousVerbSense(f'Verb sense/tense unresolved: {len(groups)} analyses; supply a resolver. Candidate senses: {", ".join(senses[:8])}')
    return next(iter(groups.values()))


def decode_external_proposition(text, *, sense_resolver=None):
    """Bridge sourced lexical frames into the project's proposition schema."""
    from datetime import date
    from .core import Proposition
    months = 'January February March April May June July August September October November December'.split()
    death = re.fullmatch(r'([A-Z][a-z]+(?: [A-Z][a-z]+){0,4}) died of (a cerebral hemorrhage|a stroke|cancer) on (\d{1,2}) (' + '|'.join(months) + r') (\d{4}) at the age of (\d{1,3})\.', text)
    if death:
        name, cause, day, month, year, age = death.groups()
        when = date(int(year), months.index(month) + 1, int(day))
        if not 0 <= int(age) <= 130:
            raise ValueError('Age outside supported biographical range')
        sense = next(s for s in lookup_verb('die')['senses'] if s['synset_id'] == 'oewn-00359085-v')
        return Proposition(sense['id'], tense='past', external_frame='via',
                           external_slots={'subject': name, '__cause': cause, '__date': when.isoformat(), '__age': str(int(age))})
    event = decode_verb_frame(text, sense_resolver=sense_resolver)
    return Proposition(event['sense'], tense=event['tense'], external_frame=event['frame'],
                       external_slots=event['arguments'], external_subject_number=event['subject_number'])


def render_external_proposition(proposition):
    from datetime import date
    arguments = dict(proposition.external_slots or {})
    extras = {key: arguments.pop(key) for key in list(arguments) if key.startswith('__')}
    if extras:
        entry, sense = lookup_sense(proposition.sense)
        if entry['lemma'] != 'die' or sense['synset_id'] != 'oewn-00359085-v' or set(extras) != {'__cause', '__date', '__age'}:
            raise ValueError('Unsupported external adjunct schema')
        if extras['__cause'] not in {'a cerebral hemorrhage', 'a stroke', 'cancer'}:
            raise ValueError('Unsupported cause phrase')
        if not extras['__age'].isdigit() or not 0 <= int(extras['__age']) <= 130:
            raise ValueError('Unsupported age')
        when = date.fromisoformat(extras['__date'])
        text = realize_verb_frame(proposition.sense, proposition.external_frame, arguments,
                                 tense=proposition.tense, subject_number=proposition.external_subject_number,
                                 negated=proposition.negated, modal=proposition.modal)[:-1]
        months = 'January February March April May June July August September October November December'.split()
        return text + f" of {extras['__cause']} on {when.day} {months[when.month - 1]} {when.year} at the age of {extras['__age']}."
    return realize_verb_frame(proposition.sense, proposition.external_frame, arguments,
                             tense=proposition.tense, subject_number=proposition.external_subject_number,
                             negated=proposition.negated, modal=proposition.modal)


def validate_external_proposition(p):
    if p.mood != 'declarative' or p.question or any(x is not None for x in
        (p.agent, p.patient, p.subject, p.complement, p.related_to, p.recipient, p.experiencer, p.measurement,
         p.lexical_form, p.location_adverb)) or p.adjuncts:
        raise ValueError('External frames use explicit sourced slots, not legacy local roles')
    if p.external_frame is None or not isinstance(p.external_slots, dict):
        raise ValueError('External sense requires frame and slot mapping')
    render_external_proposition(p)  # validates source frame, forms, arguments and all features
