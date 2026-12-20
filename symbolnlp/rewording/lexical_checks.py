"""Source-first lexical fidelity gates with optional external evidence providers."""
from collections import Counter
from dataclasses import dataclass
import math
import re
from typing import Callable

QUALITY_NOUNS = {'novel', 'book', 'film', 'story', 'poem', 'report'}
LEXICAL_METHODS = {10, 15, 16, 17, 18, 20, 22, 36}


@dataclass(frozen=True)
class LexicalPolicy:
    wsd: Callable[[str, str], str | None] | None = None
    collocation_score: Callable[[str], float] | None = None
    entailment: Callable[[str, str], bool] | None = None
    require_external: bool = False
    max_collocation_drop: float = 1.0

    def __post_init__(self):
        if type(self.require_external) is not bool or not math.isfinite(self.max_collocation_drop) or self.max_collocation_drop < 0:
            raise ValueError('Invalid lexical policy')
        if any(provider is not None and not callable(provider) for provider in
               (self.wsd, self.collocation_score, self.entailment)):
            raise ValueError('Lexical evidence providers must be callable')


class LexicalAudit:
    def __init__(self, policy=None):
        self.policy = policy or LexicalPolicy()
        self.records = []
        self.attempted = self.accepted = self.rejected = 0
        self.reasons = Counter()
        self.checks = {'source_wsd': 0, 'reverse_wsd': 0, 'collocation': 0, 'entailment': 0}

    def verify(self, source, candidate, *, sense=None):
        if sense is None:
            sense = _changed_core_sense(source, candidate)
        if sense is None:
            return True
        self.attempted += 1
        record = {'local_sense': sense, 'accepted': False, 'external_synset': None,
                  'sense_provider': 'bounded_local_inventory', 'reason': None}
        reason = None
        p = self.policy
        if p.require_external and any(provider is None for provider in (p.wsd, p.collocation_score, p.entailment)):
            reason = 'missing_external_wsd_collocation_or_entailment'
        if reason is None and p.wsd:
            # Always resolve the actual source anew, then the actual candidate.
            a = p.wsd(source, sense)
            self.checks['source_wsd'] += 1
            b = p.wsd(candidate, sense)
            self.checks['reverse_wsd'] += 1
            if not isinstance(a, str) or not a or a != b:
                reason = 'source_reverse_sense_mismatch_or_unresolved'
            else:
                record.update(external_synset=a, sense_provider='caller_wsd')
        if reason is None and p.collocation_score:
            a, b = float(p.collocation_score(source)), float(p.collocation_score(candidate))
            self.checks['collocation'] += 2
            if not all(math.isfinite(v) for v in (a, b)):
                reason = 'invalid_collocation_score'
            elif b < a - p.max_collocation_drop:
                reason = 'collocation_score_drop'
        if reason is None and p.entailment:
            a, b = p.entailment(source, candidate), p.entailment(candidate, source)
            self.checks['entailment'] += 2
            if a is not True or b is not True:
                reason = 'bidirectional_entailment_failed'
        record.update(accepted=reason is None, reason=reason)
        self.accepted += reason is None
        self.rejected += reason is not None
        if reason:
            self.reasons[reason] += 1
        if len(self.records) < 64:
            self.records.append(record)
        return reason is None

    def report(self):
        return {'method': 'source_first_local_sense_and_optional_external_gates',
                'attempted': self.attempted, 'accepted': self.accepted, 'rejected': self.rejected,
                'checks_run': dict(self.checks), 'rejection_reasons': dict(self.reasons), 'strict_external': self.policy.require_external,
                'observed_entailment_rejection_rate': (self.reasons.get('bidirectional_entailment_failed', 0) / (self.checks['entailment'] / 2) if self.checks['entailment'] else None),
                'records': self.records, 'records_omitted': max(0, self.attempted - len(self.records)),
                'scope': 'Legacy synonym checks use local curated frames unless caller WSD is supplied; OEWN verb data are bundled, but no general WSD, LM, or NLI model.',
                'measured_channel_capacity_removed': None, 'held_out_nli_failure_rate': None}


def _changed_core_sense(source, candidate):
    help_forms = r'\b(help(?:s|ed)?|assist(?:s|ed)?|aid(?:s|ed)?|support(?:s|ed)?)\b'
    left, right = re.search(help_forms, source.lower()), re.search(help_forms, candidate.lower())
    if left and right:
        root = lambda word: next(v for v in ('help', 'assist', 'aid', 'support') if word.startswith(v))
        if root(left[0]) != root(right[0]):
            return 'local:help.v.01.assistance'
    quality = r'\b(great|outstanding)\s+(novels?|books?|films?|story|stories|poems?|reports?)\b'
    left, right = re.search(quality, source.lower()), re.search(quality, candidate.lower())
    if left and right and left[1] != right[1]:
        return 'local:great.a.quality'
    return None
