"""Tests for tools/validate.py and tools/build_index.py. Standard library only.

    python3 -m unittest discover -s tools -p 'test_*.py'
"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_index  # noqa: E402
import validate  # noqa: E402

INDEX = json.loads((validate.ROOT / "index.json").read_text(encoding="utf-8"))


def run(index: dict) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "index.json"
        path.write_text(json.dumps(index), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = validate.main(["--index", str(path)])
    return code, out.getvalue()


def entry(index: dict, kind: str, entry_id: str) -> dict:
    return next(e for e in index["entries"] if e["kind"] == kind and e["id"] == entry_id)


class ValidatorTests(unittest.TestCase):
    def mutated(self) -> dict:
        return copy.deepcopy(INDEX)

    def assertFails(self, index: dict, needle: str) -> None:
        code, out = run(index)
        self.assertEqual(code, 1, out)
        self.assertIn(needle, out)

    def test_repository_index_passes(self):
        code, out = run(self.mutated())
        self.assertEqual(code, 0, out)

    def test_sha_mismatch(self):
        index = self.mutated()
        entry(index, "console", "ejs-nes-fceumm")["files"][0]["sha256"] = "0" * 64
        self.assertFails(index, "sha256 does not match the file")

    def test_size_mismatch(self):
        index = self.mutated()
        entry(index, "controller", "gb-pad")["files"][0]["size"] += 1
        self.assertFails(index, "does not match the file")

    def test_missing_file(self):
        index = self.mutated()
        entry(index, "controller", "gb-pad")["files"].append(
            {"path": "controllers/gb-pad/missing.svg", "size": 1, "sha256": "a" * 64})
        self.assertFails(index, "missing from the repository")

    def test_unsafe_path(self):
        index = self.mutated()
        entry(index, "controller", "gb-pad")["files"][0]["path"] = "../etc/passwd"
        self.assertFails(index, "unsafe or missing path")

    def test_duplicate_id(self):
        index = self.mutated()
        index["entries"].append(copy.deepcopy(entry(index, "game", "db-annalog")))
        self.assertFails(index, "duplicate id")

    def test_missing_schema_field(self):
        index = self.mutated()
        del entry(index, "console", "ejs-gb-mgba")["platform"]
        self.assertFails(index, "missing field 'platform'")

    def test_license_required_and_spdx(self):
        index = self.mutated()
        entry(index, "game", "db-flooder")["license"] = ""
        self.assertFails(index, "license (SPDX id) is required")
        index = self.mutated()
        entry(index, "game", "db-flooder")["license"] = "Freeware"
        self.assertFails(index, "not an accepted SPDX id")

    def test_license_file_must_exist(self):
        index = self.mutated()
        entry(index, "game", "db-flooder")["licenseFile"] = "licenses/nope.txt"
        self.assertFails(index, "does not exist")

    def test_denylisted_title(self):
        index = self.mutated()
        entry(index, "game", "db-flooder")["name"] = "Super Mario Bros"
        self.assertFails(index, "denylist")

    def test_denylist_ignores_unrelated_words(self):
        index = self.mutated()
        entry(index, "game", "db-flooder")["name"] = "Contrast Doomsday Tetrisk"
        code, out = run(index)
        self.assertEqual(code, 0, out)

    def test_copyleft_rom_cannot_be_bundled(self):
        index = self.mutated()
        game = entry(index, "game", "8bit-table-tennis")
        game["license"] = "GPL-3.0-or-later"
        self.assertFails(index, "not in REHOST_OK")

    def test_rom_url_must_be_https(self):
        index = self.mutated()
        entry(index, "game", "db-annalog")["rom"]["url"] = "http://example.com/a.nes"
        self.assertFails(index, "url must be https://")

    def test_game_console_cross_reference(self):
        index = self.mutated()
        entry(index, "game", "db-annalog")["consoles"] = ["gopher64-n64"]
        self.assertFails(index, "is not in the registry")

    def test_game_console_platform_mismatch(self):
        index = self.mutated()
        entry(index, "game", "db-annalog")["consoles"] = ["ejs-gb-mgba"]
        self.assertFails(index, "platform 'nes' != console")

    def test_template_cross_reference(self):
        index = self.mutated()
        entry(index, "template", "01-nes-url-homebrew")["uses"]["controllers"] = ["nope-pad"]
        self.assertFails(index, "uses.controllers 'nope-pad'")

    def test_controller_mapping_uses_known_buttons(self):
        index = self.mutated()
        entry(index, "controller", "gb-pad")["defaultMapping"]["gb"]["turbo"] = "south"
        self.assertFails(index, "is not in buttons")

    def test_console_needs_controller(self):
        index = self.mutated()
        for c in index["entries"]:
            if c["kind"] == "controller":
                c["defaultMapping"].pop("a2600", None)
        self.assertFails(index, "no controller has a defaultMapping for platform 'a2600'")

    def test_version_is_date_based(self):
        index = self.mutated()
        index["version"] = "1.0.0"
        self.assertFails(index, "version must be date based")

    def test_url_pins_dedupe(self):
        pins = validate.url_pins(INDEX["entries"])
        loader = "https://cdn.emulatorjs.org/4.2.3/data/loader.js"
        self.assertIn(loader, pins)
        self.assertGreater(len(pins[loader][3]), 10)


class BuildIndexTests(unittest.TestCase):
    def test_index_is_up_to_date_and_deterministic(self):
        first = build_index.render(build_index.build())
        second = build_index.render(build_index.build())
        self.assertEqual(first, second)
        self.assertEqual(first, (validate.ROOT / "index.json").read_text(encoding="utf-8"))

    def test_held_games_are_not_published(self):
        held = {g["id"] for g in build_index.SPEC["games"] if g.get("hold")}
        published = {e["id"] for e in build_index.build()["entries"]}
        self.assertTrue(held)
        self.assertFalse(held & published)


if __name__ == "__main__":
    unittest.main()
