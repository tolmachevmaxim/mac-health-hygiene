#!/usr/bin/env python3
"""Bounded, read-only Mac health audit. It never prompts for elevation."""

from __future__ import annotations

import argparse
import json
import pathlib
import plistlib
import subprocess
import time
from typing import Any


HOME = pathlib.Path.home()


def run(command: list[str], timeout: int = 15) -> dict[str, Any]:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
        return {
            "ok": result.returncode == 0,
            "code": result.returncode,
            "stdout": result.stdout.strip(),
            "stderr": result.stderr.strip()[:1000],
        }
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "error": str(exc)}


def system_snapshot() -> dict[str, Any]:
    commands = {
        "macos": ["sw_vers"],
        "uptime": ["uptime"],
        "memory_pressure": ["memory_pressure"],
        "swap": ["sysctl", "-n", "vm.swapusage"],
        "thermal": ["pmset", "-g", "therm"],
        "disk_data": ["df", "-h", "/System/Volumes/Data"],
        "top_cpu": ["ps", "-axo", "pid,ppid,%cpu,%mem,rss,etime,comm"],
        "top_rss": ["ps", "-axo", "pid,ppid,%cpu,%mem,rss,etime,comm"],
    }
    snapshot = {name: run(command) for name, command in commands.items()}
    for key, column in (("top_cpu", 2), ("top_rss", 4)):
        lines = snapshot[key].get("stdout", "").splitlines()
        header, rows = lines[:1], lines[1:]
        try:
            rows.sort(key=lambda line: float(line.split()[column]), reverse=True)
        except (ValueError, IndexError):
            pass
        snapshot[key]["stdout"] = "\n".join(header + rows[:20])
    return snapshot


def launch_inventory() -> list[dict[str, Any]]:
    roots = [
        HOME / "Library/LaunchAgents",
        pathlib.Path("/Library/LaunchAgents"),
        pathlib.Path("/Library/LaunchDaemons"),
    ]
    items: list[dict[str, Any]] = []
    for root in roots:
        if not root.exists():
            continue
        for path in sorted(root.glob("*.plist")):
            item: dict[str, Any] = {"path": str(path)}
            try:
                with path.open("rb") as handle:
                    data = plistlib.load(handle)
                args = data.get("ProgramArguments") or []
                program = data.get("Program") or (args[0] if args else None)
                item.update({
                    "label": data.get("Label"),
                    "program": program,
                    "program_exists": pathlib.Path(program).exists() if program else None,
                    "run_at_load": bool(data.get("RunAtLoad")),
                    "keep_alive": data.get("KeepAlive", False),
                    "start_interval": data.get("StartInterval"),
                    "start_calendar": data.get("StartCalendarInterval"),
                })
            except Exception as exc:
                item["parse_error"] = str(exc)
            items.append(item)
    return items


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    payload = {
        "generated_at": int(time.time()),
        "read_only": True,
        "system": system_snapshot(),
        "launch_items": launch_inventory(),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
