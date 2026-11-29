# Changelog

Releases are date-based tags (`YYYY.MM.DD`); see [Versioning](README.md#versioning). Clients pin a commit SHA, not a tag.

## Unreleased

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
