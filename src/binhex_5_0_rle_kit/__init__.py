"""BinHex 5.0 run-length encoding decoder.

This package exposes the public decoder API.  Importing the package is
side-effect free; the only thing available is :func:`decode`.
"""

from .core import RLEError, decode

__all__ = ["decode", "RLEError"]
