"""Integration for the user-supplied dependency-parse/lattice rephraser.

Generation uses explicit rules. spaCy's statistical parser runs locally.
"""
from dataclasses import asdict, dataclass
from functools import lru_cache
from importlib import import_module
import secrets
import random
import re
from .rewording.artifacts import inspect_surface


@dataclass(frozen=True)
class RephraseResult:
    text: str
    report: dict

    def to_dict(self):
        return asdict(self)


def _implementation():
    # Installed wheel/editable layout and the supplied nested source checkout.
    module = import_module('rephraser')
    if hasattr(module, 'Paraphraser'):
        return module
    return import_module('rephraser.rephraser')


@lru_cache(maxsize=8)
def _engine(style, model, synonyms, disabled, information_requests=False, assumptions=()):
    try:
        return _implementation().Paraphraser(style=style, model=model,
                                            synonyms=synonyms, disabled=disabled, information_requests=information_requests, assumptions=assumptions)
    except (ImportError, OSError) as exc:
        raise RuntimeError('Rephraser needs spaCy and an installed English model. '
                           'Install this project with .[rephraser], then run '
                           'python -m spacy download en_core_web_sm. '
                           f'Underlying error: {exc}') from exc



def _tokens(text):
    return re.findall(r"\w+|[^\w\s]",text.casefold())


def _protected(text):
    return {
        'quoted_text':re.findall(r'"[^"\n]*"|“[^”\n]*”|`[^`]*`',text),
        'identifiers':re.findall(r"\b[A-Za-z]\w*_\w+\b",text),
        'numeric_tokens':re.findall(r'(?<![\w])\d+(?:\.\d+)?(?![\w])',text)}


def _rejections(source,candidate):
    before,after=_protected(source),_protected(candidate)
    reasons=[name+'_changed' for name in before if name!='numeric_tokens' and before[name]!=after[name]]
    if before['numeric_tokens']!=after['numeric_tokens']:
        from rephraser.expansions import _counted_cardinals
        a=_protected(_counted_cardinals(source))['numeric_tokens']
        b=_protected(_counted_cardinals(candidate))['numeric_tokens']
        if a!=b:reasons.append('numeric_tokens_changed')
    doubled=r'\b(?:which|that|who)\s+(?:from|to|in|on|at|with|for|by|under|over|about|through|between|among|during|before|after|of|without|within|against)\s+(?:which|that|who|whom)\b'
    if re.search(doubled,candidate,re.I) and not re.search(doubled,source,re.I):
        reasons.append('duplicated_relative_pronoun')
    stative=r'\b(?:is|are|was|were)\s+containing\b'
    if re.search(stative,candidate,re.I) and not re.search(stative,source,re.I):
        reasons.append('progressive_contain_from_stative_relative')
    return reasons


def _random_paths(count, rng, limit):
    """Lazy Fisher–Yates: sample nonidentity path indices without replacement.

    Memory is bounded by attempts, even for an arbitrarily large lattice.
    """
    remaining = count
    swaps = {}
    for _ in range(min(count, limit)):
        index = rng.randrange(remaining)
        value = swaps.get(index, index)
        remaining -= 1
        swaps[index] = swaps.get(remaining, remaining)
        swaps.pop(remaining, None)
        yield value + 1  # zero is the identity path



def _composed_paths(profile, rng, limit):
    """Prefer more operations, reserving retry attempts for lower-count fallbacks.

    Within each operation-count band, paths are random without replacement.
    Quotas keep a huge failing high-count band from consuming the entire budget.
    """
    bands = sorted((n for n in profile.counts if n > 0), reverse=True)
    iterators = {n: iter(_random_paths(profile.counts[n], rng, limit)) for n in bands}
    remaining = {n: profile.counts[n] for n in bands}
    used = 0
    for i, changes in enumerate(bands):
        quota = max(1, (limit - used) // (len(bands) - i))
        for _ in range(min(remaining[changes], quota, limit - used)):
            index = next(iterators[changes]) - 1
            remaining[changes] -= 1
            used += 1
            yield profile.path_index(changes, index)
    # Spend any budget left by small strata on unexplored high-count paths.
    for changes in bands:
        for _ in range(min(remaining[changes], limit - used)):
            used += 1
            yield profile.path_index(changes, next(iterators[changes]) - 1)


def _checked_candidates(result, text, *, candidates, pool, seed, selection,
                        max_attempts, identity_ok):
    rng = random.SystemRandom() if seed is None else random.Random(seed)
    accepted, rejected, attempts = [], [], []
    info = {'method': selection, 'randomness': 'os_backed' if seed is None else 'seeded_test_only',
            'max_attempts': max_attempts, 'attempted_paths': 0,
            'distinct_texts_checked': 0, 'duplicates_skipped': 0,
            'identity_outputs_skipped': 0, 'rejected': 0, 'accepted': 0}
    if not identity_ok or not len(result.doc):
        info['stop_reason'] = 'identity_reconstruction_failed' if not identity_ok else 'empty_input'
        return accepted, rejected, attempts, info
    if selection == 'composed':
        # Uses the supplied lattice classes, including nested source layouts.
        lattice_module = import_module(type(result.lattice).__module__)
        profile = lattice_module.ChangeProfile(result.lattice)
        proposals = ((path, result.get(path)) for path in _composed_paths(profile, rng, max_attempts))
        info['distribution'] = 'Change-count strata, highest first; random paths within strata, with reserved fallback attempts.'
        info['encoded_operation_counts'] = dict(sorted(profile.counts.items()))
        info['maximum_encoded_operations'] = max(profile.counts, default=0)
        positive_paths = sum(count for n, count in profile.counts.items() if n > 0)
        exhausted = 'path_space_exhausted' if positive_paths <= max_attempts else 'attempt_budget_exhausted'
    elif selection == 'random':
        proposals = ((path, result.get(path)) for path in _random_paths(result.count, rng, max_attempts))
        info['distribution'] = 'Uniform lattice paths without replacement; distinct texts need not be uniform.'
        exhausted = 'path_space_exhausted' if result.count <= max_attempts else 'attempt_budget_exhausted'
    else:
        ranked = result.best(min(max_attempts, max(candidates * 3, candidates)),
                             pool=pool, seed=secrets.randbits(64) if seed is None else seed)
        proposals = ((None, candidate) for candidate in ranked)
        exhausted = 'ranked_pool_exhausted'
    identity_outputs = {text, result.get(0).text}
    seen = set(identity_outputs)
    for path, candidate in proposals:
        info['attempted_paths'] += 1
        entry = {'attempt': info['attempted_paths'], 'path_index': path,
                 'text': candidate.text, 'operations': list(candidate.operations),
                 'operation_count': len(candidate.operations)}
        if candidate.text in seen:
            identity = candidate.text in identity_outputs
            entry['status'] = 'identity' if identity else 'duplicate'
            info['identity_outputs_skipped' if identity else 'duplicates_skipped'] += 1
            attempts.append(entry)
            continue
        seen.add(candidate.text)
        info['distinct_texts_checked'] += 1
        reasons = _rejections(text, candidate.text)
        if reasons:
            entry.update(status='rejected', reasons=reasons)
            rejected.append({'text': candidate.text, 'operations': list(candidate.operations),
                             'reasons': reasons, 'path_index': path})
            info['rejected'] += 1
        else:
            entry['status'] = 'accepted'
            accepted.append({'text': candidate.text, 'operations': list(candidate.operations),
                             'cost': candidate.cost,
                             'ranking_score': candidate.score if selection == 'ranked' else None,
                             'path_index': path, 'operation_count': len(candidate.operations),
                             'distinct_operation_labels': len(set(candidate.operations))})
            info['accepted'] += 1
        attempts.append(entry)
        if len(accepted) == candidates:
            info['stop_reason'] = 'requested_candidates_reached'
            break
    else:
        info['stop_reason'] = exhausted
    if selection == 'composed':
        accepted.sort(key=lambda candidate: -candidate['operation_count'])
        info['selected_operation_count'] = accepted[0]['operation_count'] if accepted else 0
        info['selected_reaches_encoded_maximum'] = bool(accepted) and accepted[0]['operation_count'] == info['maximum_encoded_operations']
    return accepted, rejected, attempts, info


def rephrase(text, *, candidates=5, pool=3000, seed=None, style='balanced',
             model='en_core_web_sm', synonyms=True, disabled=(),
             selection='composed', max_attempts=100, information_requests=False, assumptions=()):
    """Generate multiple alternatives, check each, and retry failures.

    Composed selection prefers compatible multi-operation paths, with random
    choices within change-count strata and lower-count fallbacks. The first passing candidate becomes
    the output in random/ranked modes; composed mode prefers the most changed
    passing alternative collected. Attempts are bounded and duplicate texts are not rechecked.
    Exhaustion returns fewer alternatives, or the exact input if none pass.
    The previous heuristic ordering is available with selection='ranked'.
    """
    if not isinstance(text, str): raise TypeError('text must be a string')
    if type(candidates) is not int or not 1 <= candidates <= 100:
        raise ValueError('candidates must be an integer from 1 through 100')
    if type(pool) is not int or not 1 <= pool <= 100000:
        raise ValueError('pool must be an integer from 1 through 100000')
    if type(max_attempts) is not int or not 1 <= max_attempts <= 100000:
        raise ValueError('max_attempts must be an integer from 1 through 100000')
    if selection not in {'composed', 'random', 'ranked'}: raise ValueError('selection must be composed, random, or ranked')
    if style not in {'conservative','balanced','creative'}: raise ValueError('Unknown style')
    if seed is not None and type(seed) is not int: raise ValueError('seed must be an integer or None')
    disabled = tuple(sorted(set(disabled)))
    if isinstance(assumptions,str):raise ValueError('assumptions must be a list/tuple of named licenses')
    assumptions=tuple(sorted(set(assumptions)))
    engine = _engine(style,model,bool(synonyms),disabled,information_requests,assumptions)
    result = engine.analyze(text)
    identity = result.get(0).text
    identity_tokens_match = _tokens(identity) == _tokens(text)
    unique, rejected, attempts, selection_report = _checked_candidates(
        result, text, candidates=candidates, pool=pool, seed=seed, selection=selection,
        max_attempts=max_attempts, identity_ok=identity_tokens_match)
    output = unique[0]['text'] if unique else text
    return RephraseResult(output,{
        'engine':'supplied_rephraser_v0.1.0', 'changed':output!=text,
        'status':'rewritten' if output!=text else 'unchanged',
        'configuration':{'style':style,'model':model,'synonyms':bool(synonyms),
                         'disabled':list(disabled),'candidate_pool_budget':pool,
                         'requested_candidates':candidates, 'selection':selection,
                         'max_attempts':max_attempts, 'information_requests':information_requests, 'assumptions':list(assumptions)},
        'selection':selection_report, 'attempts':attempts,
        'runtime':{'spacy_version':import_module('spacy').__version__,
                   'model_version':engine.nlp.meta.get('version'),
                   'llm_calls':False,'parser':'local statistical dependency parser'},
        'identity':{'text':identity,'matches_original':identity==text,
                    'tokens_match_ignoring_case_and_spacing':identity_tokens_match},
        'variability':{'nonidentity_lattice_paths':result.count,
                       'interpretation':'Path count, an upper bound on distinct rewrites; not measured channel capacity.',
                       'returned_distinct_candidates':len(unique)},
        'meaning':{'similarity':None,'independently_verified':False,
                   'method':'supplied transformation rules and lexical conditions; ranking costs are not semantic confidence'},
        'candidates':unique, 'rejected_candidates':rejected,
        'acceptance_checks':['identity token reconstruction','quoted/code text','identifier sequence','numeric sequence with registered cardinal-spelling equivalence','selected relative-clause defects'],
        'reason':None if unique else 'identity_token_reconstruction_failed' if not identity_tokens_match else 'no_candidate_passed_checks',
        'surface_artifacts':inspect_surface(text),
        'limitations':['Dependency parsing and rule application can make mistakes.',
                       'Identity reconstruction does not establish equivalence of other paths.',
                       'Acceptance checks detect selected mechanical defects; they do not verify grammar or meaning generally.']})
