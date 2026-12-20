"""Non-LLM, controlled-English proposition parser and generator."""
from .core import Question, QueryContext, Measurement, Adjunct, Document, Entity, Proposition, UnsupportedText, parse, render, render_entity

__all__ = ["Question", "QueryContext", "Measurement", "Adjunct", "Document", "Entity", "Proposition", "UnsupportedText", "parse", "render", "render_entity", "ParaphraseResult", "paraphrase", "compare_meaning", "RewriteContext", "TogglePolicy", "PragmaticContext", "LexicalPolicy", "lookup_verb", "analyze_verb_form", "inflect_verb", "realize_verb_frame", "decode_verb_frame"]

from .rewording import ParaphraseResult, paraphrase, compare_meaning

from .alternations import RewriteContext

from .rewording.pragmatics import TogglePolicy, PragmaticContext
from .rewording.lexical_checks import LexicalPolicy

from .verb_lexicon import lookup_verb, analyze_verb_form, inflect_verb, realize_verb_frame, decode_verb_frame

from .mutations import AlterationResult, alter_lexical, alter_syntax, lexical_candidates
__all__ += ['AlterationResult', 'alter_lexical', 'alter_syntax', 'lexical_candidates']

from .mutations import lexical_targets
__all__ += ['lexical_targets']

from .structural import rewrite as rewrite_structural
__all__ += ['rewrite_structural']

from .textrewrite import rewrite as rewrite_text
__all__ += ['rewrite_text']

from .rephraser_backend import rephrase, RephraseResult
__all__ += ['rephrase', 'RephraseResult']
