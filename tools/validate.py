#!/usr/bin/env python3
"""Validate the Kitty Registry. Standard library only.

    python3 tools/validate.py            # offline checks (what CI runs on every push)
    python3 tools/validate.py --online   # also download every pinned URL and check its SHA-256

Checks:
  * index.json shape and per-kind schema
  * ids are unique and well formed
  * every file source is local ({path, size, sha256}, checked against the bytes
    here) or remote ({url, sha256, size|maxBytes}, https only, checked by --online),
    for every kind: console emulators and build contexts, game ROMs,
    controller layouts, template manifests and assets
  * every file has a size and sha256 that match the bytes in this repository,
    and no file under an entry folder is left out of the index
  * every license is a known SPDX id and every licenseFile exists
  * console / game / controller / template cross-references resolve
  * no commercial titles (denylist) and no game without a free license;
    a game's bytes are stored here only under a licence that allows it
  * --online: each pinned upstream URL serves the exact bytes it is pinned to

Exit code 0 means no errors. Warnings never fail the run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
KINDS = ("template", "console", "game", "controller")
ENTRY_DIRS = {"template": "templates", "console": "consoles", "game": "games", "controller": "controllers"}
ENTRY_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
MAX_INDEX_BYTES = 4 * 1024 * 1024   # same caps as the client (gamecomposer/registry.py)
MAX_FILE_BYTES = 32 * 1024 * 1024
IGNORED_NAMES = {".DS_Store"}

# SPDX ids accepted for entries. Anything else needs a maintainer to extend this list.
SPDX = {
    "MIT", "MIT-0", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Zlib", "Unlicense", "CC0-1.0",
    "CC-BY-3.0", "CC-BY-4.0", "CC-BY-SA-3.0", "CC-BY-SA-4.0", "FSFAP", "WTFPL", "0BSD", "MPL-2.0",
    "GPL-2.0", "GPL-2.0-only", "GPL-2.0-or-later", "GPL-3.0", "GPL-3.0-only", "GPL-3.0-or-later",
    "LGPL-2.1", "LGPL-2.1-only", "LGPL-2.1-or-later", "LGPL-3.0", "LGPL-3.0-only", "LGPL-3.0-or-later",
    "AGPL-3.0", "AGPL-3.0-only", "AGPL-3.0-or-later",
}
# Emulator cores with their own non-SPDX licence. Accepted only on console
# entries, which must then explain the terms in licenseNote. The core bytes are
# never stored here: the player fetches them from a pinned CDN at run time.
CORE_LICENSE_REFS = {"LicenseRef-Genesis-Plus-GX", "LicenseRef-PicoDrive", "LicenseRef-Snes9x"}
# Licences under which this repository may store a game's own bytes. Copyleft
# licences are excluded on purpose: re-hosting them carries source obligations,
# so those games stay URL + SHA-256 pinned.
REHOST_OK = {"MIT", "MIT-0", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Zlib", "Unlicense",
             "CC0-1.0", "CC-BY-3.0", "CC-BY-4.0", "FSFAP", "WTFPL", "0BSD"}

# Commercial franchises and titles that must never appear as a game entry.
# Matched case-insensitively as whole words against a game's id, name and ROM file name.
DENYLIST = [
    "super mario", "mario bros", "mario kart", "zelda", "metroid", "pokemon", "pokémon", "kirby",
    "donkey kong", "star fox", "f-zero", "earthbound", "fire emblem", "smash bros", "wario",
    "sonic the hedgehog", "streets of rage", "phantasy star", "golden axe", "ecco the dolphin",
    "final fantasy", "dragon quest", "chrono trigger", "secret of mana", "kingdom hearts",
    "mega man", "megaman", "street fighter", "resident evil", "castlevania", "metal gear",
    "contra", "gradius", "bomberman", "tetris", "pac-man", "pacman", "galaga", "dig dug",
    "space invaders", "frogger", "pitfall", "river raid", "adventure island", "bubble bobble",
    "double dragon", "ninja gaiden", "punch-out", "duck hunt", "excitebike", "ice climber",
    "teenage mutant ninja turtles", "tmnt", "spider-man", "batman", "star wars", "disney",
    "mortal kombat", "tekken", "crash bandicoot", "spyro", "doom", "quake", "minecraft",
]
DENY_RE = [re.compile(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", re.I) for term in DENYLIST]

COMMON = {"kind": str, "id": str, "name": str, "version": str, "publisher": str, "license": str,
          "description": str, "tags": list, "files": list, "size": int, "verified": bool}
SCHEMA = {
    "template": {"manifest": dict, "consoles": list, "uses": dict, "assets": list, "icon": dict},
    "console": {"platform": str, "model": str, "emulator": dict, "supportedControls": list,
                "buildContext": (str, dict), "manifest": dict, "icon": dict},
    "game": {"platform": str, "consoles": list, "rom": dict, "sourceUrl": str, "licenseFile": str},
    "controller": {"buttons": list, "defaultMapping": dict, "keyboardFallback": dict, "targets": list,
                   "gamepads": int, "layout": dict},
}


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, where: str, message: str) -> None:
        self.errors.append(f"{where}: {message}")

    def warn(self, where: str, message: str) -> None:
        self.warnings.append(f"{where}: {message}")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_path(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return bool(path) and not path.startswith("/") and "\\" not in path and not any(
        p in {"", ".", ".."} for p in parts)


def check_pin(rep: Report, where: str, item, *, local: bool) -> str | None:
    """Check a {path, size, sha256} pin; when local, against the bytes in the repo."""
    if not isinstance(item, dict):
        rep.error(where, "must be an object with path, size and sha256")
        return None
    path, size, digest = item.get("path"), item.get("size"), item.get("sha256")
    if not isinstance(path, str) or not safe_path(path):
        rep.error(where, f"unsafe or missing path {path!r}")
        return None
    if not isinstance(size, int) or isinstance(size, bool) or size < 0:
        rep.error(where, f"{path}: size must be a non-negative integer")
    if not isinstance(digest, str) or not SHA256.match(digest):
        rep.error(where, f"{path}: sha256 must be 64 lowercase hex characters")
        return path
    if local:
        target = ROOT / path
        if not target.is_file():
            rep.error(where, f"{path}: file is missing from the repository")
            return path
        data = target.read_bytes()
        if len(data) > MAX_FILE_BYTES:
            rep.error(where, f"{path}: {len(data)} bytes exceeds the client cap of {MAX_FILE_BYTES}")
        if len(data) != size:
            rep.error(where, f"{path}: size {size} does not match the file ({len(data)} bytes)")
        if sha256_bytes(data) != digest:
            rep.error(where, f"{path}: sha256 does not match the file")
    return path


def check_url_pin(rep: Report, where: str, item, *, size_key: str = "size") -> None:
    if not isinstance(item, dict):
        rep.error(where, "must be an object")
        return
    url = item.get("url")
    if not isinstance(url, str) or not url.startswith("https://"):
        rep.error(where, f"url must be https:// (got {url!r})")
    if not isinstance(item.get("sha256"), str) or not SHA256.match(item["sha256"]):
        rep.error(where, "sha256 must be 64 lowercase hex characters")
    if size_key in item and (not isinstance(item[size_key], int) or item[size_key] <= 0):
        rep.error(where, f"{size_key} must be a positive integer")


def is_remote(item) -> bool:
    return isinstance(item, dict) and "url" in item and "path" not in item


def check_source(rep: Report, where: str, item, *, size_key: str = "size") -> None:
    """A file source is either local or remote, never both:

    * local:  {"path", "size", "sha256"} - a repo-relative file, checked against the bytes here
    * remote: {"url", "sha256", "size" or "maxBytes"} - an https:// URL, checked by --online
    """
    if not isinstance(item, dict):
        rep.error(where, "must be an object with either path (local) or url (remote)")
        return
    if "path" in item and "url" in item:
        rep.error(where, "give either path (local file) or url (remote file), not both")
    elif "path" in item:
        check_pin(rep, where, item, local=True)
    elif "url" in item:
        check_url_pin(rep, where, item, size_key=size_key)
        if size_key not in item and "size" not in item and "maxBytes" not in item:
            rep.error(where, "a remote source needs size or maxBytes")
    else:
        rep.error(where, "needs path (local file) or url (remote file)")


def check_schema(rep: Report, where: str, entry: dict) -> None:
    for key, typ in {**COMMON, **SCHEMA[entry["kind"]]}.items():
        if key not in entry:
            rep.error(where, f"missing field {key!r}")
        elif not isinstance(entry[key], typ) or (typ is int and isinstance(entry[key], bool)):
            names = " or ".join(t.__name__ for t in typ) if isinstance(typ, tuple) else typ.__name__
            rep.error(where, f"field {key!r} must be {names}")
    if isinstance(entry.get("name"), str) and not entry["name"].strip():
        rep.error(where, "name is empty")
    if isinstance(entry.get("tags"), list) and len(set(map(str, entry["tags"]))) != len(entry["tags"]):
        rep.warn(where, "duplicate tags")


def check_license(rep: Report, where: str, entry: dict) -> None:
    lic = entry.get("license")
    if not isinstance(lic, str) or not lic:
        rep.error(where, "license (SPDX id) is required")
    elif lic in CORE_LICENSE_REFS:
        if entry.get("kind") != "console":
            rep.error(where, f"license {lic!r} is only accepted for console entries")
        elif not str(entry.get("licenseNote", "")).strip():
            rep.error(where, f"license {lic!r} needs a licenseNote that states the core's terms")
    elif lic not in SPDX:
        rep.error(where, f"license {lic!r} is not an accepted SPDX id (see SPDX in tools/validate.py)")
    lic_file = entry.get("licenseFile")
    if lic_file is not None:
        if not isinstance(lic_file, str) or not safe_path(lic_file) or not lic_file.startswith("licenses/"):
            rep.error(where, f"licenseFile must be a path under licenses/ (got {lic_file!r})")
        elif not (ROOT / lic_file).is_file():
            rep.error(where, f"licenseFile {lic_file} does not exist")
        elif (ROOT / lic_file).stat().st_size < 40:
            rep.error(where, f"licenseFile {lic_file} is too short to be a licence notice")


def check_public_game_policy(rep: Report, where: str, entry: dict) -> None:
    haystack = " ".join(str(entry.get(k, "")) for k in ("id", "name"))
    rom = entry.get("rom") if isinstance(entry.get("rom"), dict) else {}
    haystack += " " + str(rom.get("fileName", ""))
    haystack = haystack.replace("-", " ").replace("_", " ")
    for term, rx in zip(DENYLIST, DENY_RE):
        if rx.search(haystack) or rx.search(haystack.replace(" ", "-")):
            rep.error(where, f"matches commercial-title denylist term {term!r}")
    if not entry.get("licenseFile"):
        rep.error(where, "games must ship a licenseFile under licenses/")
    if rom.get("bundled"):
        if entry.get("license") not in REHOST_OK:
            rep.error(where, f"ROM bytes are stored here but {entry.get('license')!r} is not in REHOST_OK; "
                             "pin it by URL + SHA-256 instead")


def check_game_source(rep: Report, where: str, entry: dict) -> None:
    rom = entry.get("rom")
    if not isinstance(rom, dict) or not rom:
        rep.error(where, "rom requires a direct HTTPS source or a pinned local file")
        return
    if not isinstance(rom.get("fileName"), str) or not rom["fileName"].strip():
        rep.error(where, "rom.fileName is required")
    if not isinstance(rom.get("bundled"), bool):
        rep.error(where, "rom.bundled must be true or false")
    if type(rom.get("size")) is not int or not 0 < rom["size"] <= MAX_FILE_BYTES:
        rep.error(where, f"rom.size must be a positive integer no greater than {MAX_FILE_BYTES}")
    if not rom.get("bundled") or "url" in rom:
        # A bundled file may keep its pinned upstream source for attribution.
        check_url_pin(rep, f"{where}.rom", rom)
    if rom.get("bundled"):
        path = rom.get("path")
        if not isinstance(path, str) or not safe_path(path):
            rep.error(where, "bundled rom.path must name a safe repo-relative file")
            return
        pins = {f.get("path"): f for f in entry.get("files", []) if isinstance(f, dict)}
        if path not in pins:
            rep.error(where, "bundled rom.path must be listed in files")
        elif (pins[path].get("sha256"), pins[path].get("size")) != (rom.get("sha256"), rom.get("size")):
            rep.error(where, "bundled ROM SHA-256 or size differs from its file pin")
    elif "path" in rom:
        rep.error(where, "a ROM that is not bundled must not have a path")


def collect_pins(entry: dict) -> list[tuple[str, dict]]:
    pins = [(f"files[{n}]", f) for n, f in enumerate(entry.get("files", []))]
    for key in ("icon", "cover", "layout", "manifest"):
        value = entry.get(key)
        if isinstance(value, dict) and "path" in value:
            pins.append((key, value))
    return pins


def remote_sources(entry: dict) -> list[tuple[str, dict]]:
    """Asset fields given as a remote {url, sha256, size} instead of a local path."""
    found = [(key, entry[key]) for key in ("icon", "cover", "layout", "manifest") if is_remote(entry.get(key))]
    if is_remote(entry.get("buildContext")):
        found.append(("buildContext", entry["buildContext"]))
    return found


def check_entry(rep: Report, n: int, entry, seen: set) -> None:
    where = f"entries[{n}]"
    if not isinstance(entry, dict) or entry.get("kind") not in KINDS:
        rep.error(where, f"kind must be one of {', '.join(KINDS)}")
        return
    eid = entry.get("id")
    where = f"{entry['kind']}/{eid}"
    if not isinstance(eid, str) or not ENTRY_ID.match(eid):
        rep.error(where, "id must match ^[a-z0-9][a-z0-9-]{0,62}$")
    if eid in seen:
        rep.error(where, "duplicate id (ids are unique across all kinds)")
    seen.add(eid)
    check_schema(rep, where, entry)
    check_license(rep, where, entry)
    listed = set()
    for label, pin in collect_pins(entry):
        path = check_pin(rep, f"{where}.{label}", pin, local=True)
        if label.startswith("files[") and path:
            if path in listed:
                rep.error(where, f"{path} is listed twice in files")
            listed.add(path)
    for label, pin in collect_pins(entry):
        if not label.startswith("files[") and isinstance(pin, dict) and pin.get("path") not in listed \
                and not str(pin.get("path", "")).startswith(("consoles/", "licenses/")):
            rep.warn(where, f"{label} {pin.get('path')} is not in files")
    for label, source in remote_sources(entry):
        check_source(rep, f"{where}.{label}", source)
    files = [f for f in entry.get("files", []) if isinstance(f, dict)]
    if isinstance(entry.get("size"), int) and entry["kind"] != "template":
        expected = sum(f.get("size", 0) for f in files if isinstance(f.get("size"), int))
        rom = entry.get("rom") if isinstance(entry.get("rom"), dict) else None
        if rom and not rom.get("bundled") and isinstance(rom.get("size"), int):
            alternatives = {expected + rom["size"], rom["size"]}
        else:
            alternatives = {expected}
        if entry["size"] not in alternatives:
            rep.warn(where, f"size {entry['size']} differs from the sum of its files ({expected})")
    if entry.get("verified") is not True:
        rep.warn(where, "verified is not true")
    kind = entry["kind"]
    if kind == "game":
        check_game_source(rep, where, entry)
        check_public_game_policy(rep, where, entry)
    elif kind == "console":
        emu = entry.get("emulator") if isinstance(entry.get("emulator"), dict) else {}
        check_source(rep, f"{where}.emulator.source", emu.get("source"), size_key="maxBytes")
        manifest = entry.get("manifest") if isinstance(entry.get("manifest"), dict) else {}
        msrc = (manifest.get("emulator") or {}).get("source")
        if msrc != emu.get("source"):
            rep.error(where, "manifest.emulator.source must equal emulator.source")
        port = (manifest.get("outputs") or {}).get("port")
        if not isinstance(port, int) or not 1 <= port <= 65535:
            rep.error(where, "manifest.outputs.port must be 1-65535")
        ctx = entry.get("buildContext")
        if isinstance(ctx, str):
            if not safe_path(ctx):
                rep.error(where, f"buildContext {ctx!r} must be a safe repo-relative path")
            elif not (ROOT / ctx / "Dockerfile").is_file():
                rep.error(where, f"buildContext {ctx} has no Dockerfile")
        elif not is_remote(ctx):
            rep.error(where, "buildContext must be a repo-relative folder or a remote {url, sha256, size} archive")
    elif kind == "template":
        for m, asset in enumerate(entry.get("assets", [])):
            if isinstance(asset, dict) and asset.get("url"):
                check_url_pin(rep, f"{where}.assets[{m}]", asset)
            if isinstance(asset, dict) and asset.get("bundled") and asset.get("path") not in listed:
                rep.error(where, f"assets[{m}] is bundled but {asset.get('path')} is not in files")
            if isinstance(asset, dict) and asset.get("license") and asset["license"] not in SPDX:
                rep.error(where, f"assets[{m}].license {asset['license']!r} is not an accepted SPDX id")
    elif kind == "controller":
        buttons = set(entry.get("buttons", []))
        targets = set(entry.get("targets", []))
        for platform, mapping in (entry.get("defaultMapping") or {}).items():
            if not isinstance(mapping, dict):
                rep.error(where, f"defaultMapping.{platform} must be an object")
                continue
            for button, target in mapping.items():
                if button not in buttons:
                    rep.error(where, f"defaultMapping.{platform}.{button} is not in buttons")
                if target not in targets:
                    rep.error(where, f"defaultMapping.{platform}.{button} -> {target!r} is not in targets")


def check_cross_refs(rep: Report, entries: list[dict]) -> None:
    by_kind = {k: {e.get("id"): e for e in entries if isinstance(e, dict) and e.get("kind") == k} for k in KINDS}
    platforms = {e.get("platform") for e in by_kind["console"].values()}
    for gid, game in by_kind["game"].items():
        consoles = game.get("consoles") or []
        if not consoles:
            rep.error(f"game/{gid}", "consoles must list at least one console")
        for cid in consoles:
            console = by_kind["console"].get(cid)
            if console is None:
                rep.error(f"game/{gid}", f"console {cid!r} is not in the registry")
            elif console.get("platform") != game.get("platform"):
                rep.error(f"game/{gid}", f"platform {game.get('platform')!r} != console {cid} platform "
                                          f"{console.get('platform')!r}")
    for tid, template in by_kind["template"].items():
        uses = template.get("uses") if isinstance(template.get("uses"), dict) else {}
        for key, kind in (("consoles", "console"), ("games", "game"), ("controllers", "controller")):
            for ref in uses.get(key, []):
                if ref not in by_kind[kind]:
                    rep.error(f"template/{tid}", f"uses.{key} {ref!r} is not in the registry")
        for platform in template.get("consoles", []):
            if platform not in platforms:
                rep.error(f"template/{tid}", f"platform {platform!r} has no console")
    for cid, console in by_kind["console"].items():
        platform = console.get("platform")
        if not any(platform in (c.get("defaultMapping") or {}) for c in by_kind["controller"].values()):
            rep.error(f"console/{cid}", f"no controller has a defaultMapping for platform {platform!r}")
        if not any(g.get("platform") == platform for g in by_kind["game"].values()):
            rep.warn(f"console/{cid}", f"no game in the registry for platform {platform!r}")
    for cid, controller in by_kind["controller"].items():
        for platform in controller.get("defaultMapping") or {}:
            if platform not in platforms:
                rep.warn(f"controller/{cid}", f"defaultMapping.{platform} has no console in this registry")


def check_unlisted_files(rep: Report, entries: list[dict]) -> None:
    """Every file under an entry folder must be pinned by that entry."""
    pinned: set[str] = set()
    for entry in entries:
        if isinstance(entry, dict):
            pinned.update(p.get("path") for _, p in collect_pins(entry) if isinstance(p, dict))
    referenced_licenses = {e.get("licenseFile") for e in entries if isinstance(e, dict)}
    for kind, folder in ENTRY_DIRS.items():
        ids = {e.get("id") for e in entries if isinstance(e, dict) and e.get("kind") == kind}
        base = ROOT / folder
        if not base.is_dir():
            continue
        for child in sorted(base.iterdir()):
            if child.name in IGNORED_NAMES:
                continue
            if child.is_dir() and child.name not in ids:
                rep.error(folder, f"{folder}/{child.name}/ has no {kind} entry in index.json")
                continue
            for path in sorted(child.rglob("*") if child.is_dir() else [child]):
                rel = path.relative_to(ROOT).as_posix()
                if path.is_file() and path.name not in IGNORED_NAMES and rel not in pinned:
                    rep.error(folder, f"{rel} is not pinned in index.json")
    lic_dir = ROOT / "licenses"
    if lic_dir.is_dir():
        for path in sorted(lic_dir.iterdir()):
            rel = path.relative_to(ROOT).as_posix()
            if path.is_file() and path.name not in IGNORED_NAMES and rel not in pinned \
                    and rel not in referenced_licenses:
                rep.warn("licenses", f"{rel} is not referenced by any entry")


def url_pins(entries: list[dict]) -> dict[str, tuple[str, int | None, int | None, list[str]]]:
    """url -> (sha256, exact size or None, max size or None, [owners])."""
    pins: dict[str, tuple[str, int | None, int | None, list[str]]] = {}

    def add(url, sha, size, cap, owner):
        if not isinstance(url, str) or not isinstance(sha, str):
            return
        prev = pins.get(url)
        owners = (prev[3] if prev else []) + [owner]
        pins[url] = (sha, size if size is not None else (prev[1] if prev else None),
                     cap if cap is not None else (prev[2] if prev else None), owners)

    for e in entries:
        if not isinstance(e, dict):
            continue
        owner = f"{e.get('kind')}/{e.get('id')}"
        rom = e.get("rom") if isinstance(e.get("rom"), dict) else {}
        if rom.get("url"):
            add(rom["url"], rom.get("sha256"), rom.get("size"), None, owner)
        src = (e.get("emulator") or {}).get("source") if isinstance(e.get("emulator"), dict) else None
        if isinstance(src, dict):
            add(src.get("url"), src.get("sha256"), None, src.get("maxBytes"), owner)
        for asset in e.get("assets", []) if isinstance(e.get("assets"), list) else []:
            if isinstance(asset, dict) and asset.get("url"):
                add(asset["url"], asset.get("sha256"), asset.get("size"), None, owner)
        for _, source in remote_sources(e):
            add(source.get("url"), source.get("sha256"), source.get("size"), source.get("maxBytes"), owner)
    return pins


def fetch(url: str, cap: int) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "kitty-registry-validator"})
    with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310 - https only, checked above
        data = response.read(cap + 1)
    if len(data) > cap:
        raise ValueError(f"larger than {cap} bytes")
    return data


def check_online(rep: Report, entries: list[dict]) -> int:
    pins = url_pins(entries)
    for url, (sha, size, cap, owners) in sorted(pins.items()):
        where = ", ".join(sorted(set(owners)))
        if not url.startswith("https://"):
            continue  # reported offline already
        try:
            data = fetch(url, min(cap or MAX_FILE_BYTES, MAX_FILE_BYTES))
        except (urllib.error.URLError, OSError, TimeoutError, ValueError) as exc:
            rep.error(where, f"cannot download {url}: {exc}")
            continue
        if sha256_bytes(data) != sha:
            rep.error(where, f"{url}: sha256 mismatch (got {sha256_bytes(data)})")
        elif size is not None and len(data) != size:
            rep.error(where, f"{url}: size mismatch (pinned {size}, got {len(data)})")
        else:
            print(f"  ok  {len(data):>9}  {url}")
    return len(pins)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the Kitty Registry index and files.")
    parser.add_argument("--online", action="store_true", help="download every pinned URL and check its SHA-256")
    parser.add_argument("--index", default=str(ROOT / "index.json"), help="index to validate (default: index.json)")
    args = parser.parse_args(argv)

    rep = Report()
    index_path = Path(args.index)
    raw = index_path.read_bytes()
    if len(raw) > MAX_INDEX_BYTES:
        rep.error("index.json", f"{len(raw)} bytes exceeds the client cap of {MAX_INDEX_BYTES}")
    try:
        index = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"ERROR index.json: not valid JSON: {exc}")
        return 1
    if not isinstance(index, dict) or index.get("schemaVersion") != 1:
        rep.error("index.json", "must be an object with schemaVersion 1")
    entries = index.get("entries") if isinstance(index, dict) else None
    if not isinstance(entries, list):
        rep.error("index.json", "entries must be a list")
        entries = []
    if isinstance(index, dict) and not re.match(r"^\d{4}\.\d{2}\.\d{2}(\.\d+)?$", str(index.get("version", ""))):
        rep.error("index.json", "version must be date based: YYYY.MM.DD (optionally .N)")

    seen: set = set()
    for n, entry in enumerate(entries):
        check_entry(rep, n, entry, seen)
    check_cross_refs(rep, entries)
    if index_path.resolve() == (ROOT / "index.json").resolve():
        check_unlisted_files(rep, entries)

    counts = {k: sum(1 for e in entries if isinstance(e, dict) and e.get("kind") == k) for k in KINDS}
    print("Kitty Registry " + str(index.get("version") if isinstance(index, dict) else "?") + ": "
          + ", ".join(f"{counts[k]} {k}s" for k in KINDS) + f" ({len(entries)} entries)")
    if args.online:
        print("Online: downloading pinned URLs")
        total = check_online(rep, entries)
        print(f"Online: {total} pinned URLs checked")
    for warning in rep.warnings:
        print(f"WARN  {warning}")
    for error in rep.errors:
        print(f"ERROR {error}")
    print(f"{len(rep.errors)} errors, {len(rep.warnings)} warnings")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
