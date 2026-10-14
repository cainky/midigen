"""Voice leading: voice_lead(), voice_leading_distance(), and the from_roman_numerals /
MidiCompiler options that use them."""

import itertools
import unittest

from midigen import ChordProgression, Key, MidiCompiler, Section, Song
from midigen.composition.progression import (
    _voicing_candidates,
    voice_lead,
    voice_leading_distance,
)
from midigen.theory.roman import get_chord_pitches


def _pcs(chord):
    return sorted(p % 12 for p in chord)


def _total(path, anchor=None):
    total = voice_leading_distance(anchor, path[0]) if anchor is not None else 0
    return total + sum(voice_leading_distance(a, b) for a, b in zip(path, path[1:]))


class TestVoiceLeadingDistance(unittest.TestCase):
    def test_equal_size_pairs_sorted_voices(self):
        self.assertEqual(voice_leading_distance([60, 64, 67], [59, 62, 67]), 3)
        self.assertEqual(voice_leading_distance([67, 64, 60], [62, 59, 67]), 3)

    def test_identity_is_zero(self):
        self.assertEqual(voice_leading_distance([60, 64, 67], [60, 64, 67]), 0)

    def test_unequal_size(self):
        # C triad -> G7 (B D F G): C->B 1, E->D 2, E->F 1 (split), G->G 0
        self.assertEqual(voice_leading_distance([60, 64, 67], [59, 62, 65, 67]), 4)
        # symmetric
        self.assertEqual(voice_leading_distance([59, 62, 65, 67], [60, 64, 67]), 4)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            voice_leading_distance([], [60])


class TestVoiceLead(unittest.TestCase):
    def setUp(self):
        self.prog = [get_chord_pitches("C", "major", n, 4) for n in ("I", "V", "vi", "IV")]

    def test_i_v_vi_iv_textbook_result(self):
        out = voice_lead(self.prog, low=55, high=79)
        self.assertEqual(out, [[60, 64, 67], [59, 62, 67], [60, 64, 69], [60, 65, 69]])

    def test_preserves_pitch_classes_size_range_and_sorting(self):
        numerals = ["I", "vi", "ii7", "V9", "Imaj7", "IVsus2", "bVII", "V7sus4", "iii", "I6"]
        chords = [get_chord_pitches("Eb", "major", n, 4) for n in numerals]
        out = voice_lead(chords, low=50, high=82)
        self.assertEqual(len(out), len(chords))
        for src, dst in zip(chords, out):
            self.assertEqual(_pcs(src), _pcs(dst))
            self.assertEqual(len(src), len(dst))
            self.assertEqual(dst, sorted(dst))
            self.assertTrue(all(50 <= p <= 82 for p in dst), dst)

    def test_moves_less_than_root_position(self):
        out = voice_lead(self.prog, low=48, high=84)
        self.assertLess(_total(out), _total(self.prog))

    def test_is_globally_optimal_against_brute_force(self):
        progs = [
            self.prog,
            [get_chord_pitches("A", "minor", n, 3) for n in ("i", "iv", "v7", "i", "VI")],
            [get_chord_pitches("D", "dorian", n, 4) for n in ("i7", "IV9", "i7", "bIIImaj7")],
        ]
        for chords in progs:
            low, high = 50, 80
            anchor = chords[0]
            out = voice_lead(chords, low=low, high=high)
            cands = [_voicing_candidates(c, low, high) for c in chords]
            best = min(_total([list(v) for v in combo], anchor)
                       for combo in itertools.product(*cands))
            with self.subTest(chords=chords):
                self.assertEqual(_total(out, anchor), best)

    def test_anchor_controls_first_chord_register(self):
        out_low = voice_lead(self.prog, low=40, high=90, anchor=[48, 52, 55])
        out_high = voice_lead(self.prog, low=40, high=90, anchor=[72, 76, 79])
        self.assertEqual(out_low[0], [48, 52, 55])
        self.assertEqual(out_high[0], [72, 76, 79])

    def test_first_chord_kept_when_in_range(self):
        out = voice_lead(self.prog, low=55, high=79)
        self.assertEqual(out[0], self.prog[0])

    def test_mixed_chord_sizes(self):
        chords = [get_chord_pitches("C", "major", n, 4) for n in ("I", "V7", "I", "ii9", "V13")]
        out = voice_lead(chords, low=48, high=84)
        self.assertEqual([len(c) for c in out], [3, 4, 3, 5, 7])

    def test_deterministic(self):
        self.assertEqual(voice_lead(self.prog), voice_lead(self.prog))

    def test_empty_progression(self):
        self.assertEqual(voice_lead([]), [])

    def test_bad_range_raises(self):
        for lo, hi in ((60, 60), (70, 60), (-1, 60), (60, 128)):
            with self.subTest(low=lo, high=hi), self.assertRaises(ValueError):
                voice_lead(self.prog, low=lo, high=hi)

    def test_chord_cannot_fit_raises(self):
        with self.assertRaises(ValueError):
            voice_lead([get_chord_pitches("C", "major", "V13", 4)], low=60, high=68)

    def test_empty_chord_raises(self):
        with self.assertRaises(ValueError):
            voice_lead([[60, 64, 67], []])

    def test_does_not_mutate_input(self):
        chords = [list(c) for c in self.prog]
        voice_lead(chords)
        self.assertEqual(chords, self.prog)


class TestFromRomanNumeralsVoiceLeading(unittest.TestCase):
    def test_default_is_root_position(self):
        prog = ChordProgression.from_roman_numerals(Key("C", "major"), "I-V-vi-IV", octave=4)
        pitches = [[n.pitch for n in c.notes] for c in prog.chords]
        self.assertEqual(pitches, [[60, 64, 67], [67, 71, 74], [69, 72, 76], [65, 69, 72]])

    def test_voice_leading_option(self):
        prog = ChordProgression.from_roman_numerals(
            Key("C", "major"), "I-V-vi-IV", octave=4, duration=480,
            time_per_chord=480, voice_leading=True,
        )
        pitches = [[n.pitch for n in c.notes] for c in prog.chords]
        self.assertEqual(pitches, [[60, 64, 67], [59, 62, 67], [60, 64, 69], [60, 65, 69]])
        self.assertEqual([c.notes[0].time for c in prog.chords], [0, 480, 960, 1440])
        for c in prog.chords:
            self.assertTrue(all(n.duration == 480 for n in c.notes))

    def test_default_voice_range_follows_octave(self):
        prog = ChordProgression.from_roman_numerals(
            Key("C", "major"), "I-IV-V-I-vi-ii-V7-I", octave=3, voice_leading=True,
        )
        lo, hi = (3 + 1) * 12 - 5, (3 + 1) * 12 + 19
        for c in prog.chords:
            for n in c.notes:
                self.assertTrue(lo <= n.pitch <= hi, (n.pitch, lo, hi))

    def test_custom_voice_range(self):
        prog = ChordProgression.from_roman_numerals(
            Key("G", "major"), "I-V-vi-IV", voice_leading=True, voice_range=(40, 60),
        )
        for c in prog.chords:
            for n in c.notes:
                self.assertTrue(40 <= n.pitch <= 60)

    def test_mode_override(self):
        # D dorian: IV is G major (B natural); D natural minor iv would be G minor.
        prog = ChordProgression.from_roman_numerals(Key("D", "minor"), "i-IV", mode="dorian")
        self.assertEqual([n.pitch for n in prog.chords[1].notes], [67, 71, 74])
        self.assertEqual([n.pitch for n in prog.chords[0].notes], [62, 65, 69])

    def test_extensions_flow_through(self):
        prog = ChordProgression.from_roman_numerals(Key("C", "major"), "Imaj9-V7sus4-IVadd9")
        self.assertEqual([len(c.notes) for c in prog.chords], [5, 4, 4])

    def test_bad_numeral_raises(self):
        with self.assertRaises(ValueError):
            ChordProgression.from_roman_numerals(Key("C", "major"), "I-V7b9-I")


def _compiled_chords(voice_leading=None):
    song = Song(key=Key("C", "major"), tempo=120)
    song.add_section(Section(name="Verse", length=1, chord_progression="I-V-vi-IV"))
    song.add_instrument("Acoustic Grand Piano")
    compiler = MidiCompiler(song)
    if voice_leading is None:
        compiler.compile_instrument("Acoustic Grand Piano")
    else:
        compiler.compile_instrument("Acoustic Grand Piano", voice_leading=voice_leading)
    track = compiler.get_track("Acoustic Grand Piano")
    by_time = {}
    for n in track.notes:
        by_time.setdefault(n.time, []).append(n.pitch)
    return [sorted(by_time[t]) for t in sorted(by_time)]


class TestCompilerVoiceLeading(unittest.TestCase):
    def test_compiler_voice_leads_by_default(self):
        self.assertEqual(_compiled_chords(),
                         [[60, 64, 67], [59, 62, 67], [60, 64, 69], [60, 65, 69]])

    def test_compiler_can_disable(self):
        self.assertEqual(_compiled_chords(voice_leading=False),
                         [[60, 64, 67], [67, 71, 74], [69, 72, 76], [65, 69, 72]])

    def test_compile_all_accepts_flag(self):
        song = Song(key=Key("C", "major"), tempo=120)
        song.add_section(Section(name="A", length=1, chord_progression="I-IV"))
        song.add_instrument("Acoustic Grand Piano")
        MidiCompiler(song).compile(voice_leading=False)
        MidiCompiler(song).compile()


if __name__ == "__main__":
    unittest.main()
