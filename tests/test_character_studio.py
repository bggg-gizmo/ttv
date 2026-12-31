"""Regression coverage for persisted character actors and offline dialogue exports."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from ttv.voice.character_studio import (
    ActorLibrary, PAUSE_FRAMES, SAMPLE_RATE, parse_dialogue, render_dialogue,
)


class ActorLibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.library = ActorLibrary(self.root / "data")
        self.recording = self.root / "my_voice.mp3"
        self.recording.write_bytes(b"AUDIO" * 500)

    def test_copy_reference_does_not_modify_source(self):
        original = self.recording.read_bytes()
        profile = self.library.add_profile("My narrator", self.recording, "chatterbox")
        self.assertEqual(self.recording.read_bytes(), original)
        managed = self.library.profile_reference(profile)
        self.assertEqual(managed.read_bytes(), original)
        other_session = ActorLibrary(self.library.root)
        self.assertEqual(other_session.get_profile(profile.id), profile)
        other_session.remove_profile(profile.id)
        self.assertTrue(self.recording.is_file())
        self.assertFalse(managed.exists())

    def test_profile_names_unique_without_case_sensitivity(self):
        self.library.add_profile("Voice One", self.recording, "chatterbox")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.library.add_profile("voice one", self.recording, "openvoice")

    def test_reference_requires_local_audio_of_reasonable_size(self):
        too_small = self.root / "small.wav"
        too_small.write_bytes(b"x")
        with self.assertRaises(ValueError):
            self.library.add_profile("Bad", too_small, "chatterbox")
        with self.assertRaises(ValueError):
            self.library.add_profile("Bad", self.root / "missing.mp3", "chatterbox")
        with self.assertRaises(ValueError):
            self.library.add_profile("Bad", self.recording, "unknown")

    def test_profile_cannot_be_deleted_if_actor_uses_it(self):
        p = self.library.add_profile("Voice", self.recording, "openvoice", "bf_emma")
        actor = self.library.add_character("Host", "profile", p.id)
        with self.assertRaisesRegex(ValueError, "reassign characters"):
            self.library.remove_profile(p.id)
        self.library.remove_character(actor.id)
        self.library.remove_profile(p.id)
        self.assertEqual(self.library.profiles, [])

    def test_built_in_characters_are_persisted(self):
        self.library.add_character("Host", "preset", "bf_emma", speed=1.15)
        self.library.add_character("Guest", "preset", "piper_vctk", speaker_id=1)
        with self.assertRaises(ValueError):
            self.library.add_character("host", "preset", "bf_lily")
        with self.assertRaises(ValueError):
            self.library.add_character("Wrong", "preset", "not-a-voice")
        loaded = ActorLibrary(self.library.root)
        self.assertEqual(len(loaded.characters), 2)
        self.assertEqual(loaded.characters[0].speed, 1.15)
        self.assertEqual(loaded.characters[1].speaker_id, 1)

    def test_projects_roundtrip_without_changing_others(self):
        project1 = self.library.save_project("Episode 1", "Host: Hello!")
        project2 = self.library.save_project("Episode 2", "Host: Goodbye.")
        self.assertEqual(self.library.load_project(project1.id).script, "Host: Hello!")
        self.library.save_project("Revised 1", "Host: Updated!", project1.id)
        self.assertEqual(self.library.load_project(project1.id).name, "Revised 1")
        self.assertEqual(self.library.load_project(project2.id).script, "Host: Goodbye.")
        self.assertEqual(len(ActorLibrary(self.library.root).list_projects()), 2)

    def test_corrupt_library_is_not_reset_or_overwritten(self):
        self.library.root.mkdir(parents=True)
        broken = '{"version": 2, "profiles": [], "characters": []}'
        self.library.index.write_text(broken, encoding="utf-8")
        with self.assertRaises(ValueError):
            ActorLibrary(self.library.root)
        self.assertEqual(self.library.index.read_text(encoding="utf-8"), broken)


class DialogueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.lib = ActorLibrary(self.root / "actors")
        self.host = self.lib.add_character("Host", "preset", "bf_emma")
        self.guest = self.lib.add_character("Guest", "preset", "bf_lily")

    def test_dialogue_parser_preserves_multiline_text_and_order(self):
        script = ("Host: Welcome to the vlog!\n"
                  "This continues the same host line.\n\n"
                  "guest: Great to be here.\n"
                  "HOST: See you later!")
        cues = parse_dialogue(script, self.lib.characters)
        self.assertEqual([cue.character.name for cue in cues], ["Host", "Guest", "Host"])
        self.assertEqual(cues[0].text, "Welcome to the vlog!\nThis continues the same host line.")
        self.assertEqual(cues[1].text, "Great to be here.")
        self.assertEqual(cues[2].source_line, 5)

    def test_unknown_speaker_is_an_error_not_silent_misassignment(self):
        with self.assertRaisesRegex(ValueError, "Unknown character"):
            parse_dialogue("Host: Hello\nVillain: Surprise", self.lib.characters)
        with self.assertRaisesRegex(ValueError, "needs a"):
            parse_dialogue("No label here", self.lib.characters)
        with self.assertRaisesRegex(ValueError, "no dialogue"):
            parse_dialogue("Host:", self.lib.characters)

    @staticmethod
    def fake_synth(library, cue, voice_dir, output, progress, cancelled):
        with wave.open(str(output), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(SAMPLE_RATE)
            wav.writeframes(b"\x01\x00" * (SAMPLE_RATE // 2))
        progress(1.0, "Fake test signal")

    def test_render_outputs_wav_mp3_srt_stems_and_manifest(self):
        destination = self.root / "episode"
        with patch('ttv.voice.character_studio._render_cue', side_effect=self.fake_synth), \
             patch('ttv.voice.character_studio._normalise_track', side_effect=shutil.copyfile), \
             patch('ttv.voice.character_studio._export_master',
                   side_effect=lambda src, dst: dst.write_bytes(b"MP3 TEST")):
            report = render_dialogue(
                self.lib, "Host: Hello there.\nGuest: Great episode!", destination,
                self.root, lambda *_: None, lambda: False)
        self.assertEqual(report.directory, destination)
        self.assertEqual(report.master_mp3.read_bytes(), b"MP3 TEST")
        self.assertIn("Host: Hello there.", report.subtitles.read_text(encoding="utf-8"))
        self.assertIn("Guest: Great episode!", report.subtitles.read_text(encoding="utf-8"))
        manifest = json.loads(report.manifest.read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["cues"]), 2)
        self.assertEqual(manifest["cues"][0]["start_ms"], 0)
        self.assertGreater(manifest["cues"][1]["start_ms"], 500)
        self.assertEqual(len(list((destination / "tracks").glob("*.wav"))), 2)
        with wave.open(str(report.master_wav), "rb") as wav:
            self.assertEqual(wav.getframerate(), SAMPLE_RATE)
            self.assertEqual(wav.getnframes(), SAMPLE_RATE + PAUSE_FRAMES)

    def test_cancelled_render_leaves_no_partial_output(self):
        destination = self.root / "cancelled"
        with self.assertRaises(InterruptedError):
            render_dialogue(self.lib, "Host: Never processed",
                            destination, self.root, lambda *_: None, lambda: True)
        self.assertFalse(destination.exists())

    def test_render_refuses_to_overwrite_existing_directory(self):
        destination = self.root / "existing"
        destination.mkdir()
        marker = destination / "keep.txt"
        marker.write_text("untouched", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            render_dialogue(self.lib, "Host: Hello", destination,
                            self.root, lambda *_: None, lambda: False)
        self.assertEqual(marker.read_text(encoding="utf-8"), "untouched")


if __name__ == "__main__":
    unittest.main()
