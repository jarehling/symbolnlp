"""Source-preserving symbolic rewriting; no statistical models or network calls."""
from .engine import analyze_clause, rewrite, RewriteResult

__all__ = ['analyze_clause', 'rewrite', 'RewriteResult']
