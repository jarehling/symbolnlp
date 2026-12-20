"""rephraser - a symbolic, rule-based English paraphrase generator."""
from .builder import Config
from .engine import Paraphrase, Paraphraser, Result
from .lexicon import Lexicon

__all__ = ["Paraphraser", "Paraphrase", "Result", "Lexicon", "Config"]
__version__ = "0.1.0"
