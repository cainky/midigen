# Changelog

## Unreleased

### Added
- `MidiGen.to_bytes()` and `MidiCompiler.to_bytes()` compile and return a
  Standard MIDI File as bytes, without requiring callers to create a temporary
  file. `save()` uses the same in-memory serializer.
- `MidiGen.add_track(channel=...)` creates a track on a selected MIDI channel.

### Fixed
- MIDI track compilation now sends note-off before a same-tick reattack, so
  touching notes of the same pitch remain distinct in DAWs and other players.
  Zero-duration notes retain their own note-on-before-note-off ordering.
- The high-level compiler now reuses its initial track instead of exporting an
  empty extra track. Drum tracks use General MIDI channel 10, and chord
  progressions are no longer written as percussion notes.

## 1.2.0

### Fixed
- `get_chord_pitches` no longer folds every chord tone into one octave by pitch
  class (which caused accidental inversions, e.g. A minor `i` at octave 3 gave
  `[57, 48, 52]` with the root on top). Chords are now root position, stacked up
  from the root in the requested octave, sorted ascending: `[57, 60, 64]`.
  Raises `ValueError` if a chord tone falls outside MIDI 0-127.
- Extended chord symbols were silently reduced to triads (`Imaj9`, `V9`, `IVsus4`,
  `Isus2`, `I6`, `iiadd9`, `V11`, `V13`, `V7sus4`, ...). They now parse to the
  correct intervals, and unknown modifiers (`V7b9`, `V/V`, `I64`, ...) raise
  `ValueError` instead of returning a triad. `Section` validation picks this up.
- `get_root_pitch` silently used major-scale degrees for any mode other than
  `"minor"` (D dorian `III` gave F# instead of F). All seven church modes plus
  `natural_minor`, `harmonic_minor` and `melodic_minor` are now supported; unknown
  modes and invalid key names raise `ValueError`.
- `imaj7` now gives a minor-major 7th (`0 3 7 11`) instead of a major 7th.

### Added
- `voice_lead(chords, low=48, high=84, anchor=None)` and
  `voice_leading_distance(a, b)` in `midigen.composition.progression`: picks
  inversions/octave placements minimising total semitone movement within a range.
- `ChordProgression.from_roman_numerals(..., voice_leading=False, voice_range=None, mode=None)`.
- `MidiCompiler.compile(voice_leading=True)` and
  `compile_instrument(..., voice_leading=True, voice_range=None)`.
- `ChordQuality` members for 6ths, 9ths, 11ths, 13ths, sus2/sus4, 7sus4, 9sus4,
  add9/add11 (major and minor), minor-major 7th, augmented 7th / major 7th;
  `ParsedRomanNumeral.intervals` / `.chord_type`; `get_chord_intervals()`;
  `CHORD_TYPE_NAMES`; `MODE_SEMITONES`, `get_mode_semitones()`, `normalize_mode()`.

### Changed (default behavior)
- `MidiCompiler` now voice-leads chord progressions by default. Pass
  `voice_leading=False` for root-position chords.
