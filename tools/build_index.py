#!/usr/bin/env python3
"""Rebuild index.json from the files in this repository.

Run from the repository root:

    python3 tools/build_index.py           # write index.json
    python3 tools/build_index.py --check   # fail if index.json is stale

This is the only generator. Every file listed in the index carries its size and
SHA-256, so clients can verify each download. Metadata (names, licenses,
upstream sources) lives in this script for the original entries and in
tools/catalog-spec.json for the EmulatorJS expansion. File hashes are always
computed from the repository, never typed by hand, and no network is used, so
the same commit always produces the same index.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.json"
SPEC = json.loads((ROOT / "tools" / "catalog-spec.json").read_text(encoding="utf-8"))
# Entry version for the original entries (unchanged since 1.0.0).
REGISTRY_VERSION = "1.0.0"
# Catalog release: date-based, matches the git tag (YYYY.MM.DD). Bump on release.
CATALOG_VERSION = "2026.11.29.1"
PUBLISHER = "Game Composer"

JSNES_URL = "https://unpkg.com/jsnes@2.1.0/dist/jsnes.min.js"
JSNES_SHA = "84946f0dae4bcf3b2dfebe84ad3bfeb1dbcb413bd9b1a69e1f45910a95fd7b41"
EJS_URL = "https://cdn.emulatorjs.org/4.2.3/data/loader.js"
EJS_SHA = "69e0903bf1e2f62ced78895e7e511fa26e11316f7eb734925c35e919ba1287b2"
TT_URL = "https://github.com/mike42/8bit-table-tennis/releases/download/v1.0/table_tennis_v1.0.nes"
TT_SHA = "05122457672f95fcf2ee518c3f37e506617725c2d031100b1b1c8b7785068ea3"
PB_URL = ("https://raw.githubusercontent.com/eoinjordan/snes-studio/"
          "6582d92d990ab91bed24064a431c757c576b16f4/web/public/roms/pocket-bugs.sfc")
PB_SHA = "f1e3c67382b2de3a4dc25fffe0f026085977b0ab4169d9b5181b93674a69efad"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def file_entry(path: Path) -> dict:
    return {"path": path.relative_to(ROOT).as_posix(), "size": path.stat().st_size, "sha256": sha256(path)}


def files_under(directory: str) -> list[dict]:
    base = ROOT / directory
    return [file_entry(p) for p in sorted(base.rglob("*")) if p.is_file() and p.name != ".DS_Store"]


def common(kind: str, entry_id: str, **fields) -> dict:
    entry = {"kind": kind, "id": entry_id, "version": fields.pop("version", REGISTRY_VERSION),
             "publisher": fields.pop("publisher", PUBLISHER), **fields}
    files = entry.get("files", [])
    entry["size"] = sum(item["size"] for item in files) + sum(a.get("size", 0) for a in entry.get("assets", []) if not a.get("bundled"))
    entry["verified"] = all(item.get("sha256") for item in files) and all(a.get("sha256") for a in entry.get("assets", []))
    return entry


# ---------------------------------------------------------------- consoles
NES_BUTTONS = ["a", "b", "start", "select", "dpad"]
SNES_BUTTONS = ["a", "b", "x", "y", "l", "r", "start", "select", "dpad"]

CONSOLES = [
    common(
        "console", "jsnes-nes",
        name="JSNES (NES)", version="2.1.0",
        description="Browser NES emulator JSNES 2.1.0 served from a tiny Python player inside the sandbox.",
        platform="nes", model="NES-compatible",
        emulator={"name": "JSNES", "version": "2.1.0",
                  "source": {"url": JSNES_URL, "sha256": JSNES_SHA, "maxBytes": 1048576},
                  "license": "Apache-2.0", "sourceUrl": "https://github.com/bfirsh/jsnes"},
        license="Apache-2.0", licenseFile="licenses/jsnes-Apache-2.0.txt",
        supportedControls=NES_BUTTONS, tags=["nes", "8-bit", "browser"],
        icon=file_entry(ROOT / "consoles/jsnes-nes/icon.svg"),
        buildContext="consoles/jsnes-nes/image",
        manifest={
            "environment": {"os": "linux", "distribution": "alpine", "build": "./image",
                            "command": ["/usr/bin/env"], "args": [], "workingDir": "/gamecomposer", "env": {}},
            "emulator": {"source": {"url": JSNES_URL, "sha256": JSNES_SHA, "maxBytes": 1048576},
                         "executable": "/usr/local/bin/python", "args": ["/opt/player/serve.py", "{game}"]},
            "resources": {"cpus": 1, "memory": "256MiB"},
            "outputs": {"video": "browser-local", "audio": "browser-local", "port": 8080},
        },
        files=files_under("consoles/jsnes-nes"),
    ),
    common(
        "console", "emulatorjs-snes",
        name="EmulatorJS (SNES)", version="4.2.3",
        description="EmulatorJS 4.2.3 SNES core loaded by the browser from the pinned EmulatorJS CDN.",
        platform="snes", model="SNES-compatible",
        emulator={"name": "EmulatorJS", "version": "4.2.3",
                  "source": {"url": EJS_URL, "sha256": EJS_SHA, "maxBytes": 1048576},
                  "license": "GPL-3.0", "sourceUrl": "https://github.com/EmulatorJS/EmulatorJS"},
        license="GPL-3.0", licenseNote="Emulator is fetched from the EmulatorJS CDN at run time; it is not redistributed here. The license field is EmulatorJS's; its snes9x core has its own non-commercial licence.",
        supportedControls=SNES_BUTTONS, tags=["snes", "16-bit", "browser"],
        icon=file_entry(ROOT / "consoles/emulatorjs-snes/icon.svg"),
        buildContext="consoles/emulatorjs-snes/image",
        manifest={
            "environment": {"os": "linux", "distribution": "alpine", "build": "./image",
                            "command": ["/usr/bin/env"], "args": [], "workingDir": "/gamecomposer", "env": {}},
            "emulator": {"source": {"url": EJS_URL, "sha256": EJS_SHA, "maxBytes": 1048576},
                         "executable": "/usr/local/bin/python", "args": ["/opt/player/serve.py", "{game}"]},
            "resources": {"cpus": 1, "memory": "512MiB"},
            "outputs": {"video": "browser-local", "audio": "browser-local", "port": 8084},
        },
        files=files_under("consoles/emulatorjs-snes"),
    ),
]

# ------------------------------------------------------------------- games
GAMES = [
    common(
        "game", "8bit-table-tennis",
        name="8-Bit Table Tennis", version="1.0", publisher="Michael Billington (mike42)",
        description="Two-player table tennis homebrew for the NES. Up/Down to move, A to serve.",
        platform="nes", consoles=["jsnes-nes"], license="MIT",
        licenseFile="licenses/8bit-table-tennis-MIT.txt",
        sourceUrl="https://github.com/mike42/8bit-table-tennis",
        tags=["nes", "sports", "homebrew", "2-player"],
        cover=file_entry(ROOT / "games/8bit-table-tennis/cover.svg"),
        rom={"fileName": "table_tennis_v1.0.nes", "bundled": True,
             "path": "games/8bit-table-tennis/table_tennis_v1.0.nes",
             "url": TT_URL, "sha256": TT_SHA,
             "size": (ROOT / "games/8bit-table-tennis/table_tennis_v1.0.nes").stat().st_size},
        files=files_under("games/8bit-table-tennis"),
    ),
    common(
        "game", "pocket-bugs",
        name="Pocket Bugs", version="1.1.1", publisher="Eoin Jordan (snes-studio)",
        description="Garden-bug battler for the SNES built with SNES Studio. Catch bugs, battle in backyard tournaments.",
        platform="snes", consoles=["emulatorjs-snes"], license="MIT",
        licenseFile="licenses/snes-studio-MIT.txt",
        sourceUrl="https://github.com/eoinjordan/snes-studio",
        licenseNote="Repository is MIT with CC0 art; the ROM is fetched from the pinned upstream commit and not re-hosted here.",
        tags=["snes", "rpg", "homebrew"],
        cover=file_entry(ROOT / "games/pocket-bugs/cover.svg"),
        rom={"fileName": "pocket-bugs.sfc", "bundled": False, "url": PB_URL, "sha256": PB_SHA, "size": 262144},
        files=files_under("games/pocket-bugs"),
    ),
]
GAMES[1]["size"] += GAMES[1]["rom"]["size"]

# ------------------------------------------------------------- controllers
CONTROLLERS = [
    common(
        "controller", "nes-pad",
        name="NES-style pad", description="Four buttons and a D-pad. Maps onto any W3C standard browser gamepad.",
        license="MIT", tags=["nes", "gamepad"], gamepads=1,
        buttons=["a", "b", "start", "select", "dpad"],
        defaultMapping={"nes": {"a": "south", "b": "east", "start": "start", "select": "back", "dpad": "dpad"}},
        keyboardFallback={"a": "X", "b": "Z", "start": "Enter", "select": "Shift", "dpad": "Arrow keys"},
        targets=["south", "east", "west", "north", "start", "back", "dpad", "lb", "rb"],
        layout=file_entry(ROOT / "controllers/nes-pad/layout.svg"),
        files=files_under("controllers/nes-pad"),
    ),
    common(
        "controller", "snes-pad",
        name="SNES-style pad", description="Six face/shoulder buttons, Start, Select and D-pad.",
        license="MIT", tags=["snes", "gamepad", "six-button"], gamepads=1,
        buttons=SNES_BUTTONS,
        defaultMapping={
            "snes": {"a": "south", "b": "east", "x": "west", "y": "north", "l": "lb", "r": "rb",
                     "start": "start", "select": "back", "dpad": "dpad"},
            "nes": {"a": "south", "b": "east", "start": "start", "select": "back", "dpad": "dpad"},
        },
        keyboardFallback={"a": "X", "b": "Z", "x": "S", "y": "A", "l": "Q", "r": "W",
                          "start": "Enter", "select": "Shift", "dpad": "Arrow keys"},
        targets=["south", "east", "west", "north", "start", "back", "dpad", "lb", "rb"],
        layout=file_entry(ROOT / "controllers/snes-pad/layout.svg"),
        files=files_under("controllers/snes-pad"),
    ),
    common(
        "controller", "keyboard",
        name="Keyboard only", description="No gamepad. The player page reads the keyboard.",
        license="MIT", tags=["keyboard", "nes", "snes"], gamepads=0,
        buttons=["a", "b", "start", "dpad"],
        defaultMapping={"nes": {"a": "south", "b": "east", "start": "start", "dpad": "dpad"},
                        "snes": {"a": "south", "b": "east", "start": "start", "dpad": "dpad"}},
        keyboardFallback={"a": "X", "b": "Z", "start": "Enter", "dpad": "Arrow keys"},
        targets=["south", "east", "west", "north", "start", "back", "dpad"],
        layout=file_entry(ROOT / "controllers/keyboard/layout.svg"),
        files=files_under("controllers/keyboard"),
    ),
]

# --------------------------------------------------------------- templates
TEMPLATE_META = {
    "01-nes-url-homebrew": ("NES URL homebrew", "NES 8-Bit Table Tennis from a pinned URL. The default starter.", ["nes"], ["starter", "url-source"]),
    "02-nes-local-homebrew": ("NES local homebrew", "Same NES game bundled as a local asset; runs offline.", ["nes"], ["offline", "local-asset"]),
    "03-nes-keyboard-first": ("NES keyboard first", "No gamepads, minimal controls, small footprint.", ["nes"], ["keyboard", "small"]),
    "04-nes-resource-boost": ("NES resource boost", "More CPU and memory, restart on failure, longer stop grace.", ["nes"], ["resources"]),
    "05-nes-no-network": ("NES no network", "Fully isolated network mode with a local asset.", ["nes"], ["offline", "isolated"]),
    "06-snes-url-homebrew": ("SNES URL homebrew", "SNES Pocket Bugs via EmulatorJS 4.2.3 from a pinned URL.", ["snes"], ["starter", "url-source"]),
    "07-snes-local-homebrew": ("SNES local homebrew", "Pocket Bugs as a local asset; fetched from upstream and digest verified at create time.", ["snes"], ["local-asset"]),
    "08-snes-six-button": ("SNES six button", "Two gamepads and full six-button SNES mapping.", ["snes"], ["multiplayer", "six-button"]),
    "09-snes-audio-off": ("SNES audio off", "Browser video with audio disabled.", ["snes"], ["quiet"]),
    "10-console-duo": ("Console duo", "Two sandboxes in one manifest: NES then SNES, dependency ordered.", ["nes", "snes"], ["multi-service"]),
}
TEMPLATE_LINKS = {  # which registry consoles/games/controllers a template uses
    "nes": ("jsnes-nes", "8bit-table-tennis"),
    "snes": ("emulatorjs-snes", "pocket-bugs"),
}


def template_entry(tid: str) -> dict:
    name, description, consoles, tags = TEMPLATE_META[tid]
    base = f"templates/{tid}"
    assets = []
    if tid == "02-nes-local-homebrew" or tid == "05-nes-no-network":
        rom = ROOT / base / "assets/table_tennis_v1.0.nes"
        assets.append({"kind": "game", "title": "8-Bit Table Tennis", "target": "assets/table_tennis_v1.0.nes",
                       "bundled": True, "path": f"{base}/assets/table_tennis_v1.0.nes", "size": rom.stat().st_size,
                       "sha256": sha256(rom), "license": "MIT", "sourceUrl": TT_URL})
    if tid == "07-snes-local-homebrew":
        assets.append({"kind": "game", "title": "Pocket Bugs", "target": "assets/pocket-bugs.sfc",
                       "bundled": False, "url": PB_URL, "size": 262144, "sha256": PB_SHA, "license": "MIT",
                       "sourceUrl": "https://github.com/eoinjordan/snes-studio"})
    text = (ROOT / base / "gamecomposer.yml").read_text()
    for url, sha, title in ((TT_URL, TT_SHA, "8-Bit Table Tennis"), (PB_URL, PB_SHA, "Pocket Bugs")):
        if url in text:
            assets.append({"kind": "game", "title": title, "bundled": False, "url": url, "sha256": sha,
                           "size": 40976 if sha == TT_SHA else 262144, "license": "MIT", "fetchedAt": "run"})
    for url, sha, title, lic in ((JSNES_URL, JSNES_SHA, "JSNES 2.1.0", "Apache-2.0"), (EJS_URL, EJS_SHA, "EmulatorJS 4.2.3 loader", "GPL-3.0")):
        if url in text:
            assets.append({"kind": "emulator", "title": title, "bundled": False, "url": url, "sha256": sha,
                           "license": lic, "fetchedAt": "run"})
    return common(
        "template", tid, name=name, description=description, consoles=consoles, tags=tags,
        license="MIT", uses={
            "consoles": [TEMPLATE_LINKS[c][0] for c in consoles],
            "games": [TEMPLATE_LINKS[c][1] for c in consoles],
            "controllers": ["snes-pad" if "snes" in consoles else ("keyboard" if "keyboard" in tid else "nes-pad")],
        },
        manifest=file_entry(ROOT / base / "gamecomposer.yml"),
        icon=file_entry(ROOT / ("consoles/emulatorjs-snes/icon.svg" if consoles == ["snes"] else "consoles/jsnes-nes/icon.svg")),
        assets=assets, files=files_under(base),
    )


# ------------------------------------------- EmulatorJS expansion (spec)
def _unique(items: list) -> list:
    return list(dict.fromkeys(items))


def spec_console(console: dict) -> dict:
    cid = console["id"]
    files = files_under(f"consoles/{cid}")
    source = {"url": EJS_URL, "sha256": EJS_SHA, "maxBytes": 1048576}
    return {
        "kind": "console", "id": cid, "version": console["version"], "publisher": PUBLISHER,
        "name": console["name"],
        "description": f"{console['emulatorName']} for {console['platform'].upper()} in a Linux guest, served to the browser.",
        "license": console["license"], "licenseNote": console["licenseNote"],
        "platform": console["platform"], "model": console["model"],
        "emulator": {"name": console["emulatorName"], "version": "4.2.3", "source": dict(source),
                     "license": "GPL-3.0", "sourceUrl": "https://github.com/EmulatorJS/EmulatorJS"},
        "core": console["core"],
        "supportedControls": sorted({button for c in SPEC["controllers"]
                                     for platform, mapping in c["defaultMapping"].items()
                                     if platform == console["platform"] for button in mapping}),
        "tags": _unique([console["platform"], "emulatorjs", "browser", console["core"]]),
        "icon": file_entry(ROOT / f"consoles/{cid}/icon.svg"),
        "buildContext": f"consoles/{cid}/image",
        "manifest": {
            "environment": {"os": "linux", "distribution": "alpine", "build": "./image",
                            "command": ["/usr/bin/env"], "args": [], "workingDir": "/gamecomposer", "env": {}},
            "emulator": {"source": dict(source), "executable": "/usr/local/bin/python",
                         "args": ["/opt/player/serve.py", "{game}"]},
            "resources": {"cpus": 1, "memory": "512MiB"},
            "outputs": {"video": "browser-local", "audio": "browser-local", "port": console["port"]},
        },
        "files": files, "size": sum(f["size"] for f in files), "verified": True,
    }


def spec_controller(controller: dict) -> dict:
    cid = controller["id"]
    entry = {k: v for k, v in controller.items() if k not in ("core", "files")}
    entry.update(kind="controller", publisher=PUBLISHER,
                 layout=file_entry(ROOT / f"controllers/{cid}/layout.svg"),
                 files=files_under(f"controllers/{cid}"))
    entry["size"] = sum(f["size"] for f in entry["files"])
    entry["verified"] = True
    return entry


def spec_game(game: dict) -> dict:
    lic = file_entry(ROOT / game["licenseFile"])
    return {
        "kind": "game", "id": game["id"], "version": game.get("version", "1.0.0"),
        "publisher": game["publisher"], "name": game["name"], "description": game["description"],
        "platform": game["platform"], "consoles": game["consoles"], "license": game["license"],
        "licenseFile": game["licenseFile"], "sourceUrl": game["sourceUrl"], "tags": game["tags"],
        "rom": {"fileName": game["fileName"], "bundled": False, "url": game["url"],
                "sha256": game["sha256"], "size": game["size"]},
        "files": [lic], "size": game["size"], "verified": True,
    }


def build() -> dict:
    live = [g for g in SPEC["games"] if not g.get("hold")]
    entries = ([template_entry(t) for t in TEMPLATE_META]
               + CONSOLES + [spec_console(c) for c in SPEC["consoles"]]
               + GAMES + [spec_game(g) for g in live]
               + CONTROLLERS + [spec_controller(c) for c in SPEC["controllers"]])
    return {
        "schemaVersion": 1,
        "name": "kitty-registry",
        "version": CATALOG_VERSION,
        "kinds": ["template", "console", "game", "controller"],
        "policy": "Only freely redistributable homebrew games. No commercial ROMs, BIOS, firmware or box art.",
        "entries": entries,
    }


def render(index: dict) -> str:
    return json.dumps(index, indent=2, ensure_ascii=False) + "\n"


# ------------------------------------------------- README catalog section
README = ROOT / "README.md"
CATALOG_START = "<!-- catalog:start (generated by tools/build_index.py, do not edit) -->"
CATALOG_END = "<!-- catalog:end -->"


def _cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def catalog_markdown(index: dict) -> str:
    by_kind = {k: [e for e in index["entries"] if e["kind"] == k] for k in index["kinds"]}
    consoles = {e["id"]: e for e in by_kind["console"]}
    lines = [CATALOG_START, "",
             f"Catalog `{index['version']}`: **{len(by_kind['console'])} consoles**, "
             f"**{len(by_kind['game'])} games**, **{len(by_kind['controller'])} controllers**, "
             f"**{len(by_kind['template'])} templates** ({len(index['entries'])} entries).", ""]
    lines += [f"### Consoles ({len(by_kind['console'])})", "",
              "| id | Name | Platform | Emulator / core | License |", "|---|---|---|---|---|"]
    for e in by_kind["console"]:
        emu = e["emulator"]
        core = (f"EmulatorJS {emu['version']} / {emu['name']} (`{e['core']}`)" if e.get("core")
                else f"{emu['name']} {emu['version']}")
        lines.append(f"| `{e['id']}` | {_cell(e['name'])} | {e['platform']} | {_cell(core)} | {e['license']} |")
    lines += ["", f"### Games ({len(by_kind['game'])})", "",
              "| id | Name | Platform | Author | License | ROM |", "|---|---|---|---|---|---|"]
    for e in sorted(by_kind["game"], key=lambda g: (g["platform"], g["name"].lower())):
        rom = "stored here" if e["rom"].get("bundled") else "URL + SHA-256"
        lines.append(f"| `{e['id']}` | [{_cell(e['name'])}]({e['sourceUrl']}) | {e['platform']} | "
                     f"{_cell(e['publisher'])} | [{e['license']}]({e['licenseFile']}) | {rom} |")
    lines += ["", f"### Controllers ({len(by_kind['controller'])})", "",
              "| id | Name | Platforms | Buttons |", "|---|---|---|---|"]
    for e in by_kind["controller"]:
        known = [p for p in e["defaultMapping"] if any(c["platform"] == p for c in consoles.values())]
        lines.append(f"| `{e['id']}` | {_cell(e['name'])} | {', '.join(known)} | {', '.join(e['buttons'])} |")
    lines += ["", f"### Templates ({len(by_kind['template'])})", "",
              "| id | Name | Platforms | What it shows |", "|---|---|---|---|"]
    for e in by_kind["template"]:
        lines.append(f"| `{e['id']}` | {_cell(e['name'])} | {', '.join(e['consoles'])} | {_cell(e['description'])} |")
    lines += ["", CATALOG_END]
    return "\n".join(lines)


def render_readme(index: dict) -> str | None:
    if not README.is_file():
        return None
    text = README.read_text(encoding="utf-8")
    start, end = text.find(CATALOG_START), text.find(CATALOG_END)
    if start < 0 or end < start:
        return None
    return text[:start] + catalog_markdown(index) + text[end + len(CATALOG_END):]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="exit 1 if index.json differs from a fresh build")
    args = parser.parse_args(argv)
    index = build()
    text = render(index)
    counts = {k: sum(1 for e in index["entries"] if e["kind"] == k) for k in index["kinds"]}
    summary = ", ".join(f"{n} {k}s" for k, n in counts.items())
    readme = render_readme(index)
    if args.check:
        current = INDEX.read_text(encoding="utf-8") if INDEX.is_file() else ""
        stale = []
        if current != text:
            stale.append("index.json")
        if readme is not None and readme != README.read_text(encoding="utf-8"):
            stale.append("README.md catalog section")
        if stale:
            print(f"{' and '.join(stale)} out of date: run python3 tools/build_index.py", file=sys.stderr)
            return 1
        print(f"index.json and README catalog are up to date ({summary})")
        return 0
    INDEX.write_text(text, encoding="utf-8")
    if readme is not None:
        README.write_text(readme, encoding="utf-8")
    print(f"index.json: {len(index['entries'])} entries ({summary})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
