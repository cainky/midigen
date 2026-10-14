import unittest
from midigen.composition.section import Section


class TestSectionValidation(unittest.TestCase):
    def test_valid_progressions(self):
        """Valid Roman numeral progressions parse without error."""
        Section("Verse", 4, "I-V-vi-IV")
        Section("Chorus", 8, "I")
        Section("Bridge", 2, "ii-V")
        Section("Intro", 4, "I-IV-V-I")
        Section("Minor", 4, "i-iv-v-i")
        Section("Seventh", 4, "V7-I")
        Section("Diminished", 4, "vii°")

    def test_empty_string_raises(self):
        with self.assertRaises(ValueError):
            Section("Bad", 4, "")

    def test_whitespace_only_raises(self):
        with self.assertRaises(ValueError):
            Section("Bad", 4, "   ")

    def test_double_dash_raises(self):
        with self.assertRaises(ValueError):
            Section("Bad", 4, "I--V")

    def test_trailing_dash_raises(self):
        with self.assertRaises(ValueError):
            Section("Bad", 4, "I-V-")

    def test_leading_dash_raises(self):
        with self.assertRaises(ValueError):
            Section("Bad", 4, "-I-V")

    def test_invalid_numeral_raises(self):
        with self.assertRaises(ValueError):
            Section("Bad", 4, "I-garbage-IV")

    def test_error_message_includes_progression(self):
        try:
            Section("Bad", 4, "I-xyz-IV")
            self.fail("Should have raised ValueError")
        except ValueError as e:
            self.assertIn("I-xyz-IV", str(e))
            self.assertIn("xyz", str(e))

    def test_extended_chords_accepted(self):
        s = Section("Neo", 4, "ii9-V7sus4-Imaj9-IVadd9-vi11-V13-Isus2-I6")
        self.assertEqual(s.chord_progression, "ii9-V7sus4-Imaj9-IVadd9-vi11-V13-Isus2-I6")

    def test_unsupported_modifier_raises_instead_of_silent_triad(self):
        for prog in ("I-V7b9-I", "I-V/V-V", "I-IV64-I", "Imaj7#11-IV"):
            with self.subTest(prog=prog), self.assertRaises(ValueError):
                Section("Bad", 4, prog)
