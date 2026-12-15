"""Tempo validation shared by the MIDI protocol and public API."""

import math
from numbers import Real


def validate_tempo(tempo: Real) -> Real:
    """Return a finite positive BPM value suitable for a MIDI tempo event."""
    try:
        finite_positive = math.isfinite(float(tempo)) and tempo > 0
    except (OverflowError, TypeError, ValueError):
        finite_positive = False
    if isinstance(tempo, bool) or not isinstance(tempo, Real) or not finite_positive:
        raise ValueError("Tempo must be a finite positive number (BPM)")
    return tempo
