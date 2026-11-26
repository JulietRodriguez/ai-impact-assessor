"""Assess an AI system against the NIST AI RMF 1.0 Core."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("ai-impact-assessor")
except PackageNotFoundError:  # running from a source checkout without install
    __version__ = "0+unknown"
