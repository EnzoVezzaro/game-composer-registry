# Game Composer Registry

The public catalog the Game Composer desktop app and Python API read from. Four kinds of entries, all listed in one file, [`index.json`](index.json):

| Kind | What it is | Where the files are |
|---|---|---|
| `template` | A ready-to-run sandbox: a `gamecomposer.yml` manifest plus its image build context | `templates/<id>/` |
| `console` | An emulator player: platform, emulator name and version, pinned emulator URL and SHA-256, license, supported buttons, image build context | `consoles/<id>/` |
| `game` | A freely redistributable homebrew game: license, upstream source, ROM SHA-256, placeholder cover | `games/<id>/` |
| `controller` | An input profile: button set, default mapping per console, keyboard fallback, layout drawing | `controllers/<id>/` |

## Rules

- Only homebrew games whose license allows redistribution. No commercial ROMs, BIOS, firmware or box art.
- A game binary is stored here only when its upstream license clearly allows it (8-Bit Table Tennis, MIT). Otherwise the entry points at a pinned upstream URL and SHA-256 and the client downloads it (Pocket Bugs).
- Covers and icons are generated placeholders, not artwork from the games.
- Every file in the index has a `size` and `sha256`. Clients must reject any download whose digest does not match.

## Pinning

Clients should read the index from a commit, not a branch:

```
https://raw.githubusercontent.com/EnzoVezzaro/game-composer-registry/<commit>/index.json
```

File paths in `index.json` are relative to the same commit.

## Index entry (common fields)

```json
{
  "kind": "game", "id": "8bit-table-tennis", "name": "8-Bit Table Tennis",
  "version": "1.0", "publisher": "Michael Billington (mike42)", "license": "MIT",
  "description": "…", "tags": ["nes"], "size": 41786, "verified": true,
  "files": [{"path": "games/8bit-table-tennis/cover.svg", "size": 790, "sha256": "…"}]
}
```

Kind-specific fields: templates have `manifest`, `consoles`, `uses`, `assets`; consoles have `platform`, `emulator`, `supportedControls`, `buildContext`, `manifest` (service fragment); games have `platform`, `consoles`, `rom`, `sourceUrl`, `cover`; controllers have `buttons`, `defaultMapping`, `keyboardFallback`, `targets`, `layout`.

## Third-party licenses

| Component | License | Source |
|---|---|---|
| 8-Bit Table Tennis | MIT ([text](licenses/8bit-table-tennis-MIT.txt)) | https://github.com/mike42/8bit-table-tennis |
| Pocket Bugs (not re-hosted) | MIT ([text](licenses/snes-studio-MIT.txt)) | https://github.com/eoinjordan/snes-studio |
| JSNES 2.1.0 (copy in NES image folders) | Apache-2.0 ([text](licenses/jsnes-Apache-2.0.txt)) | https://github.com/bfirsh/jsnes |
| EmulatorJS 4.2.3 (loaded from its CDN, not re-hosted) | GPL-3.0 | https://github.com/EmulatorJS/EmulatorJS |

## Rebuilding the index

```sh
python3 tools/build_index.py
```
