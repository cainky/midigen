"""Extended chord parsing: 6ths, 9ths, 11ths, 13ths, sus, add — and errors for junk."""

import unittest

from midigen.composition.chord import CHORD_TYPES
from midigen.theory.roman import (
    CHORD_INTERVALS,
    CHORD_TYPE_NAMES,
    ChordQuality,
    get_chord_intervals,
    get_chord_pitches,
    parse_roman_numeral,
)


class TestExtensionParsing(unittest.TestCase):
    CASES = [
        # numeral, expected quality, expected intervals
        ("Imaj9", ChordQuality.MAJOR_9, (0, 4, 7, 11, 14)),
        ("V9", ChordQuality.DOMINANT_9, (0, 4, 7, 10, 14)),
        ("ii9", ChordQuality.MINOR_9, (0, 3, 7, 10, 14)),
        ("IVsus4", ChordQuality.SUS4, (0, 5, 7)),
        ("Vsus", ChordQuality.SUS4, (0, 5, 7)),
        ("Isus2", ChordQuality.SUS2, (0, 2, 7)),
        ("I6", ChordQuality.MAJOR_6, (0, 4, 7, 9)),
        ("ii6", ChordQuality.MINOR_6, (0, 3, 7, 9)),
        ("iiadd9", ChordQuality.MINOR_ADD9, (0, 3, 7, 14)),
        ("Iadd9", ChordQuality.ADD9, (0, 4, 7, 14)),
        ("IVadd11", ChordQuality.ADD11, (0, 4, 7, 17)),
        ("iadd11", ChordQuality.MINOR_ADD11, (0, 3, 7, 17)),
        ("V11", ChordQuality.DOMINANT_11, (0, 4, 7, 10, 14, 17)),
        ("Imaj11", ChordQuality.MAJOR_11, (0, 4, 7, 11, 14, 17)),
        ("ii11", ChordQuality.MINOR_11, (0, 3, 7, 10, 14, 17)),
        ("V13", ChordQuality.DOMINANT_13, (0, 4, 7, 10, 14, 17, 21)),
        ("Imaj13", ChordQuality.MAJOR_13, (0, 4, 7, 11, 14, 17, 21)),
        ("ii13", ChordQuality.MINOR_13, (0, 3, 7, 10, 14, 17, 21)),
        ("V7sus4", ChordQuality.DOMINANT_7_SUS4, (0, 5, 7, 10)),
        ("V7sus", ChordQuality.DOMINANT_7_SUS4, (0, 5, 7, 10)),
        ("V9sus4", ChordQuality.DOMINANT_9_SUS4, (0, 5, 7, 10, 14)),
        ("V+7", ChordQuality.AUGMENTED_7, (0, 4, 8, 10)),
        ("Iaug7", ChordQuality.AUGMENTED_7, (0, 4, 8, 10)),
        ("I+maj7", ChordQuality.AUGMENTED_MAJOR_7, (0, 4, 8, 11)),
        ("imaj7", ChordQuality.MINOR_MAJOR_7, (0, 3, 7, 11)),
        ("IM7", ChordQuality.MAJOR_7, (0, 4, 7, 11)),
        ("IΔ7", ChordQuality.MAJOR_7, (0, 4, 7, 11)),
        ("IΔ", ChordQuality.MAJOR_7, (0, 4, 7, 11)),
        ("bVIImaj9", ChordQuality.MAJOR_9, (0, 4, 7, 11, 14)),
    ]

    def test_extensions_parse_to_right_intervals(self):
        for numeral, quality, intervals in self.CASES:
            with self.subTest(numeral=numeral):
                parsed = parse_roman_numeral(numeral)
                self.assertEqual(parsed.quality, quality)
                self.assertEqual(parsed.intervals, intervals)
                self.assertEqual(get_chord_intervals(numeral), intervals)

    def test_pitch_count_matches_extension(self):
        for numeral, _, intervals in self.CASES:
            with self.subTest(numeral=numeral):
                self.assertEqual(len(get_chord_pitches("C", "major", numeral)), len(intervals))

    def test_existing_qualities_unchanged(self):
        cases = {
            "I": ChordQuality.MAJOR, "ii": ChordQuality.MINOR,
            "V7": ChordQuality.DOMINANT_7, "ii7": ChordQuality.MINOR_7,
            "Imaj7": ChordQuality.MAJOR_7, "IMAJ7": ChordQuality.MAJOR_7,
            "vii°": ChordQuality.DIMINISHED, "viio": ChordQuality.DIMINISHED,
            "viidim": ChordQuality.DIMINISHED, "vii°7": ChordQuality.DIMINISHED_7,
            "viio7": ChordQuality.DIMINISHED_7, "viidim7": ChordQuality.DIMINISHED_7,
            "viiø": ChordQuality.HALF_DIMINISHED_7, "viiø7": ChordQuality.HALF_DIMINISHED_7,
            "V+": ChordQuality.AUGMENTED, "Vaug": ChordQuality.AUGMENTED,
        }
        for numeral, quality in cases.items():
            with self.subTest(numeral=numeral):
                self.assertEqual(parse_roman_numeral(numeral).quality, quality)

    def test_unknown_modifiers_raise(self):
        bad = [
            "Ifoo", "V7b9", "Imaj7#11", "V/V", "I/3", "I64", "V65", "V43", "V42",
            "Imaj", "IM", "I5", "I8", "V2", "Iadd", "Iadd13", "vii°9", "IVsus3",
            "I7add11", "Isus4add9", "I6maj", "vii°sus4", "Iaug9",
        ]
        for numeral in bad:
            with self.subTest(numeral=numeral), self.assertRaises(ValueError):
                parse_roman_numeral(numeral)

    def test_every_quality_has_unique_intervals(self):
        seen = {}
        for q, ivs in CHORD_INTERVALS.items():
            self.assertNotIn(tuple(ivs), seen, f"{q} duplicates {seen.get(tuple(ivs))}")
            seen[tuple(ivs)] = q
        self.assertEqual(set(CHORD_INTERVALS), set(ChordQuality))

    def test_chord_type_names_match_chord_types_table(self):
        for quality, name in CHORD_TYPE_NAMES.items():
            with self.subTest(quality=quality):
                self.assertIn(name, CHORD_TYPES)
                self.assertEqual(tuple(CHORD_TYPES[name]), tuple(CHORD_INTERVALS[quality]))

    def test_every_chord_types_entry_is_reachable(self):
        self.assertEqual(set(CHORD_TYPE_NAMES.values()), set(CHORD_TYPES))

    def test_parsed_chord_type_name(self):
        self.assertEqual(parse_roman_numeral("V9").chord_type, "dominant_ninth")
        self.assertEqual(parse_roman_numeral("I").chord_type, "major_triad")
        self.assertIsNone(parse_roman_numeral("V7sus4").chord_type)


if __name__ == "__main__":
    unittest.main()
