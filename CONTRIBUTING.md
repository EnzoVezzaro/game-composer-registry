# Contributing to the Kitty Registry

Thanks for helping grow the catalog. This repo only lists things anyone may legally run: open-licensed homebrew games, emulators that need no BIOS, and input profiles. Please read this page before opening a pull request.

Start with an issue if you are unsure: **New game**, **New console** or **New controller** under [Issues → New issue](../../issues/new/choose). A maintainer will say whether it fits before you do the work.

## Technical acceptance: games and emulators

A listing, storefront, video, repository homepage or screenshot is not a playable source.

- **Game:** select an actual ROM. In a private Kitty world, use a local file you can access or a URL that returns the ROM bytes. In this public index, use a pinned direct HTTPS source or a pinned repository-relative path. If the official download arrives as an archive, extract the intended ROM for a private world; do not use the archive or the download page as the ROM URL.
- **Emulator:** select the actual emulator source and build context, not the plugin listing. Start the emulator with a known-good game on that platform, and verify the expected core starts and handles controller input.
- **Verify:** check that the exact source is readable and matches its size and digest. Run the game or plugin in Kitty, verify it starts and game input reaches the core, and record a frame change and any limitations. A download, HTTP status, or a "started" process on its own is not a pass. Keep absolute paths, credentials and downloaded private copies out of public commits.

Public publication is a separate decision. A ROM that boots from your local
disk is usable in your private world without qualifying for inclusion here.
The public index format and publication policy below are unchanged.

## Public catalog publication requirements

A game is accepted only when **all** of these hold:

1. **Its author published it under a license that allows redistribution**, given as an [SPDX id](https://spdx.org/licenses/) the validator accepts (MIT, Zlib, BSD, Apache-2.0, CC0-1.0, CC-BY-4.0, FSFAP, GPL/LGPL/AGPL, MPL-2.0, …; the full list is `SPDX` in [`tools/validate.py`](tools/validate.py)). "Free to download", "freeware", "no license" and "all rights reserved" are not enough.
2. **The license comes from the author.** A license on an unrelated repository that happens to bundle the ROM does not count. Homebrew Hub database entries (`nesdev-org/homebrew-db`, `gbdev/database`, `gbadev-org/games`) are fine when their `game.json` carries a `gameLicense`.
3. **It is not commercial**: no commercial ROM, no hack or translation of one, no game built on commercial characters or trademarks, no abandonware. The validator rejects names from a denylist of commercial franchises; the reviewer checks the rest.
4. **It runs without a BIOS or firmware file.**
5. **A license notice is stored in `licenses/`**: the upstream LICENSE text, or a copy of the Homebrew Hub `game.json`, named after the entry id.

Where the bytes live:

- **Default: URL + SHA-256 pin.** The entry points at a canonical HTTPS URL (a release asset, or a raw URL at a fixed commit) with its SHA-256 and size. Prefer commit or release URLs to branch URLs: a branch can change, and then the weekly online check fails.
- **Stored here** only under a permissive license (the `REHOST_OK` list in the validator: MIT, Zlib, BSD, Apache-2.0, CC0, CC-BY, …). Copyleft games stay URL-pinned so this repo never takes on source obligations. Today only 8-Bit Table Tennis is stored.

Emulators and cores are never re-hosted; consoles fetch them from a pinned CDN URL at run time.

### Every source is a local path or a remote URL

Any file an entry points at can be given in one of two forms, for every kind:

| Form | Shape | Checked by |
|---|---|---|
| **Local** (bundled in this repo) | `{"path": "<repo-relative path>", "size": N, "sha256": "…"}` | the offline validator, against the bytes here |
| **Remote** (upstream) | `{"url": "https://…", "sha256": "…", "size": N}` (or `maxBytes` when the exact size is not fixed) | `validate.py --online` and the client on every download |

Never both in one object. Where it applies:

| Kind | Field | Local example | Remote example |
|---|---|---|---|
| console | `emulator.source` (and the same object in `manifest.emulator.source`) | a script copied into the image folder | the pinned EmulatorJS `loader.js` (all EmulatorJS consoles) |
| console | `buildContext` (the runtime image) | `"consoles/<id>/image"` (a folder with a `Dockerfile`) | `{url, sha256, size}` of a build-context archive |
| game | `rom` | `"bundled": true, "path": "games/<id>/<file>"` (permissive licences only; an upstream `url` may be kept alongside) | `"bundled": false, "url", "sha256", "size"` |
| controller | `layout` | `controllers/<id>/layout.svg` | `{url, sha256, size}` |
| template | `manifest`, `assets[]` | `templates/<id>/gamecomposer.yml`, a bundled asset with `path` | `{url, sha256, size}`, an asset with `url` |
| any | `icon`, `cover` | a file in the entry folder | `{url, sha256, size}` |

Local files must also be listed in the entry's `files`; remote ones are downloaded by `--online`. URLs must be `https://`, and should point at a release asset or a fixed commit, not a branch.

## Adding an entry

The index tools are Python 3.10+ standard library. The player-page generator, `tools/build_players.cjs`, needs Node 18+ (no packages).

### A game, console or controller on EmulatorJS

Metadata lives in [`tools/catalog-spec.json`](tools/catalog-spec.json). File pins are always computed; never type a SHA-256 for a file in this repo.

**Game:** add an object to `games`:

```json
{
  "id": "my-game", "name": "My Game", "version": "1.0.0", "publisher": "Author Name",
  "description": "My Game for NES. One line.", "platform": "nes",
  "consoles": ["ejs-nes-fceumm", "ejs-nes-nestopia"], "license": "MIT",
  "licenseFile": "licenses/my-game-MIT.txt", "licenseMetaSource": "https://github.com/author/my-game",
  "sourceUrl": "https://github.com/author/my-game",
  "url": "https://github.com/author/my-game/releases/download/v1.0/my-game.nes",
  "fileName": "my-game.nes", "sha256": "<shasum -a 256>", "size": 40976,
  "tags": ["nes", "homebrew", "open-license"]
}
```

and put the license notice at `licenses/my-game-MIT.txt`.

**Console:** add an object to `consoles` with `id`, `name`, `platform`, `model`, `core` (the `EJS_core` value: a system such as `segaMD` or a core name such as `picodrive`), `emulatorName`, `emulatorLicense`, `version`, `port` (unused by other consoles), `license` and `licenseNote`. Create `consoles/<new-id>/image/` with the `Dockerfile` and `serve.py` of an existing EmulatorJS console and a placeholder `icon.svg` (no console artwork), then run `node tools/build_players.cjs`: it writes `image/player.html` from the shared Kitty player shell in `tools/player-shell/`. Never edit a `player.html` by hand. A new platform also needs a row (resolution, keys) in `PLATFORMS` in that script.

A core whose licence is not an SPDX id (Snes9x, Genesis Plus GX and PicoDrive have their own non-commercial terms) uses a `LicenseRef-…` id from `CORE_LICENSE_REFS` in the validator, and must explain the terms in `licenseNote`.

**Controller:** add an object to `controllers` (`buttons`, `defaultMapping` per platform, `keyboardFallback`, `targets`, `gamepads`) and draw `controllers/<id>/layout.svg`.

### Any other entry

Templates and the original NES/SNES entries are defined in [`tools/build_index.py`](tools/build_index.py). Add a block next to the existing ones and put the files under `templates/<id>/`, `consoles/<id>/`, `games/<id>/` or `controllers/<id>/`.

### Holding an entry back

Add `"hold": "<reason>"` to a spec entry to keep it out of `index.json` while its source, runtime test, or public publication review is pending. A held spec entry is not a registered game or plugin.

## Running the validator

```sh
node tools/build_players.cjs          # regenerate console player pages from tools/player-shell/
python3 tools/build_index.py          # regenerate index.json and the README catalog
python3 tools/validate.py             # must end with "0 errors"
python3 tools/validate.py --online    # downloads every pinned URL; run it for new or changed URLs
python3 -m unittest discover -s tools -p 'test_*.py'
git diff --check
```

The validator checks each kind's schema; that every file has a size and SHA-256 matching the bytes here; that no file under an entry folder is left unpinned; that ids are unique; that every license is an accepted SPDX id and every `licenseFile` exists; that games, consoles, controllers and templates reference each other correctly; the denylist and the store-the-bytes rule; and with `--online`, that each upstream URL still serves the pinned bytes. Warnings, such as a console with no game yet, do not fail the run.

CI runs the same offline checks on every push and pull request, and the online check weekly.

## Testing in a real session

New games and emulator plugins, and changes to existing ROM or emulator
sources, need a fresh run receipt. Create a disposable sandbox with the actual
game and core, using the harness in `tools/session/run_sessions.py`. Pass the
candidate `index.json` through the checkout as documented in the harness;
use `--out` outside the repository. Review its JSON, then copy only the
successful receipt into `docs/evidence/registration/` with a descriptive file
name. Remove any machine-specific absolute path, credentials or other private
details first. **Do not commit the downloaded ROM or generated frame files.**
New controllers still need real input-path testing as described in
[`docs/ROUND-2.md`](docs/ROUND-2.md).

The receipt pins the tested game and emulator configuration. The PR check
rejects missing or stale receipts, startup failures, missing input at the
core, and captures without a different frame. It checks submitted evidence;
it does not emulate games on the CI runner. A new compatibility claim on an
existing game needs a receipt for the new game/core pairing. Documentation-only
edits don't require a rerun.

## Review checklist (for maintainers)

- [ ] Validator offline and `--online` pass; `build_index.py --check` and `build_players.cjs --check` pass
- [ ] The license is the author's own, is an SPDX id, and its text is in `licenses/`
- [ ] Not commercial, not a hack, no commercial characters or trademarks in name or art
- [ ] No BIOS, firmware, box art or commercial assets anywhere in the diff
- [ ] ROM bytes are in the repo only under a `REHOST_OK` license; otherwise URL + SHA-256
- [ ] The URL is a release asset or a commit-pinned raw URL where possible
- [ ] Session evidence for every added or source-changed game or emulator plugin, and for new controllers
- [ ] Icons, covers and layouts are placeholders, not upstream artwork
- [ ] `CHANGELOG.md` updated under `Unreleased`

## Releases

Maintainers cut date-based releases (`YYYY.MM.DD`); see [Versioning](README.md#versioning). Contributors do not need to bump anything.

## Code of conduct

By taking part you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).
