"""Licensed near-vacuous toggles with asymmetric insertion/deletion checks.

Context is supplied by the trusted caller, not inferred from tense alone. No
SitEnt, dictionary entailment, or NLI provider is silently assumed to exist.
"""
from dataclasses import dataclass, field
from itertools import product
import math
import random
import re
import secrets
from ..core import ADJECTIVES, Document, FORMS, NUMERALS, parse, render, _entity, _third_singular
from .backend import SymbolicBackend

CLASSES = {'A': 'genericity_frequency', 'B': 'discourse_fillers', 'C': 'emphatics',
           'D': 'pleonastic_modifiers', 'E': 'temporal_adverbs', 'F': 'politeness', 'G': 'restatement'}
HIGH_STAKES = {'medical', 'safety', 'legal', 'statistical', 'specification'}
PLEONASMS = {'end result': 'result', 'future plans': 'plans', 'past history': 'history',
             'completely finished': 'finished', 'advance warning': 'warning'}
PREFIXES = {
    'A': ('typically', 'generally', 'usually', 'in general', 'as a rule'),
    'B': ("it's worth noting that", 'it is worth noting that', 'note that',
          'it is important to note that', 'basically', 'essentially'),
    'C': ('indeed', 'in fact', 'actually', 'really'),
    'E': ('currently', 'at present', 'nowadays'),
    'F': ('please', 'kindly', 'if you could'),
    'G': ('in other words', 'that is', 'put differently'),
}


@dataclass(frozen=True)
class PragmaticContext:
    situation: str | None = None
    generic_confidence: float = 0.0
    subject_reading: str | None = None
    definitional: bool | None = None
    taxonomic: bool | None = None
    law_or_specification: bool | None = None
    exceptions_exist: bool | None = None
    contrastive: bool | None = None
    corrective: bool | None = None
    filler_is_emphasis_only: bool | None = None
    emphatic_reading: bool | None = None
    pleonastic_reading: bool | None = None
    temporal_contrast: bool | None = None
    current_time_redundant: bool | None = None
    restatement_licensed: bool | None = None
    frequency_lexemes_equivalent: bool = False
    domains: frozenset[str] = frozenset()

    def __post_init__(self):
        if isinstance(self.domains, str) or any(not isinstance(d, str) or not d for d in self.domains):
            raise ValueError('domains must be a collection of domain names')
        object.__setattr__(self, 'domains', frozenset(self.domains))
        if type(self.frequency_lexemes_equivalent) is not bool:
            raise ValueError('frequency_lexemes_equivalent must be a boolean')
        if self.situation not in {None, 'GENERIC', 'GENERALIZING', 'STATE', 'EVENT'}:
            raise ValueError('Unknown situation label')
        if isinstance(self.generic_confidence, bool) or not math.isfinite(self.generic_confidence) or not 0 <= self.generic_confidence <= 1:
            raise ValueError('generic_confidence must be between zero and one')
        if self.subject_reading not in {None, 'bare_plural', 'definite_generic', 'indefinite_generic', 'specific', 'universal'}:
            raise ValueError('Unknown subject reading')
        for key in ('definitional', 'taxonomic', 'law_or_specification', 'exceptions_exist',
                    'contrastive', 'corrective', 'filler_is_emphasis_only', 'emphatic_reading',
                    'pleonastic_reading', 'temporal_contrast', 'current_time_redundant', 'restatement_licensed'):
            if getattr(self, key) is not None and type(getattr(self, key)) is not bool:
                raise ValueError('Context evidence must be boolean or unknown')


@dataclass(frozen=True)
class TogglePolicy:
    context: PragmaticContext = field(default_factory=PragmaticContext)
    insertion_classes: frozenset[str] = frozenset()
    prefer_delete: bool = True

    def __post_init__(self):
        object.__setattr__(self, 'insertion_classes', frozenset(self.insertion_classes))
        if self.insertion_classes - CLASSES.keys() or not isinstance(self.context, PragmaticContext) or type(self.prefer_delete) is not bool:
            raise ValueError('Invalid toggle policy')


def empty_report():
    return {'method': 'explicit_pragmatic_licenses_v1', 'classes': [
        {'class': c, 'name': name, 'detected': False, 'status': 'not_requested_or_not_present'} for c, name in CLASSES.items()],
        'measured_channel_capacity_removed': None, 'held_out_nli_failure_rate': None,
        'scope': 'Trusted context licenses, not independently inferred implicature equivalence.'}


def _extract(text):
    body = text.strip()
    found = {}
    while True:
        matched = False
        for category, forms in PREFIXES.items():
            for phrase in sorted(forms, key=len, reverse=True):
                match = re.match(re.escape(phrase) + r'(?:,\s*|\s+)', body, re.I)
                if match:
                    if category in found:
                        raise ValueError('Stacked markers in the same toggle class')
                    found[category] = phrase
                    body = body[match.end():]
                    matched = True
                    break
            if matched:
                break
        if not matched:
            break
    # Post-subject adverbs: reject negated scope rather than moving not typically.
    for category in ('A', 'E'):
        phrases = '|'.join(re.escape(p) for p in PREFIXES[category])
        match = re.search(r'\b(' + phrases + r')\s+', body, re.I)
        if match:
            if category in found or re.search(r'\bnot\s*$', body[:match.start()], re.I):
                raise ValueError('Ambiguous or stacked adverb scope')
            found[category] = match[1].lower()
            body = body[:match.start()] + body[match.end():]
    propensity = re.search(r'\b(tend|tends) to (\w+)\b', body, re.I)
    if propensity:
        if 'A' in found:
            raise ValueError('Stacked genericity markers')
        subject = _entity(body[:propensity.start()].split())
        form = FORMS.get(propensity[2].lower())
        if form is None or propensity[2].lower() != form[1][0]:
            raise ValueError('Unsupported propensity complement')
        replacement = form[1][1 if _third_singular(subject) else 0]
        found['A'] = 'tends to'
        body = body[:propensity.start()] + replacement + body[propensity.end():]
    for redundant, bare in PLEONASMS.items():
        match = re.search(r'\b' + re.escape(redundant) + r'\b', body, re.I)
        if match:
            if 'D' in found:
                raise ValueError('Multiple pleonastic sites require separate processing')
            found['D'] = redundant
            body = body[:match.start()] + bare + body[match.end():]
    if body:
        body = body[0].upper() + body[1:]
    return body, found


def _quantitative(text):
    words = '|'.join(NUMERALS)
    return bool(re.search(r'\d|[$%°]|\b(?:' + words + r'|percent|degrees?|quantity|dose)\b', text, re.I))


def _license(category, operation, body, proposition, context, marker=None):
    reasons = []
    specific = (proposition.patient if re.search(r'\bby\b', body, re.I) or
                (proposition.agent is None and proposition.patient is not None) else
                proposition.agent or proposition.subject)
    domains = set(context.domains)
    if re.search(r'\b(patients?|medical|harm|safety|legal|statistical|contract|API|dose)\b', body, re.I):
        domains.add('safety')
    quantity = _quantitative(body)
    if category in {'B', 'C', 'E', 'G'} and proposition.mood != 'declarative':
        reasons.append('assertion_required_for_this_wrapper')
    if category == 'A':
        if context.situation not in {'GENERIC', 'GENERALIZING'} or context.generic_confidence < .9:
            reasons.append('confident_generic_label_required')
        if proposition.mood != 'declarative' or proposition.tense != 'present':
            reasons.append('present_characterizing_assertion_required')
        if specific is None or specific.pronoun or specific.named_instance or not specific.noun:
            reasons.append('specific_or_unresolved_subject')
        else:
            bare = specific.number == 'plural' and specific.determiner is None
            definite = specific.determiner == 'the' and context.subject_reading == 'definite_generic'
            indefinite = specific.determiner in {'a', 'an'} and context.subject_reading == 'indefinite_generic'
            if not (bare or definite or indefinite) or context.subject_reading in {'specific', 'universal'}:
                reasons.append('generic_subject_reading_required')
        if quantity:
            reasons.append('quantity_or_measurement_present')
        if domains & HIGH_STAKES:
            reasons.append('sensitive_domain')
        if proposition.modal or re.search(r'\b(always|often|sometimes|never|usually|typically|generally|tends? to)\b', body, re.I):
            reasons.append('existing_frequency_or_modal')
        if operation == 'insert':
            if context.definitional is not False:
                reasons.append('nondefinitional_evidence_required')
            if context.taxonomic is not False:
                reasons.append('nontaxonomic_evidence_required')
            if context.law_or_specification is not False:
                reasons.append('not_law_or_specification_evidence_required')
            if context.exceptions_exist is not True:
                reasons.append('exceptions_evidence_required')
        elif context.law_or_specification is not False or context.definitional is True or context.taxonomic is True:
            reasons.append('strengthening_risk')
    elif category == 'B':
        if context.filler_is_emphasis_only is not True:
            reasons.append('emphasis_only_reading_required')
        if context.contrastive is not False:
            reasons.append('no_contrast_evidence_required')
    elif category == 'C':
        if context.emphatic_reading is not True:
            reasons.append('emphatic_not_literal_reading_required')
        if context.corrective is not False:
            reasons.append('no_correction_evidence_required')
    elif category == 'D':
        if context.pleonastic_reading is not True:
            reasons.append('head_entails_modifier_evidence_required')
    elif category == 'E':
        if proposition.tense != 'present' or proposition.mood != 'declarative':
            reasons.append('present_assertion_required')
        if context.temporal_contrast is not False or context.current_time_redundant is not True:
            reasons.append('no_temporal_contrast_and_redundancy_evidence_required')
    elif category == 'F':
        if proposition.mood != 'imperative' and not (proposition.question and proposition.question.target == 'selection'):
            reasons.append('request_required')
    elif category == 'G':
        if context.restatement_licensed is not True:
            reasons.append('restatement_context_required')
    return reasons


def _decorate(text, present):
    result = text
    for category, marker in reversed(tuple(present.items())):
        if category == 'D':
            bare = PLEONASMS[marker]
            result = re.sub(r'\b' + re.escape(bare) + r'\b', marker, result, count=1, flags=re.I)
        elif category == 'F':
            if result.startswith('What are '):
                result = 'Tell me ' + result[len('What are '):].removesuffix('?') + '.'
            result = marker.capitalize() + (', ' if marker == 'if you could' else ' ') + _lower_clause(result)
        elif category == 'A' and marker == 'tends to':
            # Propensity is preserved, never silently converted to frequency.
            document = parse(result)
            p = document.propositions[0]
            base = FORMS[next(t.lower() for t in result.split() if t.lower() in FORMS)][1][0]
            subject = render_entity_for_prop(p)
            rest = result[len(subject):].lstrip().split(' ', 1)
            result = subject + (' tends to ' if _third_singular(p.agent) else ' tend to ') + base + (' ' + rest[1] if len(rest) > 1 else '')
        else:
            result = marker.capitalize() + (' ' if marker.endswith(' that') else ', ') + _lower_clause(result)
    return result


def render_entity_for_prop(p):
    from ..core import render_entity
    subject = render_entity(p.agent)
    return subject[0].upper() + subject[1:]


def _lower_clause(text):
    try:
        p = parse(text).propositions[0]
        entity = p.agent or p.subject
        if entity and ((entity.text and not entity.noun) or entity.pronoun == 'i'):
            return text
    except ValueError:
        pass
    return text[0].lower() + text[1:]


def rewrite_pragmatics(text, *, base_report, policy=None, lexical_audit=None,
                       candidates=16, seed=None, verifier=None):
    from .semantics import compare_meaning
    policy = policy or TogglePolicy()
    report = dict(base_report)
    evidence = empty_report()
    from ..core import split_sentences
    try:
        units = split_sentences(text)
    except ValueError:
        return None  # Standard pipeline segmentation reports malformed punctuation.
    if len(units) > 1:
        markers = [p for group in PREFIXES.values() for p in group] + list(PLEONASMS) + ['tend to', 'tends to']
        if not policy.insertion_classes and not any(re.search(r'\b' + re.escape(marker) + r'\b', text, re.I) for marker in markers):
            return None
        return _rewrite_passage(units, text=text, base_report=base_report, policy=policy,
                                lexical_audit=lexical_audit, candidates=candidates, seed=seed, verifier=verifier)

    try:
        body, found = _extract(text)
    except ValueError as exc:
        report.update(near_vacuous={**evidence, 'failure': str(exc)},
                      coverage={'complete': False, 'reason': 'Unresolved marker scope'}, variability=None, meaning=None)
        return 'unsupported', None, report
    if not found and not policy.insertion_classes:
        return None
    try:
        space = SymbolicBackend(lexical_audit=lexical_audit).analyze(body)
    except ValueError as exc:
        report.update(near_vacuous={**evidence, 'failure': str(exc)},
                      coverage={'complete': False, 'reason': 'Toggle body outside supported grammar'}, variability=None, meaning=None)
        return 'unsupported', None, report
    desired = set(found) | set(policy.insertion_classes)
    options, rows, blocked = [], [], False
    for category in CLASSES:
        row = {'class': category, 'name': CLASSES[category], 'detected': category in found,
               'insertion_requested': category in policy.insertion_classes}
        if category not in desired:
            rows.append({**row, 'status': 'not_requested_or_not_present'})
            continue
        delete_reasons = _license(category, 'delete', body, space.source, policy.context, found.get(category)) if category in found else []
        insert_reasons = _license(category, 'insert', body, space.source, policy.context) if category in policy.insertion_classes else []
        if category == 'D':
            eligible = [full for full, bare in PLEONASMS.items() if re.search(r'\b' + re.escape(bare) + r'\b', body, re.I)]
            if not eligible:
                insert_reasons.append('no_entailed_pleonastic_head')
        else:
            eligible = list(PREFIXES[category])
        if category == 'A' and not policy.context.frequency_lexemes_equivalent:
            eligible = ['typically']
        if category == 'E':
            eligible = ['currently', 'at present']
        choices = [None]
        if category in found and delete_reasons:
            blocked = True
            choices = [found[category]]
        elif category in found and not policy.prefer_delete:
            # Retain source lexeme unless equivalence is specifically licensed.
            choices += eligible if category == 'A' and policy.context.frequency_lexemes_equivalent else [found[category]]
        elif category in policy.insertion_classes and not insert_reasons and category not in found:
            choices += eligible
        row.update(status='blocked' if delete_reasons or insert_reasons else 'licensed',
                   deletion_reasons=delete_reasons, insertion_reasons=insert_reasons,
                   choices=['absent' if v is None else v for v in choices])
        rows.append(row)
        options.append((category, choices))
    evidence['classes'] = rows
    evidence['prefer_delete'] = policy.prefer_delete
    evidence['context_source'] = 'trusted_caller; no classifier or dictionary entailment inferred'
    report['near_vacuous'] = evidence
    accepted, nli_calls, nli_rejections = {}, 0, 0
    if blocked:
        # An unknown scope is not repaired by moving the marker or paraphrasing
        # underneath it. The body was decoded, but preserve the full input.
        accepted[text] = {'core': 'retained', 'toggle_classes': []}
    else:
        upper_bound = len(space.variants) * math.prod(len(values) for _, values in options)
        if upper_bound > 4096:
            raise ValueError('Pragmatic candidate space exceeds 4096 combinations')
        for variant, selected in product(space.variants, product(*(values for _, values in options))):
            # Generic/frequency scope is tied to the grammatical subject. Do
            # not combine a licensed toggle with active/passive subject changes.
            if 'A' in desired and (bool(re.search(r'\bby\b', body, re.I)) != bool(re.search(r'\bby\b', variant.text, re.I))):
                continue
            present = {category: value for (category, _), value in zip(options, selected) if value is not None}
            candidate = _decorate(variant.text, present)
            try:
                decoded_body, decoded_markers = _extract(candidate)
                decoded = parse(decoded_body).propositions[0]
                if not compare_meaning(space.source, decoded).exact_match:
                    continue
                if set(decoded_markers) != set(present):
                    continue
            except ValueError:
                continue
            if verifier is not None and candidate != text:
                forward, reverse = verifier(text, candidate), verifier(candidate, text)
                nli_calls += 2
                if forward is not True or reverse is not True:
                    nli_rejections += 1
                    continue
            accepted[candidate] = {'core': variant.choices, 'toggle_classes': dict(present)}
    evidence.update(external_entailment_calls=nli_calls, entailment_rejected_candidates=nli_rejections,
                    observed_entailment_rejection_rate=nli_rejections / (nli_calls / 2) if nli_calls else None)
    if not accepted:
        report['lexical_substitution'] = lexical_audit.report() if lexical_audit else base_report['lexical_substitution']
        report.update(coverage={'complete': False, 'reason': 'All pragmatic candidates rejected'},
                      variability=None, meaning=None)
        return 'unsupported', None, report
    rng = secrets.SystemRandom() if seed is None else random.Random(seed)
    choices = sorted(accepted)
    sampled = rng.sample(choices, min(candidates, len(choices)))
    output = rng.choice(sampled)
    axis_values = {}
    if not blocked:
        for metadata in accepted.values():
            for name, value in metadata['core']:
                axis_values.setdefault(name, set()).add(value)
            for category in desired:
                axis_values.setdefault('toggle_' + category, set()).add(metadata['toggle_classes'].get(category, 'absent'))
    actual_parameters = [{'parameter': name, 'values': sorted(values)} for name, values in sorted(axis_values.items()) if len(values) > 1]
    report['backend'] = 'licensed_pragmatic_envelope_v1'
    report['coverage'] = {'complete': True, 'sentences': 1, 'scope': 'decoded marker envelope and controlled body', 'failures': []}
    report['selection'] = {**report['selection'], 'candidates_sampled': len(sampled),
                            'unchanged_rendering_excluded': False,
                            'method': 'uniform_sample_then_uniform_selection_over_verified_envelopes'}
    report['variability'] = {
        'choice_parameters': len(actual_parameters), 'parameters': actual_parameters,
        'distinct_renderings': str(len(choices)), 'log2_distinct_renderings': math.log2(len(choices)),
        'axes_are_independent': False, 'count_scope': 'Deduplicated licensed envelope/body combinations.',
    }
    report['meaning'] = {'method': 'structural_body_plus_explicit_pragmatic_licenses', 'score': 1.0,
                          'all_propositions_match': None, 'general_semantic_similarity': None,
                          'scope': 'Body fields verified; implicature/register changes licensed by caller.',
                          'external_entailment_evaluated': nli_calls > 0, 'nli_evaluated': False}
    evidence.update(external_entailment_calls=nli_calls, entailment_rejected_candidates=nli_rejections,
                    output_equivalence_claim='conditional_on_licenses', position_policy='prefix when licensed; otherwise source frozen')
    if lexical_audit:
        report['lexical_substitution'] = lexical_audit.report()
    return ('unchanged' if output == text else 'reworded'), output, report


def _rewrite_passage(units, *, text, base_report, policy, lexical_audit, candidates, seed, verifier):
    if len(units) > 1000:
        raise ValueError('At most 1000 sentences for pragmatic rewriting')
    rng = secrets.SystemRandom() if seed is None else random.Random(seed)
    outputs, unit_reports, counts, parameters = [], [], [], []
    for index, unit in enumerate(units):
        result = rewrite_pragmatics(unit, base_report=base_report, policy=policy,
                                   lexical_audit=lexical_audit, candidates=candidates,
                                   seed=None if seed is None else rng.getrandbits(128), verifier=verifier)
        if result is None:
            try:
                space = SymbolicBackend(lexical_audit=lexical_audit).analyze(unit)
            except ValueError as exc:
                report = dict(base_report)
                report.update(coverage={'complete': False, 'failed_sentence': index + 1, 'reason': str(exc)},
                              variability=None, meaning=None, near_vacuous={**empty_report(), 'unit_reports': unit_reports})
                return 'unsupported', None, report
            selected = rng.choice(space.variants)
            outputs.append(selected.text)
            counts.append(len(space.variants))
            parameters.extend({'sentence': index + 1, 'parameter': name, 'values': list(values)} for name, values in space.parameters)
            unit_reports.append({'classes': empty_report()['classes'], 'body_only': True})
        else:
            status, output, report = result
            unit_reports.append(report['near_vacuous'])
            if output is None:
                report['near_vacuous']['unit_reports'] = unit_reports[:-1]
                report['coverage']['failed_sentence'] = index + 1
                return status, None, report
            outputs.append(output)
            counts.append(int(report['variability']['distinct_renderings']))
            parameters.extend({**parameter, 'sentence': index + 1} for parameter in report['variability']['parameters'])
    output = ' '.join(outputs)
    total = math.prod(counts)
    report = dict(base_report)
    report['backend'] = 'licensed_pragmatic_passage_v1'
    report['coverage'] = {'complete': True, 'sentences': len(units), 'scope': 'ordered decoded envelopes and controlled bodies', 'failures': []}
    report['selection'] = {**report['selection'], 'method': 'independent_uniform_licensed_sentence_sampling'}
    summary = []
    for category in CLASSES:
        sites = [(index + 1, next(row for row in unit['classes'] if row['class'] == category))
                 for index, unit in enumerate(unit_reports)]
        relevant = [(index, row) for index, row in sites if row['status'] != 'not_requested_or_not_present']
        statuses = {row['status'] for _, row in relevant}
        summary.append({'class': category, 'name': CLASSES[category],
                        'detected': any(row.get('detected', False) for _, row in sites),
                        'status': next(iter(statuses)) if len(statuses) == 1 else 'mixed' if statuses else 'not_requested_or_not_present',
                        'sentences': [index for index, _ in relevant]})
    report['near_vacuous'] = {**empty_report(), 'classes': summary, 'unit_reports': unit_reports,
                              'context_source': 'caller context applies to each sentence; no contextual facts inferred'}
    report['variability'] = {'choice_parameters': len(parameters), 'parameters': parameters,
                             'distinct_renderings': str(total), 'per_sentence_renderings': counts,
                             'log2_distinct_renderings': math.log2(total), 'axes_are_independent': False,
                             'count_scope': 'Product of deduplicated licensed sentence-envelope counts; order fixed.'}
    report['meaning'] = {'method': 'sentence_local_structural_fields_and_pragmatic_licenses', 'score': 1.0,
                          'general_semantic_similarity': None, 'nli_evaluated': False,
                          'scope': 'Encoded sentence bodies and explicit caller licenses; discourse equivalence not inferred.'}
    if lexical_audit:
        report['lexical_substitution'] = lexical_audit.report()
    return ('unchanged' if output == text else 'reworded'), output, report
