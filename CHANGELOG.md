# Changelog

Releases are date-based tags (`YYYY.MM.DD`); see [Versioning](README.md#versioning). Clients pin a commit SHA, not a tag.

## Unreleased

### Verification

- Require a direct, pinned playable source and a run receipt for newly added or source-changed games and emulator plugins. A private local import does not change the public registry.

### Docs

- Reviewed the [15 SNES homebrew games featured by Marvelous Gamers](docs/SNES-HOMEBREW-SOURCE-REVIEW.md). The playable catalog is unchanged.

## 2026.12.05

Player shell and player server update only: no entry added, removed or re-licensed, and no ROM, emulator, Dockerfile or licence file changed.

### Changed

- All 20 console player pages are regenerated from the Kitty player shell at app commit `ba06dd9` (`tools/player-shell/shell.js`; `shell.css` is unchanged). The 13 EmulatorJS pages and servers shared with the app are byte-identical to the app's `build.cjs --registry-dir` output.
  - EmulatorJS consoles: Play pressed before the EmulatorJS loader has arrived now waits for it instead of failing with "EmulatorJS loader is not ready". The player says Playing only after EmulatorJS reports the game started, shows EmulatorJS's own load error, and ignores a second Play or Enter while starting.
  - `jsnes-nes` and other non-stream pages only take the shared changes; the stream-engine resume and last-frame fix applies to the app's template 02 host, not to registry consoles.
- The 12 player pages in the 10 templates (`templates/*/image*/player.html`) now come from the same shell. Until now they were the original pre-shell pages from the first registry commit. `tools/build_players.cjs` writes them and takes each page's game name and platform from the template manifest service that builds that image folder (`templates/10-console-duo/image`, which no service builds, keeps the NES service's page). NES templates use the jsnes engine, including the existing `/checkpoint` save; SNES templates use EmulatorJS snes9x. Page titles change from `<game> · Game Composer` to `<game> · Kitty player`. A tool test checks that every shipped template player is generated and names a game the template lists.
- EmulatorJS Save and Load now keep a real checkpoint. Before, on EmulatorJS 4.2.3 both buttons did nothing but still said "Saved" and "Restored". Save now sends the core's state to the player's own server, which writes it to the world's save folder (`emulatorjs/<core>/<ROM SHA-256>/slot-<n>.state`, with a format header and checksum). The player says "Saved" only after the write succeeds, and "Restored" only after the core reads back the saved state. A missing, damaged or unreachable checkpoint gets its own message instead of a false success.
  - Every EmulatorJS image folder (19 consoles and the 5 SNES template images) ships `tools/player-shell/emulatorjs-serve.py` as its `serve.py`, a byte copy of the app's `templates/_shared/player-shell/emulatorjs-serve.py` at `ba06dd9`. It keeps the `/`, `/emulator.js` and `/rom` routes, the `HEAD` probe, `GAMECOMPOSER_PORT` and `GAMECOMPOSER_EMULATOR_SOURCE`, and writes only under `GAMECOMPOSER_SAVE_DIR`. Checkpoint requests must come from the player's own loopback page. JSNES folders keep their own `serve.py`.
  - Existing worlds keep the player pair they were created with until their player files are refreshed.
  - Tool tests check that every EmulatorJS image ships that server, and run a save, read and damaged-file round trip against it.
- `index.json` pins the new page and server sizes and SHA-256 values.

### Known issue (not changed by this release)

- **Pocket Bugs** (SNES templates 06–09 and `10-console-duo/image-snes`) goes to a black screen after START, and later START, Left and X presses do not bring the picture back. This was observed on 2026-12-05 in Kitty with EmulatorJS 4.2.3 and snes9x. The same flow on the previous registry commit `d58199a`, with the old template page (`506e34dd…`), turns equally black after START, so the cause is the game or core, not the new page. On the new pages, Pocket Bugs reaches its first frame and inputs reach the core. Continued play past START was not shown, and neither was a visible Save/Load restore, because the screen stays black. The checkpoint file is written and read back. Continued play and visible checkpoint restores were checked on Kit's Rooftop Run, through Kitty's SNES template and an `ejs-snes-snes9x` console world.

## 2026.11.29.1

Round 2: review of every entry, the shared player shell on every console, five new consoles, eight new games and six new controllers. Evidence: [`docs/ROUND-2.md`](docs/ROUND-2.md).

### Added

- **5 consoles**, all on EmulatorJS 4.2.3 with no BIOS: `ejs-md-genesis` (Mega Drive, Genesis Plus GX), `ejs-md-picodrive` (Mega Drive, PicoDrive), `ejs-sms-picodrive` (Master System, PicoDrive), `ejs-lynx-handy` (Atari Lynx, Handy, built-in boot code instead of `lynxboot.img`), `ejs-a5200-a5200` (Atari 5200, built-in BIOS replacement). New platform ids: `md`, `lynx`, `a5200`.
- **8 games**, each pinned by URL + SHA-256 + size with the author's own licence in `licenses/`: Genesis Dungeon (MIT), Tuxemon MD (GPL-3.0), The Royal Game of Ur for Mega Drive and Master System (GPL-3.0), Scorched SMS (MIT), SMS Dungeon (MIT), Tree Jumper for Lynx (GPL-3.0), Curse of the Lost Miner for the 5200 (CC0-1.0).
- **6 controllers**: `md-pad` (six-button), `lynx-pad`, `a5200-pad`, and the generic `8bitdo-pad`, `switch-pro-pad`, `arcade-stick`. `xbox-pad` and `playstation-pad` now also map `lynx`.
- `tools/build_players.cjs` and `tools/player-shell/` (byte copies of the app's shared Kitty player shell): every console `player.html` is generated, and `--check` runs in CI and in the unit tests.
- Validator: every file source may be **local** (`{path, size, sha256}`) or **remote** (`{url, sha256, size|maxBytes}`) for every kind (console emulator and build context, game ROM, controller layout, template manifest and assets, icon, cover); remote sources are included in `--online`. A bundled ROM no longer needs an upstream URL. Tests for both forms.
- Validator: `CORE_LICENSE_REFS` (`LicenseRef-Snes9x`, `LicenseRef-Genesis-Plus-GX`, `LicenseRef-PicoDrive`) for cores with their own non-commercial licence; accepted only on consoles with a `licenseNote`.

### Changed

- All 20 console player pages now use the current Kitty player shell (overlay, save slots, help, contrast fixes and the W3C standard gamepad mapping fix from app commit `feffeb7`: Select/Start on buttons 8/9, X/Y/L/R mapped). The 13 EmulatorJS pages shared with the app are byte-identical to the app's copies; `jsnes-nes` and `emulatorjs-snes` moved from their old hand-written pages to the shell (the SNES page keeps `window.__GC_SNES_INPUT__` and now also writes `window.__GC_INPUT_LOG__`).
- Five game URLs pointed at a branch (`master`/`main`) and now point at the commit that serves the pinned bytes: `galaxy-patrol`, `falling-nes`, `roborun-nes` (its branch was renamed), `pipes-2600`, `cyloid`. Bytes and SHA-256 unchanged.
- Licence corrections: `ejs-nes-fceumm` is GPL-2.0 (was GPL-3.0); `ejs-snes-snes9x` is `LicenseRef-Snes9x` (Snes9x is non-commercial, not GPL-2.0); the `emulatorjs-snes` note now says its core has its own licence.
- CI also sets up Node and runs `node tools/build_players.cjs --check`.

### Held back (unchanged)

- `fast-and-fourier-ngp`, `hover-vb`: no statement from the authors was found. `ihmesorsa-ws` is a demo by Dekadence; their MIT licence covers the `dekadencedemo/wonderswan-tools` repository, not the demo binary, so it stays held.
- `tortimer`: MIT from its author, but its console `gopher64-n64` is still only in the app's local catalog.

### Blocked (tried, not added)

See [`docs/ROUND-2.md`](docs/ROUND-2.md#blocked) for the exact errors: Game Gear and Master System on Genesis Plus GX (black canvas), PicoDrive with Genesis Dungeon (black canvas), Nintendo DS (desmume and melonDS boot, but touch input does not reach the core in the player), PC Engine, Atari 7800, PlayStation, ZX Spectrum, Jaguar, 32X (no open-licensed game found), and two keyboard-only profiles (the player shell ignores a controller's `keyboardFallback`).

## 2026.11.29

Renamed to **Kitty Registry** and set up to be maintained separately from the app.

### Added

- **13 consoles** on EmulatorJS 4.2.3 (loader pinned by SHA-256, cores from the CDN, no BIOS): `ejs-nes-fceumm`, `ejs-nes-nestopia`, `ejs-snes-snes9x`, `ejs-gb-gambatte`, `ejs-gb-mgba`, `ejs-gbc-gambatte`, `ejs-gbc-mgba`, `ejs-gba-mgba`, `ejs-a2600-stella`, `ejs-sms-smsplus`, `ejs-ngp-mednafen`, `ejs-ws-mednafen`, `ejs-vb-beetle`.
- **36 open-licensed homebrew games** for NES, SNES, Game Boy, Game Boy Color, Game Boy Advance, Atari 2600 and Master System, all pinned by upstream URL + SHA-256 + size, each with its license notice in `licenses/`. 26 come from the Homebrew Hub databases (`nesdev-org/homebrew-db`, `gbdev/database`, `gbadev-org/games`, at fixed commits), the rest from the authors' own repositories.
- **11 controllers**: `gb-pad`, `gbc-pad`, `gba-pad`, `sms-pad`, `a2600-pad`, `ngp-pad`, `ws-pad`, `vb-pad`, `xbox-pad`, `playstation-pad`, `phone-virtual`.
- Every new console, game and controller passed a real session in the Kitty app (container up, player served, emulator started, input delivered, frame changed). Evidence: `docs/REGISTRY-EXPANSION.md` in the app repo at `31736f2`.
- `tools/validate.py`: standard-library validator (schema per kind, file pins, SPDX licenses and license files, unique ids, cross-references, commercial-title denylist, store-the-bytes rule, `--online` URL check) with tests in `tools/test_validate.py`.
- `tools/catalog-spec.json` and a single generator, `tools/build_index.py`, which also writes the catalog tables in the README and has a `--check` mode.
- CI: offline validation on every push and pull request, online pin check every Monday.
- README, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, LICENSE (MIT for the registry's own code and metadata), issue and pull request templates, Kitty logo.

### Held back

These were staged in the app but are kept out of the index (their metadata stays in `tools/catalog-spec.json` with a `hold` reason):

- `fast-and-fourier-ngp`, `ihmesorsa-ws`, `hover-vb`: the GPL-3.0 license was taken from the `ps5-payload-dev/websrv` repository that bundles the ROMs, not from the games' authors. Held until each author's license is confirmed. Their consoles (`ejs-ngp-mednafen`, `ejs-ws-mednafen`, `ejs-vb-beetle`) and pads are listed but have no game yet.
- `tortimer` (N64): its console `gopher64-n64` lives only in the app's local catalog, so the reference cannot resolve here.

### Changed

- Index `name` is now `kitty-registry` and `version` is the date tag. The 17 original entries are unchanged byte for byte.

## v1.0.0 (commit `fddd40b`)

First catalog: 10 templates, 2 consoles (`jsnes-nes`, `emulatorjs-snes`), 2 games (`8bit-table-tennis`, `pocket-bugs`), 3 controllers (`nes-pad`, `snes-pad`, `keyboard`).
