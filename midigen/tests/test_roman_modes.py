"""Mode support for Roman numeral root lookup (get_root_pitch / get_chord_pitches)."""

import unittest

from midigen.theory.roman import (
    MODE_SEMITONES,
    get_chord_pitches,
    get_mode_semitones,
    get_root_pitch,
)
from midigen.theory.scale import Scale


def _pcs(root_pc, steps):
    out, acc = [], root_pc
    for s in [0] + steps[:-1]:
        acc += s
        out.append(acc % 12)
    return out


class TestModeRoots(unittest.TestCase):
    def test_d_dorian_iii_is_f_not_f_sharp(self):
        # D dorian = D E F G A B C
        self.assertEqual(get_root_pitch("D", "dorian", 3), 5)

    def test_all_degrees_every_mode_match_scale_tables(self):
        tables = {
            "ionian": Scale.IONIAN_INTERVALS,
            "major": Scale.MAJOR_INTERVALS,
            "dorian": Scale.DORIAN_INTERVALS,
            "phrygian": Scale.PHRYGIAN_INTERVALS,
            "lydian": Scale.LYDIAN_INTERVALS,
            "mixolydian": Scale.MIXOLYDIAN_INTERVALS,
            "aeolian": Scale.AEOLIAN_INTERVALS,
            "minor": Scale.MINOR_INTERVALS,
            "locrian": Scale.LOCRIAN_INTERVALS,
            "harmonic_minor": Scale.HARMONIC_MINOR_INTERVALS,
            "melodic_minor": Scale.MELODIC_MINOR_INTERVALS,
        }
        for mode, steps in tables.items():
            for key, key_pc in (("C", 0), ("D", 2), ("F#", 6), ("Bb", 10)):
                expected = _pcs(key_pc, steps)
                got = [get_root_pitch(key, mode, d) for d in range(1, 8)]
                with self.subTest(mode=mode, key=key):
                    self.assertEqual(got, expected)

    def test_spot_checks(self):
        self.assertEqual(get_root_pitch("E", "phrygian", 2), 5)      # F
        self.assertEqual(get_root_pitch("F", "lydian", 4), 11)       # B
        self.assertEqual(get_root_pitch("G", "mixolydian", 7), 5)    # F
        self.assertEqual(get_root_pitch("B", "locrian", 5), 5)       # F
        self.assertEqual(get_root_pitch("A", "harmonic_minor", 7), 8)  # G#
        self.assertEqual(get_root_pitch("A", "melodic_minor", 6), 6)   # F#

    def test_mode_name_normalisation(self):
        for name in ("Dorian", "DORIAN", " dorian "):
            self.assertEqual(get_root_pitch("D", name, 3), 5)
        for name in ("harmonic minor", "harmonic-minor", "Harmonic_Minor"):
            self.assertEqual(get_root_pitch("A", name, 7), 8)
        self.assertEqual(get_root_pitch("A", "natural_minor", 3), 0)

    def test_unknown_mode_raises(self):
        for bad in ("dorain", "blues", "", "pentatonic"):
            with self.subTest(mode=bad), self.assertRaises(ValueError):
                get_root_pitch("C", bad, 1)

    def test_unknown_mode_raises_from_get_chord_pitches(self):
        with self.assertRaises(ValueError):
            get_chord_pitches("C", "dorain", "I")

    def test_invalid_key_name_raises(self):
        for bad in ("H", "", "C##x", "Xb"):
            with self.subTest(key=bad), self.assertRaises(ValueError):
                get_root_pitch(bad, "major", 1)

    def test_major_minor_unchanged(self):
        self.assertEqual([get_root_pitch("C", "major", d) for d in range(1, 8)],
                         [0, 2, 4, 5, 7, 9, 11])
        self.assertEqual([get_root_pitch("A", "minor", d) for d in range(1, 8)],
                         [9, 11, 0, 2, 4, 5, 7])

    def test_get_mode_semitones_public(self):
        self.assertEqual(get_mode_semitones("dorian"),
                         {1: 0, 2: 2, 3: 3, 4: 5, 5: 7, 6: 9, 7: 10})
        self.assertIn("locrian", MODE_SEMITONES)

    def test_dorian_chord_pitch_classes(self):
        # D dorian III = F major: F A C
        pcs = sorted(p % 12 for p in get_chord_pitches("D", "dorian", "III"))
        self.assertEqual(pcs, [0, 5, 9])


if __name__ == "__main__":
    unittest.main()
