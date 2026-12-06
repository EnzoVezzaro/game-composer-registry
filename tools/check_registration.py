#!/usr/bin/env python3
"""Require a Kitty run receipt for each added or source-changed playable entry."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROOFS = (
    "player_http_ok", "kitty_shell", "emulator_started", "core_matches",
    "frame_captured", "gamepad_seen_by_shell", "input_reached_core", "frame_changed_after_input",
)


def fingerprint(entry: dict) -> str:
    """Bind receipts to the actual ROM, emulator, and runtime, not mutable descriptions."""
    if entry["kind"] == "game":
        source = {k: entry.get(k) for k in ("id", "platform", "rom")}
    else:
        source = {k: entry.get(k) for k in ("id", "platform", "core", "emulator", "manifest", "buildContext")}
        ctx = entry.get("buildContext")
        if isinstance(ctx, str):
            source["runtimeFiles"] = sorted(
                (file for file in entry.get("files", []) if file["path"].startswith(ctx.rstrip("/") + "/")),
                key=lambda file: file["path"],
            )
    return hashlib.sha256(json.dumps(source, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def runtime_entries(index: dict) -> dict[tuple[str, str], dict]:
    return {(entry["kind"], entry["id"]): entry for entry in index["entries"]
            if entry["kind"] in ("game", "console")}


def pending(base: dict, candidate: dict, receipts: list[dict]) -> set[tuple[str, str]]:
    previous, current = runtime_entries(base), runtime_entries(candidate)
    needed = {key for key, entry in current.items()
              if key not in previous or fingerprint(entry) != fingerprint(previous[key])
              or (key[0] == "game" and set(entry["consoles"]) - set(previous[key]["consoles"]))}
    tested = set()
    for receipt in receipts:
        if receipt.get("status") != "PASS" or receipt.get("up", {}).get("exit") != 0:
            continue
        g, c = ("game", receipt.get("gameId")), ("console", receipt.get("consoleId"))
        game, console = current.get(g), current.get(c)
        if not game or not console or c[1] not in game.get("consoles", []):
            continue
        if receipt.get("registration") != {"game": fingerprint(game), "console": fingerprint(console)}:
            continue
        capture = receipt.get("capture") or {}
        checks = capture.get("checks") or {}
        if capture.get("status") != "PASS" or not all(checks.get(key) is True for key in PROOFS):
            continue
        frames = capture.get("frames", {})
        before, after = (frames.get(label, {}).get("sha256", "") for label in ("before", "after"))
        observations = (after, *capture.get("stepFrames", []))
        if not re.fullmatch(r"[0-9a-f]{64}", before) or not any(
            re.fullmatch(r"[0-9a-f]{64}", value) and value != before for value in observations
        ):
            continue
        tested.add((g, c))
    for g, c in tested:
        needed.discard(c)
        # For a new artifact, one compatible core suffices. Any new
        # compatibility claim on an existing title must also be exercised.
        new_targets = set(current[g]["consoles"]) - set(previous.get(g, current[g])["consoles"])
        if all((g, ("console", target)) in tested for target in new_targets):
            needed.discard(g)
    return needed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-index", type=Path, required=True)
    parser.add_argument("--index", type=Path, default=ROOT / "index.json")
    parser.add_argument("--receipts", type=Path, default=ROOT / "docs/evidence/registration")
    args = parser.parse_args()
    def read(path: Path) -> dict:
        return json.loads(path.read_text(encoding="utf-8"))

    missing = pending(read(args.base_index), read(args.index),
                      [read(path) for path in sorted(args.receipts.glob("*.json"))])
    for kind, eid in sorted(missing):
        print(f"ERROR {kind}/{eid}: missing a successful Kitty run receipt for the current artifact")
    print(f"Registration evidence: {len(missing)} unverified entries")
    return bool(missing)


if __name__ == "__main__":
    raise SystemExit(main())
