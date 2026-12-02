#!/usr/bin/env python3
"""Print Stream Deck profile grids without exposing sensitive settings."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

DEFAULT_ROOT = Path.home() / "Library/Application Support/com.elgato.StreamDeck/ProfilesV3"


def summarize(action: dict | None) -> str:
    if not action:
        return "EMPTY"
    name = action.get("Name") or action.get("UUID") or "ACTION"
    settings = action.get("Settings") or {}
    states = action.get("States") or [{}]
    title = states[0].get("Title") if states and isinstance(states[0], dict) else None
    suffix = ""
    if "port" in settings:
        suffix = f" {settings['port']}"
    elif settings.get("mode"):
        suffix = f" {settings['mode']}"
    elif "path" in settings:
        suffix = " path=" + Path(str(settings["path"]).strip('"')).name[:16]
    elif title:
        suffix = " " + str(title).replace("\n", " ")[:16]
    return f"{name}{suffix}"


def iter_manifests(root: Path, explicit: str | None):
    if explicit:
        yield Path(explicit).expanduser()
        return
    yield from sorted(root.glob("*.sdProfile/Profiles/*/manifest.json"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", nargs="?", help="Optional profile manifest path")
    parser.add_argument("--root", default=str(DEFAULT_ROOT), help="ProfilesV3 root")
    parser.add_argument("--cols", type=int, default=5)
    parser.add_argument("--rows", type=int, default=3)
    args = parser.parse_args()

    for manifest in iter_manifests(Path(args.root).expanduser(), args.manifest):
        try:
            data = json.loads(manifest.read_text())
            actions = (data.get("Controllers") or [{}])[0].get("Actions") or {}
        except Exception as exc:  # noqa: BLE001 - diagnostic helper
            print(f"{manifest}: failed to read: {exc}")
            continue
        print(f"\nprofile={manifest}")
        for y in range(args.rows):
            cells = []
            for x in range(args.cols):
                key = f"{x},{y}"
                cells.append(f"{key}: {summarize(actions.get(key))}")
            print(" | ".join(cells))
        empty = [f"{x},{y}" for y in range(args.rows) for x in range(args.cols) if f"{x},{y}" not in actions]
        print("empty=" + (", ".join(empty) if empty else "none"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
