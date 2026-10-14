from typing import List, Optional, Sequence, Tuple
from midigen.theory.note import Note
from midigen.theory.key import Key
from midigen.theory.roman import get_chord_pitches
from midigen.composition.chord import Chord


def voice_leading_distance(a: Sequence[int], b: Sequence[int]) -> int:
    """Total semitone movement between two voicings.

    Both chords are sorted. Equal-size chords pair voices bottom-to-top
    (sum of |a_i - b_i|). Different-size chords use a monotone alignment in
    which every note of each chord is matched at least once (a voice may
    split or two voices may merge), minimising the summed movement.

    Raises:
        ValueError: If either chord is empty.
    """
    a = sorted(a)
    b = sorted(b)
    if not a or not b:
        raise ValueError("Cannot measure voice leading to or from an empty chord")
    if len(a) == len(b):
        return sum(abs(x - y) for x, y in zip(a, b))

    inf = float("inf")
    n, m = len(a), len(b)
    dp = [[inf] * m for _ in range(n)]
    for i in range(n):
        for j in range(m):
            cost = abs(a[i] - b[j])
            if i == 0 and j == 0:
                dp[i][j] = cost
                continue
            best = inf
            if i > 0:
                best = min(best, dp[i - 1][j])
            if j > 0:
                best = min(best, dp[i][j - 1])
            if i > 0 and j > 0:
                best = min(best, dp[i - 1][j - 1])
            dp[i][j] = cost + best
    return int(dp[n - 1][m - 1])


def _voicing_candidates(chord: Sequence[int], low: int, high: int) -> List[Tuple[int, ...]]:
    """Every inversion of `chord`, at every octave placement that fits in [low, high].

    Inversion k moves the bottom k notes up an octave. Candidates with
    duplicate pitches are skipped. Order is deterministic.
    """
    base = sorted(chord)
    n = len(base)
    seen = set()
    out: List[Tuple[int, ...]] = []
    for k in range(n):
        rotated = sorted(base[k:] + [p + 12 for p in base[:k]])
        if len(set(rotated)) != n:
            continue
        shift_min = -((rotated[0] - low) // 12)   # ceil((low - bottom) / 12)
        shift_max = (high - rotated[-1]) // 12    # floor((high - top) / 12)
        for shift in range(shift_min, shift_max + 1):
            cand = tuple(p + 12 * shift for p in rotated)
            if cand not in seen:
                seen.add(cand)
                out.append(cand)
    return out


def voice_lead(
    chords: Sequence[Sequence[int]],
    low: int = 48,
    high: int = 84,
    anchor: Optional[Sequence[int]] = None,
) -> List[List[int]]:
    """Re-voice a chord sequence to minimise total voice movement.

    Each chord is replaced by one of its inversions/octave placements (same
    pitch classes, same number of notes) lying entirely within [low, high].
    The choice is globally optimal over the whole sequence (dynamic
    programming), minimising

        distance(anchor, chord_1) + sum distance(chord_i, chord_i+1)

    where distance is voice_leading_distance(). The anchor keeps the first
    chord near a chosen register; it defaults to the first input chord as
    given, so a first chord already inside the range stays where it is
    unless moving it saves more movement later.

    Args:
        chords: Sequence of chords, each a sequence of MIDI pitches
            (e.g. results of get_chord_pitches()).
        low: Lowest allowed MIDI pitch, inclusive (default 48 = C3).
        high: Highest allowed MIDI pitch, inclusive (default 84 = C6).
        anchor: Reference voicing for the first chord (default: chords[0]).

    Returns:
        A new list of chords, each a list of MIDI pitches sorted ascending.
        Input is not modified. An empty input returns [].

    Raises:
        ValueError: If the range is invalid, a chord is empty, or a chord has
            no voicing that fits inside [low, high].
    """
    if not (0 <= low < high <= 127):
        raise ValueError(f"Voice range must satisfy 0 <= low < high <= 127, got ({low}, {high})")
    if not chords:
        return []

    candidates: List[List[Tuple[int, ...]]] = []
    for i, chord in enumerate(chords):
        if not chord:
            raise ValueError(f"Chord {i} is empty")
        cands = _voicing_candidates(chord, low, high)
        if not cands:
            raise ValueError(
                f"Chord {i} {list(chord)} has no voicing inside range [{low}, {high}]; "
                "widen the range"
            )
        candidates.append(cands)

    ref = list(anchor) if anchor is not None else list(chords[0])
    cost = [voice_leading_distance(ref, c) for c in candidates[0]]
    back: List[List[int]] = []

    for i in range(1, len(candidates)):
        prev = candidates[i - 1]
        new_cost = []
        pointers = []
        for cand in candidates[i]:
            best_j = 0
            best = None
            for j, p in enumerate(prev):
                total = cost[j] + voice_leading_distance(p, cand)
                if best is None or total < best:
                    best, best_j = total, j
            new_cost.append(best)
            pointers.append(best_j)
        cost = new_cost
        back.append(pointers)

    idx = min(range(len(cost)), key=lambda k: cost[k])
    path = [idx]
    for pointers in reversed(back):
        idx = pointers[idx]
        path.append(idx)
    path.reverse()

    return [list(candidates[i][k]) for i, k in enumerate(path)]


class ChordProgression:
    def __init__(self, chords: List[Chord]):
        self.chords = chords
        self._calculate_start_time()
        self._calculate_duration()

    def __str__(self) -> str:
        return f"[{', '.join(str(chord) for chord in self.chords)}]"

    def get_progression(self) -> List[Chord]:
        return self.chords

    def _calculate_duration(self) -> int:
        self.duration = sum(chord._calculate_duration() for chord in self.chords)
        return self.duration

    def _calculate_start_time(self) -> int:
        self.time = min(chord._calculate_start_time() for chord in self.chords) if self.chords else 0
        return self.time

    def __eq__(self, other) -> bool:
        return self.chords == other.chords

    def add_chord(self, chord: Chord) -> None:
        self.chords.append(chord)
        self._calculate_duration()
        self._calculate_start_time()

    @staticmethod
    def default_voice_range(octave: int) -> Tuple[int, int]:
        """Register used for voice_leading=True when no voice_range is given.

        G below the octave's C up to G an octave and a fifth above it, e.g.
        octave 4 -> (55, 79) = G3..G5. Clamped to MIDI 0-127.
        """
        c = (octave + 1) * 12
        return max(0, c - 5), min(127, c + 19)

    @classmethod
    def from_roman_numerals(
        cls,
        key: Key,
        progression_string: str,
        octave: int = 4,
        duration: int = 480,
        time_per_chord: int = 0,
        voice_leading: bool = False,
        voice_range: Optional[Tuple[int, int]] = None,
        mode: Optional[str] = None,
    ):
        """Create a chord progression from Roman numeral notation.

        Args:
            key: The key for the progression (e.g., Key("C", "major"))
            progression_string: Dash-separated Roman numerals (e.g., "I-V-vi-IV",
                "ii9-V7sus4-Imaj7")
            octave: Octave of each chord root (default 4, C4 = 60)
            duration: Duration of each note in ticks (default 480)
            time_per_chord: Time between chord starts in ticks (default 0)
            voice_leading: If False (default) every chord is in root position
                stacked up from its root. If True, chords are re-voiced with
                voice_lead() to minimise movement inside voice_range.
            voice_range: (low, high) MIDI pitch bounds for voice leading.
                Defaults to default_voice_range(octave).
            mode: Optional key mode overriding key.mode, e.g. "dorian",
                "mixolydian", "harmonic_minor" (Key itself only accepts
                major/minor).

        Returns:
            ChordProgression containing the parsed chords. Each chord's notes
            are sorted ascending (so with voice_leading=True, notes[0] /
            Chord.get_root() is the bass note, which may not be the harmonic root).

        Raises:
            ValueError: On an unparseable numeral, unknown mode, or a chord
                that cannot fit the voice range.
        """
        key_mode = mode if mode is not None else key.mode
        roman_numerals = progression_string.split('-')
        pitch_lists = [
            get_chord_pitches(key.name, key_mode, rn_str, octave=octave)
            for rn_str in roman_numerals
        ]

        if voice_leading:
            low, high = voice_range if voice_range is not None else cls.default_voice_range(octave)
            pitch_lists = voice_lead(pitch_lists, low=low, high=high)

        chords = []
        current_time = 0
        for pitches in pitch_lists:
            notes = [
                Note(pitch=midi_pitch, velocity=64, duration=duration, time=current_time)
                for midi_pitch in pitches
            ]
            if notes:
                chords.append(Chord(notes))
            current_time += time_per_chord

        return cls(chords)
