"""Exercise technical acceptance without downloading games or running emulators in CI."""
import copy
import unittest

import check_registration as registration
import validate


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.game = {"kind": "game", "id": "sample", "platform": "snes", "consoles": ["snes"],
                     "rom": {"url": "https://example.org/sample.sfc", "sha256": "a" * 64, "size": 32768}}
        self.console = {"kind": "console", "id": "snes", "platform": "snes", "core": "snes9x",
                        "emulator": {"source": {"url": "https://example.org/loader.js", "sha256": "b" * 64}}}
        self.entries = {"entries": [self.game, self.console]}
        self.receipt = {
            "status": "PASS", "gameId": "sample", "consoleId": "snes", "up": {"exit": 0},
            "registration": {"game": registration.fingerprint(self.game),
                             "console": registration.fingerprint(self.console)},
            "capture": {"status": "PASS", "checks": dict.fromkeys(registration.PROOFS, True),
                        "frames": {"before": {"sha256": "c" * 64}, "after": {"sha256": "d" * 64}}},
        }

    def test_added_game_and_emulator_need_actual_run(self):
        self.assertEqual(registration.pending({"entries": []}, self.entries, []),
                         {("game", "sample"), ("console", "snes")})
        self.assertFalse(registration.pending({"entries": []}, self.entries, [self.receipt]))

    def test_stale_rom_and_emulator_evidence(self):
        for i in (0, 1):
            changed = copy.deepcopy(self.entries)
            target = changed["entries"][i]
            (target["rom"] if i == 0 else target["emulator"]["source"])["sha256"] = "f" * 64
            expect = {(target["kind"], target["id"])}
            self.assertEqual(registration.pending(self.entries, changed, [self.receipt]), expect)

    def test_pass_without_started_input_or_distinct_frames_is_rejected(self):
        for field in ("emulator_started", "input_reached_core"):
            receipt = copy.deepcopy(self.receipt)
            receipt["capture"]["checks"][field] = False
            self.assertTrue(registration.pending({"entries": []}, self.entries, [receipt]))
        self.receipt["capture"]["frames"]["after"]["sha256"] = "c" * 64
        self.assertTrue(registration.pending({"entries": []}, self.entries, [self.receipt]))

    def test_metadata_edit_does_not_require_rerun(self):
        baseline = copy.deepcopy(self.entries)
        self.game["description"] = "New description only"
        self.console["license"] = "MIT"
        self.assertFalse(registration.pending(baseline, self.entries, []))

    def test_new_console_compatibility_needs_its_own_receipt(self):
        extra = dict(self.console, id="other")
        baseline = {"entries": [copy.deepcopy(self.game), self.console, extra]}
        self.game["consoles"] = ["snes", "other"]
        candidate = {"entries": [self.game, self.console, extra]}
        self.assertEqual(registration.pending(baseline, candidate, [self.receipt]), {("game", "sample")})
        self.receipt["consoleId"] = "other"
        self.receipt["registration"]["console"] = registration.fingerprint(extra)
        self.assertFalse(registration.pending(baseline, candidate, [self.receipt]))

    def test_metadata_only_and_absolute_game_paths_are_rejected(self):
        for rom in ({}, {"fileName": "game.sfc", "bundled": True, "path": "/Users/example/game.sfc",
                         "sha256": "e" * 64, "size": 1024}):
            rep = validate.Report()
            validate.check_game_source(rep, "game/example", {"rom": rom})
            self.assertTrue(rep.errors)

    def test_remote_rom_needs_exact_size_and_is_not_a_private_path(self):
        for bad_fields in ({"size": None}, {"path": "/Users/example/game.sfc"}, {"size": True}):
            rep = validate.Report()
            rom = dict(self.game["rom"], bundled=False, fileName="sample.sfc")
            rom.update(bad_fields)
            validate.check_game_source(rep, "game/example", {"rom": rom})
            self.assertTrue(rep.errors)


if __name__ == "__main__":
    unittest.main()
