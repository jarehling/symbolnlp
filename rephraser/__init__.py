"""Source-checkout bridge to the supplied package in rephraser/rephraser.

Installed symbolnlp wheels map the rephraser package directly to that inner
folder. This bridge makes the same imports work from the repository root.
"""
from pathlib import Path

__path__.append(str(Path(__file__).with_name('rephraser')))
from .builder import Config
from .engine import Paraphrase, Paraphraser, Result
from .lexicon import Lexicon

__all__ = ['Paraphraser', 'Paraphrase', 'Result', 'Lexicon', 'Config']
__version__ = '0.1.0'
