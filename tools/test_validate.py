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

    # ---- every source may be local (repo path) or remote (URL + SHA-256) ----
    def local_pin(self, path: str) -> dict:
        data = (validate.ROOT / path).read_bytes()
        return {"path": path, "size": len(data), "sha256": validate.sha256_bytes(data)}

    def remote_pin(self) -> dict:
        return {"url": "https://example.com/file.bin", "sha256": "b" * 64, "size": 10}

    def test_console_emulator_local_form(self):
        index = self.mutated()
        console = entry(index, "console", "jsnes-nes")
        source = dict(self.local_pin("consoles/jsnes-nes/image/jsnes.min.js"), maxBytes=1048576)
        console["emulator"]["source"] = source
        console["manifest"]["emulator"]["source"] = dict(source)
        code, out = run(index)
        self.assertEqual(code, 0, out)

    def test_console_emulator_remote_form_is_the_default(self):
        source = entry(self.mutated(), "console", "ejs-md-genesis")["emulator"]["source"]
        self.assertTrue(source["url"].startswith("https://"))
        self.assertNotIn("path", source)

    def test_source_cannot_be_both_local_and_remote(self):
        index = self.mutated()
        console = entry(index, "console", "ejs-gb-mgba")
        source = dict(console["emulator"]["source"], path="consoles/ejs-gb-mgba/image/serve.py")
        console["emulator"]["source"] = source
        console["manifest"]["emulator"]["source"] = dict(source)
        self.assertFails(index, "not both")

    def test_source_needs_path_or_url(self):
        index = self.mutated()
        console = entry(index, "console", "ejs-gb-mgba")
        console["emulator"]["source"] = {"sha256": "c" * 64}
        console["manifest"]["emulator"]["source"] = {"sha256": "c" * 64}
        self.assertFails(index, "needs path (local file) or url (remote file)")

    def test_console_build_context_remote_form(self):
        index = self.mutated()
        entry(index, "console", "ejs-lynx-handy")["buildContext"] = self.remote_pin()
        code, out = run(index)
        self.assertEqual(code, 0, out)

    def test_console_build_context_remote_must_be_https(self):
        index = self.mutated()
        entry(index, "console", "ejs-lynx-handy")["buildContext"] = dict(self.remote_pin(), url="ftp://x/ctx.tar")
        self.assertFails(index, "url must be https://")

    def test_console_build_context_local_must_be_safe(self):
        index = self.mutated()
        entry(index, "console", "ejs-lynx-handy")["buildContext"] = "../outside"
        self.assertFails(index, "safe repo-relative path")

    def test_game_rom_local_form_without_url(self):
        index = self.mutated()
        rom = entry(index, "game", "8bit-table-tennis")["rom"]
        rom.pop("url")
        code, out = run(index)
        self.assertEqual(code, 0, out)

    def test_game_rom_remote_form(self):
        rom = entry(self.mutated(), "game", "tree-jumper-lynx")["rom"]
        self.assertFalse(rom["bundled"])
        self.assertTrue(rom["url"].startswith("https://raw.githubusercontent.com/"))

    def test_controller_layout_remote_form(self):
        index = self.mutated()
        controller = entry(index, "controller", "md-pad")
        controller["layout"] = self.remote_pin()
        code, out = run(index)
        self.assertEqual(code, 0, out)
        self.assertIn("https://example.com/file.bin", validate.url_pins(index["entries"]))

    def test_controller_layout_remote_needs_sha(self):
        index = self.mutated()
        controller = entry(index, "controller", "md-pad")
        controller["layout"] = {"url": "https://example.com/layout.svg", "size": 10}
        self.assertFails(index, "sha256 must be 64 lowercase hex characters")

    def test_template_manifest_remote_form(self):
        index = self.mutated()
        entry(index, "template", "06-snes-url-homebrew")["manifest"] = self.remote_pin()
        code, out = run(index)
        self.assertEqual(code, 0, out)

    def test_template_asset_local_and_remote_forms(self):
        assets = entry(self.mutated(), "template", "02-nes-local-homebrew")["assets"]
        self.assertTrue(any(a.get("bundled") and a.get("path") for a in assets))
        assets = entry(self.mutated(), "template", "07-snes-local-homebrew")["assets"]
        self.assertTrue(any(not a.get("bundled") and a.get("url") for a in assets))

    # ---- emulator cores with their own licence ----
    def test_core_license_ref_needs_note(self):
        index = self.mutated()
        entry(index, "console", "ejs-md-picodrive")["licenseNote"] = ""
        self.assertFails(index, "needs a licenseNote")

    def test_core_license_ref_only_for_consoles(self):
        index = self.mutated()
        entry(index, "game", "db-flooder")["license"] = "LicenseRef-PicoDrive"
        self.assertFails(index, "only accepted for console entries")

    def test_url_pins_dedupe(self):
        pins = validate.url_pins(INDEX["entries"])
        loader = "https://cdn.emulatorjs.org/4.2.3/data/loader.js"
        self.assertIn(loader, pins)
        self.assertGreater(len(pins[loader][3]), 10)


class BuildPlayersTests(unittest.TestCase):
    def test_player_pages_are_up_to_date(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        done = subprocess.run([node, str(validate.ROOT / "tools" / "build_players.cjs"), "--check"],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_template_pages_show_the_game_their_template_runs(self):
        import re
        import shutil
        import subprocess
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        script = "console.log(JSON.stringify(require(process.argv[1]).templatePages()))"
        done = subprocess.run([node, "-e", script, str(validate.ROOT / "tools" / "build_players.cjs")],
                              capture_output=True, text=True, check=True)
        pages = json.loads(done.stdout)
        index = json.loads((validate.ROOT / "index.json").read_text(encoding="utf-8"))
        templates = {e["id"]: e for e in index["entries"] if e["kind"] == "template"}
        shipped = sorted(f["path"] for e in templates.values() for f in e["files"] if f["path"].endswith("/player.html"))
        self.assertEqual(sorted(p["path"] for p in pages), shipped, "every shipped template player is generated")
        for page in pages:
            template = templates[page["path"].split("/")[1]]
            titles = {a.get("title") for a in template.get("assets", [])}
            self.assertIn(page["game"], titles, page["path"])
            html = (validate.ROOT / page["path"]).read_text(encoding="utf-8")
            self.assertIn("KITTY PLAYER SHELL v1", html, page["path"])
            config = json.loads(re.search(r"window\.__GC_PLAYER_CONFIG__ = ([\s\S]*?);\n", html).group(1))
            self.assertEqual((config["game"], config["platform"], config["engine"]),
                             (page["game"], page["platform"], page["engine"]), page["path"])
            self.assertIn(f"<title>{page['game']} · Kitty player</title>", html, page["path"])

    def test_template_manifest_reader(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        text = ("apiVersion: x\nservices:\n  nes:\n    environment:\n      build: ./image-nes  # comment\n"
                "    game:\n      title: \"Kit's Game\"\n      platform: nes\nother:\n  title: no\n")
        script = "console.log(JSON.stringify(require(process.argv[1]).templateServices(process.argv[2])))"
        done = subprocess.run([node, "-e", script, str(validate.ROOT / "tools" / "build_players.cjs"), text],
                              capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(done.stdout), {"nes": {"build": "./image-nes", "title": "Kit's Game", "platform": "nes"}})

    def test_emulatorjs_images_ship_the_checkpoint_server(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if node is None:
            self.skipTest("node is not installed")
        script = "console.log(JSON.stringify(require(process.argv[1]).pages().map((p) => [p.path, p.engine])))"
        done = subprocess.run([node, "-e", script, str(validate.ROOT / "tools" / "build_players.cjs")],
                              capture_output=True, text=True, check=True)
        server = (validate.ROOT / "tools" / "player-shell" / "emulatorjs-serve.py").read_bytes()
        engines = {}
        for page, engine in json.loads(done.stdout):
            engines[engine] = engines.get(engine, 0) + 1
            serve = (validate.ROOT / page).parent / "serve.py"
            if engine == "emulatorjs":
                self.assertEqual(serve.read_bytes(), server, f"{serve} is not the checkpoint server")
            else:
                self.assertNotEqual(serve.read_bytes(), server, f"{serve} must keep its own server")
        self.assertEqual(engines.get("emulatorjs"), 24)

    def test_checkpoint_server_round_trip(self):
        import hashlib
        import importlib.util
        import threading
        import urllib.error
        import urllib.request
        spec = importlib.util.spec_from_file_location(
            "ejs_serve", validate.ROOT / "tools" / "player-shell" / "emulatorjs-serve.py")
        serve = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(serve)
        with tempfile.TemporaryDirectory() as tmp:
            rom = Path(tmp) / "game.rom"
            rom.write_bytes(b"rom bytes")
            server = serve.ThreadingHTTPServer(("127.0.0.1", 0), serve.Player)
            server.rom, server.save_dir, server.assets = rom, Path(tmp) / "saves", {}
            threading.Thread(target=server.serve_forever, daemon=True).start()
            base = f"http://127.0.0.1:{server.server_address[1]}"

            def call(method="GET", data=None, origin=base, slot=1):
                headers = {"X-Game-Composer": "checkpoint", "Content-Type": "application/octet-stream"}
                if origin:
                    headers["Origin"] = origin
                request = urllib.request.Request(f"{base}/checkpoint/snes9x/{slot}", data=data, method=method, headers=headers)
                try:
                    with urllib.request.urlopen(request) as reply:
                        return reply.status, reply.read()
                except urllib.error.HTTPError as error:
                    return error.code, b""
            try:
                self.assertEqual(call(), (404, b""))
                self.assertEqual(call("POST", b"state", origin="http://evil.example"), (403, b""))
                self.assertEqual(call("POST", b"state"), (204, b""))
                self.assertEqual(call(), (200, b"state"))
                saved = (Path(tmp) / "saves" / "emulatorjs" / "snes9x" / hashlib.sha256(b"rom bytes").hexdigest()
                         / "slot-1.state")
                self.assertTrue(saved.read_bytes().startswith(b"KITTY-EJS-1\n"))
                saved.write_bytes(saved.read_bytes()[:-1] + b"X")
                self.assertEqual(call(), (422, b""))
            finally:
                server.shutdown()
                server.server_close()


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
