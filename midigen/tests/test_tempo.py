import mido
import pytest

from midigen import Key, MidiGen, Section, Song
from midigen.api.compiler import MidiCompiler
from midigen.protocol.track import Track


def track_tempo(track):
    return next(message.tempo for message in track.get_track() if message.type == "set_tempo")


def test_midigen_accepts_fractional_tempo_and_updates_existing_and_future_tracks():
    midi = MidiGen(tempo=92.5)
    existing_track = midi.get_active_track()
    assert midi.tempo == 92.5
    assert track_tempo(existing_track) == mido.bpm2tempo(92.5)

    midi.set_tempo(87.25)
    future_track = midi.add_track()
    assert midi.tempo == 87.25
    assert track_tempo(existing_track) == mido.bpm2tempo(87.25)
    assert track_tempo(future_track) == mido.bpm2tempo(87.25)


def test_track_tempo_setter_accepts_fractional_bpm():
    track = Track()
    track.set_tempo(92.5)
    assert track_tempo(track) == mido.bpm2tempo(92.5)


def test_song_compiler_serializes_fractional_bpm(tmp_path):
    song = Song(tempo=92.5, key=Key("C", "major"))
    song.add_section(Section("Verse", 1, "I"))
    song.add_instrument("Acoustic Grand Piano")
    compiler = MidiCompiler(song).compile()
    path = compiler.save("fractional.mid", output_dir=str(tmp_path))

    exported = mido.MidiFile(path)
    assert next(
        message.tempo for track in exported.tracks for message in track
        if message.type == "set_tempo"
    ) == mido.bpm2tempo(92.5)


@pytest.mark.parametrize("tempo", [True, False, 0, -1, float("nan"), float("inf"), -float("inf"), "92.5"])
def test_tempo_apis_reject_non_finite_or_non_positive_values(tempo):
    with pytest.raises(ValueError, match="finite positive"):
        MidiGen(tempo=tempo)
    with pytest.raises(ValueError, match="finite positive"):
        MidiGen().set_tempo(tempo)
    with pytest.raises(ValueError, match="finite positive"):
        Track().set_tempo(tempo)
    with pytest.raises(ValueError, match="finite positive"):
        Song(tempo=tempo)


def test_integral_bpm_serialization_is_unchanged():
    midi = MidiGen(tempo=120)
    assert track_tempo(midi.get_active_track()) == mido.bpm2tempo(120)


def test_tempo_validation_rejects_values_too_large_to_convert_to_bpm():
    with pytest.raises(ValueError, match="finite positive"):
        Song(tempo=10**10000)
