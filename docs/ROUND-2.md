# Round 2: review, player shell, new consoles and controllers

Catalog `2026.11.29.1`, built on `ecdb90a` (tag `2026.11.29`). Work done 2026-11-29 to 2026-12-05.
Every PASS below is a real session on Kiri, not a static check.

## Counts

| Kind | Before (`ecdb90a`) | After | Added |
|---|---|---|---|
| console | 15 | 20 | `ejs-md-genesis`, `ejs-md-picodrive`, `ejs-sms-picodrive`, `ejs-lynx-handy`, `ejs-a5200-a5200` |
| game | 38 | 46 | `genesis-dungeon-md`, `tuxemon-md`, `royal-game-of-ur-md`, `royal-game-of-ur-sms`, `scorched-sms`, `sms-dungeon`, `tree-jumper-lynx`, `lost-miner-5200` |
| controller | 14 | 20 | `md-pad`, `lynx-pad`, `a5200-pad`, `8bitdo-pad`, `switch-pro-pad`, `arcade-stick` |
| template | 10 | 10 | none |

New platform ids: `md`, `lynx`, `a5200` (`sms` gains a second console).

## How a session was run

[`tools/session/run_sessions.py`](../tools/session/run_sessions.py) with the plan in
[`tools/session/plan-round-2.json`](../tools/session/plan-round-2.json), against the Kitty app at
`game-composer` `origin/main` `b356c09` (read-only archive), with `GAMECOMPOSER_REGISTRY_URL` set to this
checkout's `index.json` (`file://`). For each row:

1. `sandbox.create` through the app's own API (console + game + controller from this index; the ROM is
   downloaded from its pinned URL and its SHA-256 checked by the app),
2. `gamecompose up` on Kiri (image built from the console's `buildContext`, container started, player served),
3. [`tools/session/capture.cjs`](../tools/session/capture.cjs) in headless Chrome: load the player, check the
   Kitty shell marker, click the shell's **Play**, wait for the core, capture a frame, wait 2.5 s and capture
   again (idle control), then press the controller's buttons through a **W3C standard gamepad stub**
   (`navigator.getGamepads`), so input travels the real path: shell gamepad poll → `adapter.press` →
   `window.__GC_INPUT__` → `simulateInput` on the core. A frame is captured after every press.
4. `gamecompose down` on that sandbox only.

A row is PASS only when all hold: player HTTP 200, Kitty shell present, emulator started, the core is the
console's core, a frame was captured, the shell reported the gamepad as connected, the core logged the input
(`__GC_INPUT_LOG__` entries with `ok: true`; for `jsnes-nes` the gamepad log), and a frame after input differs
from the frame before it. "Static without input" shows whether the picture was unchanged during the idle 2.5 s,
which separates input-driven changes from animation (for animated titles the per-step frames are in the JSON).

Evidence: one JSON per session in [`docs/evidence/round-2/`](evidence/round-2/) with the input log, every frame's
SHA-256 and frame counter, console errors and the `up`/`down` exit codes. The PNG frames (7.5 MB) are kept out of
git (`.gitignore`); their SHA-256 are in [`frames-sha256.json`](evidence/round-2/frames-sha256.json).

## Result: 31 of 31 sessions PASS

### Per entry

| kind | id | new | result | sessions |
|---|---|---|---|---|
| console | `ejs-a2600-stella` |  | **PASS** | #12 PASS |
| console | `ejs-a5200-a5200` | yes | **PASS** | #28 PASS, #29 PASS |
| console | `ejs-gb-gambatte` |  | **PASS** | #7 PASS |
| console | `ejs-gb-mgba` |  | **PASS** | #8 PASS |
| console | `ejs-gba-mgba` |  | **PASS** | #11 PASS, #30 PASS |
| console | `ejs-gbc-gambatte` |  | **PASS** | #9 PASS |
| console | `ejs-gbc-mgba` |  | **PASS** | #10 PASS |
| console | `ejs-lynx-handy` | yes | **PASS** | #26 PASS, #27 PASS |
| console | `ejs-md-genesis` | yes | **PASS** | #1 PASS, #14 PASS, #15 PASS, #25 PASS |
| console | `ejs-md-picodrive` | yes | **PASS** | #16 PASS, #17 PASS |
| console | `ejs-nes-fceumm` |  | **PASS** | #4 PASS |
| console | `ejs-nes-nestopia` |  | **PASS** | #5 PASS |
| console | `ejs-sms-picodrive` | yes | **PASS** | #18 PASS, #19 PASS, #20 PASS, #24 PASS |
| console | `ejs-sms-smsplus` |  | **PASS** | #13 PASS, #21 PASS, #22 PASS, #23 PASS |
| console | `ejs-snes-snes9x` |  | **PASS** | #6 PASS, #31 PASS |
| console | `emulatorjs-snes` |  | **PASS** | #3 PASS |
| console | `jsnes-nes` |  | **PASS** | #2 PASS |
| game | `8bit-table-tennis` |  | **PASS** | #2 PASS |
| game | `cyloid` |  | **PASS** | #12 PASS |
| game | `db-annalog` |  | **PASS** | #4 PASS |
| game | `db-gbhack` |  | **PASS** | #10 PASS |
| game | `db-meteorain-gba-jam-2021` |  | **PASS** | #11 PASS |
| game | `db-porklike-gb` |  | **PASS** | #8 PASS |
| game | `db-tobutobugirl` |  | **PASS** | #7 PASS |
| game | `db-tobutobugirldeluxe` |  | **PASS** | #9 PASS |
| game | `db-xniq` |  | **PASS** | #30 PASS |
| game | `genesis-dungeon-md` | yes | **PASS** | #1 PASS, #25 PASS |
| game | `lost-miner-5200` | yes | **PASS** | #28 PASS, #29 PASS |
| game | `poachermon` |  | **PASS** | #6 PASS |
| game | `pocket-bugs` |  | **PASS** | #3 PASS, #31 PASS |
| game | `roborun-nes` |  | **PASS** | #5 PASS |
| game | `robozzle-sms` |  | **PASS** | #13 PASS, #18 PASS |
| game | `royal-game-of-ur-md` | yes | **PASS** | #15 PASS, #17 PASS |
| game | `royal-game-of-ur-sms` | yes | **PASS** | #21 PASS, #24 PASS |
| game | `scorched-sms` | yes | **PASS** | #19 PASS, #22 PASS |
| game | `sms-dungeon` | yes | **PASS** | #20 PASS, #23 PASS |
| game | `tree-jumper-lynx` | yes | **PASS** | #26 PASS, #27 PASS |
| game | `tuxemon-md` | yes | **PASS** | #14 PASS, #16 PASS |
| controller | `8bitdo-pad` | yes | **PASS** | #17 PASS, #21 PASS, #30 PASS |
| controller | `a2600-pad` |  | **PASS** | #12 PASS |
| controller | `a5200-pad` | yes | **PASS** | #28 PASS |
| controller | `arcade-stick` | yes | **PASS** | #20 PASS, #25 PASS |
| controller | `gb-pad` |  | **PASS** | #7 PASS, #8 PASS |
| controller | `gba-pad` |  | **PASS** | #11 PASS |
| controller | `gbc-pad` |  | **PASS** | #9 PASS, #10 PASS |
| controller | `lynx-pad` | yes | **PASS** | #26 PASS |
| controller | `md-pad` | yes | **PASS** | #1 PASS, #16 PASS |
| controller | `nes-pad` |  | **PASS** | #2 PASS |
| controller | `playstation-pad` |  | **PASS** | #4 PASS, #19 PASS, #29 PASS |
| controller | `sms-pad` |  | **PASS** | #13 PASS, #18 PASS, #23 PASS |
| controller | `snes-pad` |  | **PASS** | #3 PASS, #6 PASS |
| controller | `switch-pro-pad` | yes | **PASS** | #15 PASS, #22 PASS, #31 PASS |
| controller | `xbox-pad` |  | **PASS** | #5 PASS, #14 PASS, #24 PASS, #27 PASS |

Not re-run this round: `ejs-ngp-mednafen`, `ejs-ws-mednafen`, `ejs-vb-beetle` (their only games are held, so there is
no licensed game to run; their player pages are byte-identical to the app's copies, which the app verified),
`keyboard` and `phone-virtual` (unchanged profiles), the ten templates (unchanged), and the 22 games not listed above
(unchanged pins; all pass `validate.py --online`).

### Per session

| # | console | game | controller | result | frame before → after (SHA-256) | distinct frames | static without input | inputs logged by core | evidence |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `ejs-md-genesis` | `genesis-dungeon-md` | `md-pad` | **PASS** | `c6885c0b417d` → `c2e397c9ae3f` | 9 | False | 18 | [`session-01.json`](evidence/round-2/session-01.json) |
| 2 | `jsnes-nes` | `8bit-table-tennis` | `nes-pad` | **PASS** | `89ff740cf64a` → `9969dc213de1` | 4 | True | 0 | [`session-02.json`](evidence/round-2/session-02.json) |
| 3 | `emulatorjs-snes` | `pocket-bugs` | `snes-pad` | **PASS** | `133910d25d50` → `f74d14a72f84` | 2 | True | 18 | [`session-03.json`](evidence/round-2/session-03.json) |
| 4 | `ejs-nes-fceumm` | `db-annalog` | `playstation-pad` | **PASS** | `b03b81a92398` → `0ccc027774a6` | 6 | False | 18 | [`session-04.json`](evidence/round-2/session-04.json) |
| 5 | `ejs-nes-nestopia` | `roborun-nes` | `xbox-pad` | **PASS** | `0be35892903b` → `58886235df54` | 4 | False | 18 | [`session-05.json`](evidence/round-2/session-05.json) |
| 6 | `ejs-snes-snes9x` | `poachermon` | `snes-pad` | **PASS** | `facc9c067bb7` → `f74d14a72f84` | 2 | True | 18 | [`session-06.json`](evidence/round-2/session-06.json) |
| 7 | `ejs-gb-gambatte` | `db-tobutobugirl` | `gb-pad` | **PASS** | `2a33909b3678` → `c52e454d67df` | 6 | False | 14 | [`session-07.json`](evidence/round-2/session-07.json) |
| 8 | `ejs-gb-mgba` | `db-porklike-gb` | `gb-pad` | **PASS** | `dbe7825cb4e8` → `9f7d42ea950b` | 7 | False | 14 | [`session-08.json`](evidence/round-2/session-08.json) |
| 9 | `ejs-gbc-gambatte` | `db-tobutobugirldeluxe` | `gbc-pad` | **PASS** | `d6d0b3be7758` → `e53ea9e65655` | 7 | False | 14 | [`session-09.json`](evidence/round-2/session-09.json) |
| 10 | `ejs-gbc-mgba` | `db-gbhack` | `gbc-pad` | **PASS** | `26d31fa7e234` → `827d7affb9c5` | 5 | False | 14 | [`session-10.json`](evidence/round-2/session-10.json) |
| 11 | `ejs-gba-mgba` | `db-meteorain-gba-jam-2021` | `gba-pad` | **PASS** | `c059d4d0c05c` → `0dc6ed3d5dc1` | 7 | False | 14 | [`session-11.json`](evidence/round-2/session-11.json) |
| 12 | `ejs-a2600-stella` | `cyloid` | `a2600-pad` | **PASS** | `323ea70c62f6` → `3014ec9b7835` | 7 | False | 12 | [`session-12.json`](evidence/round-2/session-12.json) |
| 13 | `ejs-sms-smsplus` | `robozzle-sms` | `sms-pad` | **PASS** | `f44bd7d1d906` → `bc61b3705e75` | 2 | True | 14 | [`session-13.json`](evidence/round-2/session-13.json) |
| 14 | `ejs-md-genesis` | `tuxemon-md` | `xbox-pad` | **PASS** | `b157303b08df` → `7ff819963d68` | 8 | True | 18 | [`session-14.json`](evidence/round-2/session-14.json) |
| 15 | `ejs-md-genesis` | `royal-game-of-ur-md` | `switch-pro-pad` | **PASS** | `ff02b4056e10` → `3720058208cc` | 7 | True | 18 | [`session-15.json`](evidence/round-2/session-15.json) |
| 16 | `ejs-md-picodrive` | `tuxemon-md` | `md-pad` | **PASS** | `bb4a4230e6c9` → `4cf5bf21726a` | 7 | True | 18 | [`session-16.json`](evidence/round-2/session-16.json) |
| 17 | `ejs-md-picodrive` | `royal-game-of-ur-md` | `8bitdo-pad` | **PASS** | `5ba4597b604d` → `11e20541a1df` | 7 | True | 18 | [`session-17.json`](evidence/round-2/session-17.json) |
| 18 | `ejs-sms-picodrive` | `robozzle-sms` | `sms-pad` | **PASS** | `f44bd7d1d906` → `bc61b3705e75` | 2 | True | 14 | [`session-18.json`](evidence/round-2/session-18.json) |
| 19 | `ejs-sms-picodrive` | `scorched-sms` | `playstation-pad` | **PASS** | `ad29a38e6895` → `1bdcc7e2aff4` | 5 | False | 18 | [`session-19.json`](evidence/round-2/session-19.json) |
| 20 | `ejs-sms-picodrive` | `sms-dungeon` | `arcade-stick` | **PASS** | `825e86ef58a6` → `0f84503f4939` | 7 | False | 18 | [`session-20.json`](evidence/round-2/session-20.json) |
| 21 | `ejs-sms-smsplus` | `royal-game-of-ur-sms` | `8bitdo-pad` | **PASS** | `f74d14a72f84` → `6b7c53b50f0e` | 4 | False | 18 | [`session-21.json`](evidence/round-2/session-21.json) |
| 22 | `ejs-sms-smsplus` | `scorched-sms` | `switch-pro-pad` | **PASS** | `1580dae410c0` → `1bdcc7e2aff4` | 5 | True | 18 | [`session-22.json`](evidence/round-2/session-22.json) |
| 23 | `ejs-sms-smsplus` | `sms-dungeon` | `sms-pad` | **PASS** | `825e86ef58a6` → `67ee26b9aaa9` | 6 | False | 14 | [`session-23.json`](evidence/round-2/session-23.json) |
| 24 | `ejs-sms-picodrive` | `royal-game-of-ur-sms` | `xbox-pad` | **PASS** | `f74d14a72f84` → `6b7c53b50f0e` | 4 | False | 18 | [`session-24.json`](evidence/round-2/session-24.json) |
| 25 | `ejs-md-genesis` | `genesis-dungeon-md` | `arcade-stick` | **PASS** | `08b831523164` → `c2e397c9ae3f` | 9 | False | 18 | [`session-25.json`](evidence/round-2/session-25.json) |
| 26 | `ejs-lynx-handy` | `tree-jumper-lynx` | `lynx-pad` | **PASS** | `9fe3b9c9d735` → `510b9d3736e5` | 5 | False | 14 | [`session-26.json`](evidence/round-2/session-26.json) |
| 27 | `ejs-lynx-handy` | `tree-jumper-lynx` | `xbox-pad` | **PASS** | `43236a49c876` → `92dab0a97273` | 5 | False | 18 | [`session-27.json`](evidence/round-2/session-27.json) |
| 28 | `ejs-a5200-a5200` | `lost-miner-5200` | `a5200-pad` | **PASS** | `e62e4bcda215` → `548f505772e0` | 2 | True | 16 | [`session-28.json`](evidence/round-2/session-28.json) |
| 29 | `ejs-a5200-a5200` | `lost-miner-5200` | `playstation-pad` | **PASS** | `e62e4bcda215` → `22860be8b23d` | 3 | True | 18 | [`session-29.json`](evidence/round-2/session-29.json) |
| 30 | `ejs-gba-mgba` | `db-xniq` | `8bitdo-pad` | **PASS** | `269e3fe672af` → `a3e3d3bf3f92` | 11 | True | 18 | [`session-30.json`](evidence/round-2/session-30.json) |
| 31 | `ejs-snes-snes9x` | `pocket-bugs` | `switch-pro-pad` | **PASS** | `133910d25d50` → `f74d14a72f84` | 2 | True | 18 | [`session-31.json`](evidence/round-2/session-31.json) |

## Review of existing entries

- `validate.py` offline and `--online`: 0 errors before and after (every pinned URL re-downloaded and hashed).
- **Mutable URLs fixed.** Five games pointed at a branch: `galaxy-patrol`, `falling-nes`, `roborun-nes`, `pipes-2600`
  (`master`) and `cyloid` (`main`). Each now points at the commit that last changed the file; bytes and SHA-256 are
  unchanged. `roborun-nes`'s `master` branch had been renamed to `main` and only resolved through a GitHub redirect.
  Release-asset URLs (`stallar`, `famidash`, `atari-pong`, `8bit-table-tennis`, Ur) and the pinned CDN are kept.
- **Game licences.** The 12 games taken from authors' repositories were re-checked with the GitHub licence API
  (all match the index); the 26 Homebrew Hub games keep their pinned `game.json` copies in `licenses/`, unchanged.
- **Core licences corrected.** FCEUmm is GPL-2.0 (was listed as GPL-3.0). Snes9x is not GPL: it has its own
  non-commercial licence, now `LicenseRef-Snes9x`. The new Genesis Plus GX and PicoDrive consoles use
  `LicenseRef-Genesis-Plus-GX` and `LicenseRef-PicoDrive` for the same reason. None of these cores is stored here.
- **Player pages.** All 20 console pages are generated by [`tools/build_players.cjs`](../tools/build_players.cjs) from
  the app's shared Kitty player shell (`tools/player-shell/`, byte copies of `templates/_shared/player-shell` at
  `b356c09`; unchanged since `feffeb7`). The 13 EmulatorJS pages shared with the app are byte-identical to the app's
  generated copies at `202c0fd`. Every session drives the pad through the shell's W3C mapping (Start on pad button 9, face buttons
  0-3), which is the `feffeb7` fix; Select (8) and L/R (4/5) were not pressed in the plan.
- **Templates are behind the app (not changed here).** The app's templates now use other games (VOID LANCER, Kit's
  Rooftop Run), different manifests and shell-generated pages; the registry's `templates/` still hold the
  `2026.11.29` versions with the old hand-written pages. Syncing them needs its own round with template sessions.

## Blocked

Tried and not added. Probes for cores use the same generated player page, the pinned loader and the same capture
script, served by a local HTTP server instead of Kiri (the player is identical; the failure is inside the core).
Evidence: [`docs/evidence/round-2/blocked/`](evidence/round-2/blocked/).

| Candidate | Exact result |
|---|---|
| Game Gear on `genesis_plus_gx` (`segaGG`) with Ur GG (GPL-3.0) | Core starts and the frame counter advances (305 → 1083), input logged by the core, but every captured frame is the same all-black frame (`f74d14a72f84…`, 15,549 bytes). An earlier probe (frames not kept) also tried `--use-angle=swiftshader`, Metal, headed Chrome and `webgl2Enabled`: same black frame. No other EmulatorJS core runs Game Gear. |
| Master System on `genesis_plus_gx` with RoboZZle | Same black frame (`f74d14a72f84…`); smsplus and PicoDrive render the same ROM. Genesis Plus GX renders Mega Drive games correctly (sessions #1, #14, #15, #25), so only its 8-bit modes are affected. |
| `ejs-md-picodrive` with Genesis Dungeon | Black frame (`f74d14a72f84…`), counter advancing. The game is listed only for `ejs-md-genesis`; PicoDrive runs Tuxemon MD and Ur. |
| Nintendo DS on `desmume` and `melonds` with Gravity DS (GPL-3.0) | Both boot BIOS-free to the title menu, the core logs input, but the frame never changes (`8aae5d5a2785…`, `b4d6948e1280…`): the menu is touch-only. In an earlier probe (not kept) a mouse tap on the bottom screen raised `The root document of this element is not valid for pointer lock.` and did not reach the core. Needs touch input support in the player shell. |
| Atari 5200 Ur build (`ur-a5200-v0.1.7.a52`) | Core starts and logs input, but the frame never changes (`probe-a5200-a5200-ur`); the 5200 console ships with Curse of the Lost Miner instead. |
| N64 (`mupen64plus_next`, `parallel_n64`), SNES `bsnes` | Not retried: `bsnes` and `snes9x2010` are not in the EmulatorJS 4.2.3 core list (`cores/` on the CDN), N64 failures are recorded in round 1. |
| PC Engine (`mednafen_pce`), Atari 7800 (`prosystem`), PlayStation (`pcsx_rearmed`), ZX Spectrum (`fuse`), Jaguar (`virtualjaguar`), 32X (`picodrive`) | No homebrew game with a redistribution licence from its author and a pinned binary was found (searched GitHub topics and repositories, Homebrew Hub style databases). The candidates found were unlicensed, derived from commercial games, or source-only. |
| C64 / VIC-20 / PET (`vice_*`), Amiga (`puae`), ColecoVision, 3DO, Saturn, PC-FX, Sega CD | Need system ROMs or a BIOS whose redistribution is not clearly free. Skipped. |
| DOS (`dosbox_pure`), PSP | Need threaded cores (SharedArrayBuffer, cross-origin isolation headers) that the player server does not send. Skipped. |
| `keyboard-one-hand`, `keyboard-left-handed` profiles | Not added: the player shell maps keys only from its own built-in list (`config.keys` in `shell.js`, `codeToButton`), and the app shows a controller's `keyboardFallback` only as help text. A custom keyboard profile would show keys that do nothing. Needs an app change first. |

## Held games

| Game | Status |
|---|---|
| `fast-and-fourier-ngp`, `hover-vb` | Still held. No author or licence statement found outside the `ps5-payload-dev/websrv` bundle. |
| `ihmesorsa-ws` | Still held. It is a demo by Dekadence; their MIT licence is on the `dekadencedemo/wonderswan-tools` repository (the tools used to make it), not on the demo binary. |
| `tortimer` | Still held. MIT from its author (celerizer), but its console `gopher64-n64` is only in the app's local catalog. |

## What the app must update

1. Pin the new commit and index SHA-256 in `gamecomposer/registry.py` (`REGISTRY_COMMIT`, `REGISTRY_INDEX_SHA256`).
2. Platform ids: `lynx` is new to the app (add it to `PLATFORM_NAMES` in `desktop/src/input-defaults.js`); `md` and
   `a5200` already have names there. Add player-window sizes in `desktop/src/player-window.cjs` for `md` (320×224),
   `lynx` (160×102) and `a5200` (320×240), and ROM extensions in `LOCAL_GAME_PLATFORMS` (`gamecomposer/api.py`) for
   `.lnx` → `lynx` and `.a52` → `a5200` (`.md`/`.gen` → `md` exist; `.bin` is ambiguous).
3. Optional: add the `md`, `lynx`, `a5200` rows to `RESOLUTION` and the six-button key list in the app's
   `templates/_shared/player-shell/build.cjs`, matching `PLATFORMS` in this repo's `tools/build_players.cjs`.
4. For DS: touch input in the player shell. For keyboard profiles: build `config.keys` from the selected
   controller's `keyboardFallback`.
5. Sync the app's templates into the registry (see "Templates are behind the app").

## Cleanup

`kiri ps -a` before ([`kiri-ps-before.txt`](evidence/round-2/kiri-ps-before.txt)) and after the runs list the same
containers: every sandbox created here was taken `down` (all 31 `down` exits are 0) and none is left. Containers from
earlier workers were left alone, including stopped or never-started orphans (`gc-probe-159-*`, `gc-probe-*`,
`gc-*-nes/-snes/-gg/-md` exited 5 days ago); they are not from this round. `gc174-acceptance` and the owner's running
Kitty app were not touched. The scratch app data and cache are outside the repository.
