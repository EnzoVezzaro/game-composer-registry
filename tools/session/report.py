#!/usr/bin/env python3
"""Print the PASS tables for docs/ROUND-2.md from docs/evidence/round-2/session-*.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "docs" / "evidence" / "round-2"


def main() -> int:
    new = set(sys.argv[1].split(",")) if len(sys.argv) > 1 else set()
    sessions = [json.loads(p.read_text()) for p in sorted(EVIDENCE.glob("session-*.json"))]
    rows = ["| # | console | game | controller | result | frame before → after (SHA-256) | distinct frames | static without input | inputs logged by core | evidence |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    per: dict[tuple[str, str], list[tuple[int, str]]] = {}
    for d in sessions:
        c = d.get("capture") or {}
        frames = c.get("frames") or {}
        before = (frames.get("before") or {}).get("sha256", "")[:12]
        after = (frames.get("after") or {}).get("sha256", "")[:12]
        core_log = sum(1 for x in (c.get("inputLog") or {}).get("core", []) if x.get("ok"))
        rows.append(f"| {d['session']} | `{d['consoleId']}` | `{d['gameId']}` | `{d['controllerId']}` | **{d['status']}** | "
                    f"`{before}` → `{after}` | {c.get('distinctFrames')} | {(c.get('idleControl') or {}).get('staticWithoutInput')} | "
                    f"{core_log} | [`session-{d['session']:02d}.json`](evidence/round-2/session-{d['session']:02d}.json) |")
        for kind, key in (("console", "consoleId"), ("game", "gameId"), ("controller", "controllerId")):
            per.setdefault((kind, d[key]), []).append((d["session"], d["status"]))
    entries = ["| kind | id | new | result | sessions |", "|---|---|---|---|---|"]
    order = {"console": 0, "game": 1, "controller": 2}
    for (kind, ident), runs in sorted(per.items(), key=lambda kv: (order[kv[0][0]], kv[0][1])):
        result = "PASS" if any(s == "PASS" for _, s in runs) else "FAIL"
        entries.append(f"| {kind} | `{ident}` | {'yes' if ident in new else ''} | **{result}** | "
                       + ", ".join(f"#{n} {s}" for n, s in runs) + " |")
    print("\n".join(entries))
    print()
    print("\n".join(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
