"""
Native Roman Numeral Parser for Chord Progressions.

This module replaces music21 for Roman numeral chord analysis,
providing a lightweight implementation for common chord progressions.

Supports:
- Major chords: I, II, III, IV, V, VI, VII
- Minor chords: i, ii, iii, iv, v, vi, vii
- Root accidentals: bVII, #IV (also ♭/♯)
- Diminished: vii°, viio, viidim; diminished 7th: vii°7, viio7, viidim7
- Half-diminished: viiø, viiø7
- Augmented: V+, Vaug; augmented 7th: V+7, Vaug7; augmented major 7th: I+maj7
- Sevenths: V7 (dominant), ii7 (minor), Imaj7 / IM7 / IΔ7 / IΔ (major),
  imaj7 (minor-major)
- Sixths: I6 (major 6th), ii6 (minor 6th) -- an added sixth, NOT a
  figured-bass first inversion
- Extensions: V9, Imaj9, ii9, V11, Imaj11, ii11, V13, Imaj13, ii13
- Suspensions: Isus2, IVsus4, Vsus (= sus4), V7sus4, V7sus, V9sus4
- Added tones: Iadd9, iiadd9, IVadd11, iadd11

Anything else (alterations like V7b9, slash/secondary chords like V/V,
figured-bass inversions like I64/V65) raises ValueError instead of being
silently reduced to a triad.

Key modes: major, minor, the seven church modes, natural/harmonic/melodic minor.
"""

import re
from typing import Dict, List, Optional, Tuple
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
    MINOR_MAJOR_7 = "minor_major_7"
    AUGMENTED_7 = "augmented_7"
    AUGMENTED_MAJOR_7 = "augmented_major_7"
    MAJOR_6 = "major_6"
    MINOR_6 = "minor_6"
    DOMINANT_9 = "dominant_9"
    MAJOR_9 = "major_9"
    MINOR_9 = "minor_9"
    DOMINANT_11 = "dominant_11"
    MAJOR_11 = "major_11"
    MINOR_11 = "minor_11"
    DOMINANT_13 = "dominant_13"
    MAJOR_13 = "major_13"
    MINOR_13 = "minor_13"
    SUS2 = "sus2"
    SUS4 = "sus4"
    DOMINANT_7_SUS4 = "dominant_7_sus4"
    DOMINANT_9_SUS4 = "dominant_9_sus4"
    ADD9 = "add9"
    MINOR_ADD9 = "minor_add9"
    ADD11 = "add11"
    MINOR_ADD11 = "minor_add11"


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
    ChordQuality.MINOR_MAJOR_7: [0, 3, 7, 11],
    ChordQuality.AUGMENTED_7: [0, 4, 8, 10],
    ChordQuality.AUGMENTED_MAJOR_7: [0, 4, 8, 11],
    ChordQuality.MAJOR_6: [0, 4, 7, 9],
    ChordQuality.MINOR_6: [0, 3, 7, 9],
    ChordQuality.DOMINANT_9: [0, 4, 7, 10, 14],
    ChordQuality.MAJOR_9: [0, 4, 7, 11, 14],
    ChordQuality.MINOR_9: [0, 3, 7, 10, 14],
    ChordQuality.DOMINANT_11: [0, 4, 7, 10, 14, 17],
    ChordQuality.MAJOR_11: [0, 4, 7, 11, 14, 17],
    ChordQuality.MINOR_11: [0, 3, 7, 10, 14, 17],
    ChordQuality.DOMINANT_13: [0, 4, 7, 10, 14, 17, 21],
    ChordQuality.MAJOR_13: [0, 4, 7, 11, 14, 17, 21],
    ChordQuality.MINOR_13: [0, 3, 7, 10, 14, 17, 21],
    ChordQuality.SUS2: [0, 2, 7],
    ChordQuality.SUS4: [0, 5, 7],
    ChordQuality.DOMINANT_7_SUS4: [0, 5, 7, 10],
    ChordQuality.DOMINANT_9_SUS4: [0, 5, 7, 10, 14],
    ChordQuality.ADD9: [0, 4, 7, 14],
    ChordQuality.MINOR_ADD9: [0, 3, 7, 14],
    ChordQuality.ADD11: [0, 4, 7, 17],
    ChordQuality.MINOR_ADD11: [0, 3, 7, 17],
}

# ChordQuality -> key in midigen.composition.chord.CHORD_TYPES (where one exists).
# Plain strings so the theory layer doesn't import the composition layer.
CHORD_TYPE_NAMES: Dict[ChordQuality, str] = {
    ChordQuality.MAJOR: "major_triad",
    ChordQuality.MINOR: "minor_triad",
    ChordQuality.DIMINISHED: "diminished",
    ChordQuality.AUGMENTED: "augmented",
    ChordQuality.DOMINANT_7: "dominant_seventh",
    ChordQuality.MAJOR_7: "major_seventh",
    ChordQuality.MINOR_7: "minor_seventh",
    ChordQuality.DIMINISHED_7: "diminished_seventh",
    ChordQuality.HALF_DIMINISHED_7: "half_diminished_seventh",
    ChordQuality.AUGMENTED_7: "augmented_seventh",
    ChordQuality.AUGMENTED_MAJOR_7: "augmented_major_seventh",
    ChordQuality.MAJOR_6: "major_sixth",
    ChordQuality.MINOR_6: "minor_sixth",
    ChordQuality.DOMINANT_9: "dominant_ninth",
    ChordQuality.MAJOR_9: "major_ninth",
    ChordQuality.MINOR_9: "minor_ninth",
    ChordQuality.DOMINANT_11: "dominant_eleventh",
    ChordQuality.MAJOR_11: "major_eleventh",
    ChordQuality.MINOR_11: "minor_eleventh",
    ChordQuality.DOMINANT_13: "dominant_thirteenth",
    ChordQuality.MAJOR_13: "major_thirteenth",
    ChordQuality.MINOR_13: "minor_thirteenth",
    ChordQuality.SUS2: "sus2",
    ChordQuality.SUS4: "sus4",
    ChordQuality.ADD9: "add9",
    ChordQuality.MINOR_ADD9: "minor_add9",
    ChordQuality.ADD11: "add11",
}

_QUALITY_BY_INTERVALS: Dict[Tuple[int, ...], ChordQuality] = {
    tuple(ivs): q for q, ivs in CHORD_INTERVALS.items()
}

# Modifier grammar after the numeral, in this order (each part optional):
#   quality symbol  ° | o | dim | ø | Ø | + | aug
#   major-7 marker  maj | M | Δ | △
#   extension       6 | 7 | 9 | 11 | 13
#   suspension      sus | sus2 | sus4      (bare sus = sus4)
#   added tone      add9 | add11
_MODIFIER_RE = re.compile(
    r"^(?P<qual>°|o|dim|ø|Ø|\+|aug)?"
    r"(?P<maj>maj|M|Δ|△)?"
    r"(?P<ext>13|11|9|7|6)?"
    r"(?P<sus>sus[24]?)?"
    r"(?P<add>add(?:9|11))?$"
)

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

    @property
    def intervals(self) -> Tuple[int, ...]:
        """Semitone intervals above the root, ascending (e.g. (0, 4, 7, 10, 14) for V9)."""
        return tuple(CHORD_INTERVALS[self.quality])

    @property
    def chord_type(self) -> Optional[str]:
        """Matching key in midigen.composition.chord.CHORD_TYPES, or None if there isn't one."""
        return CHORD_TYPE_NAMES.get(self.quality)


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
    Determine chord quality from numeral case and modifier.

    Args:
        is_uppercase: True if Roman numeral was uppercase
        modifier: Modifier after the numeral (e.g. '7', '°', 'maj9', 'sus4', 'add9')
        degree: Scale degree (1-7). Unused; kept for signature compatibility.

    Returns:
        ChordQuality enum value.

    Raises:
        ValueError: If the modifier isn't recognised, or describes a chord with no
            ChordQuality (alterations like 'b9'/'#11', '/V', figured bass '64').
    """
    raw = modifier
    # Case-fold word tokens (MAJ7 -> maj7) but keep a bare 'M' (major-7 marker).
    normalized = re.sub(
        r"(?i)maj|dim|aug|sus|add", lambda m: m.group(0).lower(), modifier.strip()
    )
    match = _MODIFIER_RE.match(normalized)
    if match is None:
        raise ValueError(f"Unsupported chord modifier {raw!r}")

    qual = match.group("qual")
    maj = match.group("maj")
    ext = int(match.group("ext")) if match.group("ext") else None
    sus = match.group("sus")
    add = match.group("add")

    if qual in ("°", "o", "dim"):
        third, fifth, seventh = 3, 6, 9
    elif qual in ("ø", "Ø"):
        third, fifth, seventh = 3, 6, 10
        if ext is None and not maj:
            ext = 7  # bare ø means half-diminished seventh
    elif qual in ("+", "aug"):
        third, fifth, seventh = 4, 8, 10
    else:
        third = 4 if is_uppercase else 3
        fifth, seventh = 7, 10

    if maj:
        if ext is None and maj in ("Δ", "△"):
            ext = 7
        if ext not in (7, 9, 11, 13):
            raise ValueError(
                f"Unsupported chord modifier {raw!r}: major-7th marker needs 7/9/11/13"
            )
        seventh = 11

    intervals = {0, third, fifth}
    if ext == 6:
        intervals.add(9)
    elif ext is not None:
        intervals.add(seventh)
        if ext >= 9:
            intervals.add(14)
        if ext >= 11:
            intervals.add(17)
        if ext >= 13:
            intervals.add(21)

    if sus:
        if qual:
            raise ValueError(f"Unsupported chord modifier {raw!r}: sus with {qual}")
        intervals.discard(third)
        intervals.add(2 if sus == "sus2" else 5)

    if add:
        intervals.add(14 if add == "add9" else 17)

    quality = _QUALITY_BY_INTERVALS.get(tuple(sorted(intervals)))
    if quality is None:
        raise ValueError(f"Unsupported chord modifier {raw!r}")
    return quality


def get_chord_intervals(numeral: str) -> Tuple[int, ...]:
    """Semitone intervals above the root for a Roman numeral.

    Example: 'V9' -> (0, 4, 7, 10, 14).

    Raises:
        ValueError: If the numeral can't be parsed.
    """
    return parse_roman_numeral(numeral).intervals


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
