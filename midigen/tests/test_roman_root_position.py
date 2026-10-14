"""get_chord_pitches builds root-position chords stacked upward from the root."""

import unittest

from midigen.theory.roman import get_chord_pitches, get_chord_intervals


class TestRootPosition(unittest.TestCase):
    def test_a_minor_i_octave_3_root_on_bottom(self):
        # was [57, 48, 52] (A3, C3, E3) -- root on top
        self.assertEqual(get_chord_pitches("A", "minor", "i", octave=3), [57, 60, 64])

    def test_c_major_iv(self):
        # was [65, 69, 60] (F4, A4, C4)
        self.assertEqual(get_chord_pitches("C", "major", "IV", octave=4), [65, 69, 72])

    def test_c_major_diatonic(self):
        expected = {
            "I": [60, 64, 67], "ii": [62, 65, 69], "iii": [64, 67, 71],
            "IV": [65, 69, 72], "V": [67, 71, 74], "vi": [69, 72, 76],
            "vii°": [71, 74, 77],
        }
        for numeral, pitches in expected.items():
            with self.subTest(numeral=numeral):
                self.assertEqual(get_chord_pitches("C", "major", numeral, 4), pitches)

    def test_sevenths_and_extensions(self):
        self.assertEqual(get_chord_pitches("C", "major", "V7"), [67, 71, 74, 77])
        self.assertEqual(get_chord_pitches("C", "major", "ii7"), [62, 65, 69, 72])
        self.assertEqual(get_chord_pitches("C", "major", "Imaj9"), [60, 64, 67, 71, 74])
        self.assertEqual(get_chord_pitches("C", "major", "V13"),
                         [67, 71, 74, 77, 81, 84, 88])

    def test_always_sorted_and_root_first(self):
        numerals = ["I", "ii", "iii", "IV", "V", "vi", "vii°", "V7", "ii9", "IVsus2",
                    "bVII", "#iv°", "V11", "iadd9", "I6"]
        for key in ("C", "F#", "Bb", "B"):
            for mode in ("major", "minor", "dorian", "locrian"):
                for numeral in numerals:
                    for octave in (2, 3, 4, 5):
                        p = get_chord_pitches(key, mode, numeral, octave)
                        with self.subTest(key=key, mode=mode, numeral=numeral, octave=octave):
                            self.assertEqual(p, sorted(p))
                            # root sits in the requested octave
                            self.assertEqual(p[0] // 12 - 1, octave)
                            # stacked exactly by the chord intervals
                            ivs = get_chord_intervals(numeral)
                            self.assertEqual(tuple(x - p[0] for x in p), ivs)

    def test_out_of_midi_range_raises(self):
        with self.assertRaises(ValueError):
            get_chord_pitches("B", "major", "I13", octave=9)
        with self.assertRaises(ValueError):
            get_chord_pitches("C", "major", "I", octave=-2)

    def test_lowest_octave_ok(self):
        self.assertEqual(get_chord_pitches("C", "major", "I", octave=-1), [0, 4, 7])


if __name__ == "__main__":
    unittest.main()
