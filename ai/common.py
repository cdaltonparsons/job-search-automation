"""Shared Claude settings and helpers used by every module in ai/ (and digest.py)."""
from collections.abc import Iterable

# One place to change models when new ones ship.
# FAST: high-volume, simple tasks (scoring, extraction, digest). Thinking is turned off for these.
# SMART: low-volume, quality-sensitive tasks (cover letters, gap analysis, the search agent).
FAST_MODEL = "claude-haiku-5-5"
SMART_MODEL = "claude-opus-5-5"

# Opus 5.5 can decline a request via its safety classifiers (stop_reason == "refusal").
# With these two settings the API automatically re-runs a declined request on a fallback model.
FALLBACK_BETAS = ["server-side-fallback-2026-07-01"]
FALLBACKS = "default"


def response_text(content: Iterable) -> str:
    """Return the text of the first text block in a response's content.

    Current models can put thinking (or fallback) blocks before the answer,
    so content[0] is no longer guaranteed to be the text.
    """
    return next((block.text for block in content if block.type == "text"), "")
