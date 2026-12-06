#!/usr/bin/env python3
"""Real Kitty/Kiri sessions for registry entries (the evidence behind docs/ROUND-2.md).

For each plan row this creates a disposable sandbox through the Kitty app's own API from
THIS checkout's index.json (file:// registry URL), starts it with `gamecompose up` on Kiri,
drives the player with capture.cjs (real Chrome, W3C gamepad stub), then runs `down` on
that sandbox only. Nothing else on the machine is touched.

    python3 tools/session/run_sessions.py --app ~/src/game-composer --python ~/src/game-composer/.venv/bin/python \
        --playwright /path/to/node_modules/playwright --work /tmp/kitty-sessions tools/session/plan-round-2.json

Writes docs/evidence/round-2/session-NN.json; frames go to docs/evidence/round-2/frames/ (git-ignored,
their SHA-256 are in the JSON).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from check_registration import fingerprint  # noqa: E402
HERE = Path(__file__).resolve().parent
URL_RE = re.compile(r"http://127\.0\.0\.1:\d+/")
SEQ = ["start", "start", "south", "east", "dpad-right", "dpad-down", "west", "north", "start"]


def steps_for(controller: dict, platform: str, seq: list[str]) -> list[dict]:
    mappings = controller["defaultMapping"]
    mapping = mappings.get(platform) or next(iter(mappings.values()))
    reverse: dict[str, str] = {}
    for button, target in mapping.items():
        if target == "dpad":
            for d in ("up", "down", "left", "right"):
                reverse.setdefault(f"dpad-{d}", f"{button}:{d}")
        else:
            reverse.setdefault(target, button)
    return [{"button": reverse[t], "target": t} for t in seq if t in reverse]


def run(cmd: list[str], cwd: Path, env: dict, timeout: int) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout + "\n" + p.stderr
    except subprocess.TimeoutExpired:
        return 124, f"TIMEOUT after {timeout}s"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plan")
    ap.add_argument("--app", required=True, help="checkout of the Kitty app (game-composer)")
    ap.add_argument("--python", default=sys.executable, help="python with the app's dependencies")
    ap.add_argument("--playwright", default="playwright", help="Playwright module path for node")
    ap.add_argument("--work", required=True, help="scratch folder for the app data dir and cache")
    ap.add_argument("--out", default=str(ROOT / "docs" / "evidence" / "round-2"))
    ap.add_argument("--only", default="", help="comma-separated session numbers")
    args = ap.parse_args(argv)

    app, work, out = Path(args.app).resolve(), Path(args.work).resolve(), Path(args.out).resolve()
    data, cache = work / "data", work / "cache"
    for d in (data, cache, out):
        d.mkdir(parents=True, exist_ok=True)
    registry_url = (ROOT / "index.json").as_uri()
    os.environ.update(GAMECOMPOSER_REGISTRY_URL=registry_url, GAMECOMPOSER_DATA_DIR=str(data))
    sys.path.insert(0, str(app))
    from gamecomposer import api  # noqa: PLC0415 - the app is only importable after the path is set

    by_id = {e["id"]: e for e in json.loads((ROOT / "index.json").read_text())["entries"]}
    env = {**os.environ, "PYTHONPATH": str(app)}
    wanted = {int(x) for x in args.only.split(",") if x.strip()}
    failures = 0
    for row in json.loads(Path(args.plan).read_text()):
        n = row["n"]
        if wanted and n not in wanted:
            continue
        console, game, controller = row["console"], row["game"], row["controller"]
        platform = by_id[console]["platform"]
        name = f"kr2-{n:02d}-{console}"[:48]
        rec = {"session": n, "sandbox": name, "consoleId": console, "gameId": game, "controllerId": controller,
               "platform": platform, "start": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "registration": {"game": fingerprint(by_id[game]), "console": fingerprint(by_id[console])}}
        base = {"dataDir": str(data), "cacheDir": str(cache), "registryUrl": registry_url}
        created = api.request("sandbox.create", {**base, "name": name, "consoleId": console,
                                                  "gameId": game, "controllerId": controller})
        if not created.get("ok"):
            rec.update(status="BLOCKED", stage="sandbox.create", error=created.get("error"))
        else:
            manifest = created["data"]["manifestPath"]
            code, output = run([args.python, "-m", "gamecomposer.cli", "-f", manifest, "--no-open", "up"], app, env, 600)
            match = URL_RE.search(output)
            rec["up"] = {"exit": code, "tail": output[-400:]}
            if code != 0 or not match:
                rec.update(status="BLOCKED", stage="up")
            else:
                entry = f"s{n:02d}-{console}__{game}__{controller}"
                steps = steps_for(by_id[controller], platform, row.get("seq") or SEQ)
                cenv = {**os.environ, "PW": args.playwright, "PLAYER_URL": match.group(0), "OUT": str(out),
                        "ENTRY": entry, "CORE": by_id[console].get("core") or "", "PLATFORM": platform,
                        "PROFILE": controller, "STEPS": json.dumps(steps)}
                _, coutput = run(["node", str(HERE / "capture.cjs")], ROOT, cenv, 300)
                cap_file = out / f"{entry}.capture.json"
                capture = json.loads(cap_file.read_text()) if cap_file.is_file() else {"status": "BLOCKED", "error": coutput[-800:]}
                cap_file.unlink(missing_ok=True)
                rec.update(capture=capture, status=capture.get("status", "BLOCKED"))
            down, doutput = run([args.python, "-m", "gamecomposer.cli", "-f", manifest, "--no-open", "down"], app, env, 180)
            rec["down"] = {"exit": down, "tail": doutput[-300:]}
        rec["end"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        (out / f"session-{n:02d}.json").write_text(json.dumps(rec, indent=2) + "\n")
        failures += rec["status"] != "PASS"
        print(f"[{n}] {console} {game} {controller} -> {rec['status']} {rec.get('stage', '')}", flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
