"""Local construction rewriting over lossless token spans; dependency-free."""
from .engine import rewrite, analyze, RewriteResult
__all__ = ['rewrite', 'analyze', 'RewriteResult']
