"""
Native Roman Numeral Parser for Chord Progressions.

This module replaces music21 for Roman numeral chord analysis,
providing a lightweight implementation for common chord progressions.

Supports:
- Major chords: I, II, III, IV, V, VI, VII
- Minor chords: i, ii, iii, iv, v, vi, vii
- Diminished: vii°, viio, dim
- Seventh chords: V7, I7, ii7, etc.
- Half-diminished: viiø7, viiø
"""

import re
from typing import Dict, List
from dataclasses import dataclass
from enum import Enum

from midigen.theory.scale import Scale


class ChordQuality(Enum):
    """Chord quality types."""
    MAJOR = "major"
    MINOR = "minor"
    DIMINISHED = "diminished"
    AUGMENTED = "augmented"
    DOMINANT_7 = "dominant_7"
    MAJOR_7 = "major_7"
    MINOR_7 = "minor_7"
    DIMINISHED_7 = "diminished_7"
    HALF_DIMINISHED_7 = "half_diminished_7"


# Semitones from root for each scale degree in major scale
# Degree: 1=0, 2=2, 3=4, 4=5, 5=7, 6=9, 7=11
MAJOR_SCALE_SEMITONES = {
    1: 0,   # I (C in C major)
    2: 2,   # II (D in C major)
    3: 4,   # III (E in C major)
    4: 5,   # IV (F in C major)
    5: 7,   # V (G in C major)
    6: 9,   # VI (A in C major)
    7: 11,  # VII (B in C major)
}

# Natural minor scale semitones (relative to major)
# Same as major but with flat 3, 6, 7
MINOR_SCALE_SEMITONES = {
    1: 0,   # i (A in A minor)
    2: 2,   # ii (B in A minor)
    3: 3,   # III (C in A minor) - flat 3
    4: 5,   # iv (D in A minor)
    5: 7,   # v (E in A minor)
    6: 8,   # VI (F in A minor) - flat 6
    7: 10,  # VII (G in A minor) - flat 7
}


def _steps_to_degree_semitones(steps: List[int]) -> Dict[int, int]:
    """Turn a 7-step interval pattern into {degree: semitones from tonic}."""
    out = {1: 0}
    acc = 0
    for degree, step in enumerate(steps[:6], start=2):
        acc += step
        out[degree] = acc
    return out


# Scale-degree semitone tables for every supported key mode.
MODE_SEMITONES: Dict[str, Dict[int, int]] = {
    "major": _steps_to_degree_semitones(Scale.MAJOR_INTERVALS),
    "ionian": _steps_to_degree_semitones(Scale.IONIAN_INTERVALS),
    "dorian": _steps_to_degree_semitones(Scale.DORIAN_INTERVALS),
    "phrygian": _steps_to_degree_semitones(Scale.PHRYGIAN_INTERVALS),
    "lydian": _steps_to_degree_semitones(Scale.LYDIAN_INTERVALS),
    "mixolydian": _steps_to_degree_semitones(Scale.MIXOLYDIAN_INTERVALS),
    "minor": _steps_to_degree_semitones(Scale.MINOR_INTERVALS),
    "natural_minor": _steps_to_degree_semitones(Scale.MINOR_INTERVALS),
    "aeolian": _steps_to_degree_semitones(Scale.AEOLIAN_INTERVALS),
    "locrian": _steps_to_degree_semitones(Scale.LOCRIAN_INTERVALS),
    "harmonic_minor": _steps_to_degree_semitones(Scale.HARMONIC_MINOR_INTERVALS),
    "melodic_minor": _steps_to_degree_semitones(Scale.MELODIC_MINOR_INTERVALS),
}


def normalize_mode(key_mode: str) -> str:
    """Normalise a mode name ('Harmonic Minor' -> 'harmonic_minor').

    Raises:
        ValueError: If the mode is not one of MODE_SEMITONES.
    """
    if not isinstance(key_mode, str):
        raise ValueError(f"Key mode must be a string, got {key_mode!r}")
    name = re.sub(r"[\s\-]+", "_", key_mode.strip().lower())
    if name not in MODE_SEMITONES:
        raise ValueError(
            f"Unknown key mode {key_mode!r}. Supported: {', '.join(sorted(MODE_SEMITONES))}"
        )
    return name


def get_mode_semitones(key_mode: str) -> Dict[int, int]:
    """Return {scale degree (1-7): semitones above the tonic} for a key mode.

    Raises:
        ValueError: If the mode is unknown.
    """
    return dict(MODE_SEMITONES[normalize_mode(key_mode)])

# Chord intervals (semitones from root)
CHORD_INTERVALS = {
    ChordQuality.MAJOR: [0, 4, 7],           # Root, M3, P5
    ChordQuality.MINOR: [0, 3, 7],           # Root, m3, P5
    ChordQuality.DIMINISHED: [0, 3, 6],      # Root, m3, d5
    ChordQuality.AUGMENTED: [0, 4, 8],       # Root, M3, A5
    ChordQuality.DOMINANT_7: [0, 4, 7, 10],  # Root, M3, P5, m7
    ChordQuality.MAJOR_7: [0, 4, 7, 11],     # Root, M3, P5, M7
    ChordQuality.MINOR_7: [0, 3, 7, 10],     # Root, m3, P5, m7
    ChordQuality.DIMINISHED_7: [0, 3, 6, 9], # Root, m3, d5, d7
    ChordQuality.HALF_DIMINISHED_7: [0, 3, 6, 10],  # Root, m3, d5, m7
}

# Note name to semitone offset from C
NOTE_TO_SEMITONE = {
    'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11,
}

# Accidental adjustments
ACCIDENTAL_ADJUSTMENT = {
    '#': 1, '♯': 1,
    'b': -1, '♭': -1,
    '': 0,
}


@dataclass
class ParsedRomanNumeral:
    """Parsed Roman numeral information."""
    degree: int                    # Scale degree (1-7)
    quality: ChordQuality          # Chord quality
    is_uppercase: bool             # True if uppercase (originally major)
    accidental: str                # '', '#', or 'b' for root alteration
    original: str                  # Original string


def parse_roman_numeral(numeral: str) -> ParsedRomanNumeral:
    """
    Parse a Roman numeral string into its components.

    Args:
        numeral: Roman numeral string (e.g., 'I', 'V7', 'vi', 'vii°')

    Returns:
        ParsedRomanNumeral with degree, quality, and other info.

    Raises:
        ValueError: If the numeral cannot be parsed.
    """
    original = numeral
    numeral = numeral.strip()

    if not numeral:
        raise ValueError("Empty Roman numeral")

    # Check for accidentals at the start (e.g., bVII, #IV)
    accidental = ''
    if numeral[0] in '#♯':
        accidental = '#'
        numeral = numeral[1:]
    elif numeral[0] in 'b♭':
        accidental = 'b'
        numeral = numeral[1:]

    # Extract the Roman numeral part (before any modifiers)
    # Pattern: Roman numeral, then optional modifiers (°, o, dim, 7, maj7, etc.)
    match = re.match(r'^([IiVv]+)(.*)', numeral)
    if not match:
        raise ValueError(f"Cannot parse Roman numeral: {original}")

    rn_part = match.group(1)
    modifier = match.group(2)

    # Determine if uppercase (major) or lowercase (minor)
    is_uppercase = rn_part[0].isupper()

    # Convert to degree
    rn_upper = rn_part.upper()
    degree_map = {
        'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7
    }

    degree = degree_map.get(rn_upper)
    if degree is None:
        raise ValueError(f"Invalid Roman numeral: {rn_part}")

    # Determine quality from case and modifiers
    quality = _determine_quality(is_uppercase, modifier, degree)

    return ParsedRomanNumeral(
        degree=degree,
        quality=quality,
        is_uppercase=is_uppercase,
        accidental=accidental,
        original=original
    )


def _determine_quality(is_uppercase: bool, modifier: str, degree: int) -> ChordQuality:
    """
    Determine chord quality from case and modifier.

    Args:
        is_uppercase: True if Roman numeral was uppercase
        modifier: Modifier string (e.g., '7', '°', 'dim', 'maj7')
        degree: Scale degree (1-7), used for default quality

    Returns:
        ChordQuality enum value.
    """
    modifier = modifier.lower().strip()

    # Handle diminished symbols
    if modifier in ('°', 'o', 'dim'):
        return ChordQuality.DIMINISHED

    # Handle diminished seventh (°7, o7, dim7)
    if modifier in ('°7', 'o7', 'dim7'):
        return ChordQuality.DIMINISHED_7

    # Handle half-diminished (ø, ø7)
    if modifier in ('ø', 'ø7', 'ø7'):
        return ChordQuality.HALF_DIMINISHED_7

    # Handle seventh chords
    if '7' in modifier:
        if 'maj7' in modifier or 'maj' in modifier:
            return ChordQuality.MAJOR_7
        elif is_uppercase:
            # Uppercase + 7 = dominant 7 (e.g., V7)
            return ChordQuality.DOMINANT_7
        else:
            # Lowercase + 7 = minor 7 (e.g., ii7)
            return ChordQuality.MINOR_7

    # Handle augmented
    if modifier in ('+', 'aug'):
        return ChordQuality.AUGMENTED

    # Default: uppercase = major, lowercase = minor
    if is_uppercase:
        return ChordQuality.MAJOR
    else:
        return ChordQuality.MINOR


def _key_pitch_class(key_name: str) -> int:
    """Pitch class (0-11) of a key name like 'C', 'F#', 'Bb'. Raises ValueError if invalid."""
    if not isinstance(key_name, str) or not key_name.strip():
        raise ValueError(f"Invalid key name: {key_name!r}")
    name = key_name.strip()
    letter = name[0].upper()
    accidental = name[1:]
    if letter not in NOTE_TO_SEMITONE or accidental not in ACCIDENTAL_ADJUSTMENT:
        raise ValueError(f"Invalid key name: {key_name!r}")
    return (NOTE_TO_SEMITONE[letter] + ACCIDENTAL_ADJUSTMENT[accidental]) % 12


def get_root_pitch(key_name: str, key_mode: str, degree: int, accidental: str = '') -> int:
    """
    Get the pitch class of the root note for a scale degree.

    Args:
        key_name: Key name (e.g., 'C', 'F#', 'Bb')
        key_mode: 'major', 'minor', any church mode ('ionian', 'dorian',
            'phrygian', 'lydian', 'mixolydian', 'aeolian', 'locrian'),
            'natural_minor', 'harmonic_minor' or 'melodic_minor'
            (case-insensitive; spaces/hyphens are treated as underscores).
        degree: Scale degree (1-7)
        accidental: Optional accidental ('#' or 'b') to apply to root

    Returns:
        Pitch class 0-11 of the root (add 12*(octave+1) for a MIDI pitch).

    Raises:
        ValueError: On an unknown key name, key mode or degree.
    """
    base_pitch = _key_pitch_class(key_name)
    scale_semitones = MODE_SEMITONES[normalize_mode(key_mode)]
    if degree not in scale_semitones:
        raise ValueError(f"Scale degree must be 1-7, got {degree!r}")
    if accidental not in ACCIDENTAL_ADJUSTMENT:
        raise ValueError(f"Invalid accidental: {accidental!r}")

    return (base_pitch + scale_semitones[degree] + ACCIDENTAL_ADJUSTMENT[accidental]) % 12


def get_chord_pitches(
    key_name: str,
    key_mode: str,
    numeral: str,
    octave: int = 4
) -> List[int]:
    """
    Get MIDI pitches for a Roman numeral chord.

    This replicates the behavior of the original music21-based implementation:
    - All notes are forced to the specified octave (matching the original behavior
      where note names are extracted without octave and looked up in the target octave)
    - Note: Original code had a bug where accidentals were stripped. This implementation
      preserves them for correctness, but the octave behavior matches.

    Args:
        key_name: Key name (e.g., 'C', 'G', 'F#')
        key_mode: Key mode ('major' or 'minor')
        numeral: Roman numeral (e.g., 'I', 'V7', 'vi')
        octave: Base octave for the chord (default 4)

    Returns:
        List of MIDI pitch numbers for the chord.
    """
    parsed = parse_roman_numeral(numeral)

    # Get root pitch class (0-11)
    root_pitch_class = get_root_pitch(key_name, key_mode, parsed.degree, parsed.accidental)

    # Get chord intervals
    intervals = CHORD_INTERVALS.get(parsed.quality, [0, 4, 7])

    # Build pitches - match original behavior where ALL notes are in the specified octave
    # The original code extracts note names from music21 and looks them up in KEY_MAP
    # at the specified octave, effectively forcing all notes to the same octave
    # regardless of proper voice leading.
    # MIDI: C4 = 60, so octave N starts at (N+1)*12
    base_midi = (octave + 1) * 12  # MIDI pitch for C in the octave

    pitches = []
    for interval in intervals:
        # Calculate pitch class for this chord tone
        pitch_class = (root_pitch_class + interval) % 12
        # Force to the specified octave (matching original behavior)
        pitch = base_midi + pitch_class
        pitches.append(pitch)

    return pitches


def get_note_names_for_pitches(pitches: List[int]) -> List[str]:
    """
    Convert MIDI pitches to note names (for debugging/testing).

    Args:
        pitches: List of MIDI pitch numbers.

    Returns:
        List of note names (e.g., ['C4', 'E4', 'G4']).
    """
    pitch_to_name = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    names = []
    for pitch in pitches:
        octave = pitch // 12 - 1  # MIDI octave convention
        note = pitch_to_name[pitch % 12]
        names.append(f"{note}{octave}")
    return names
