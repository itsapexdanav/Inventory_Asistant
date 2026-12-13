"""Create a consistent SQLite snapshot or install it into an EMPTY Docker volume.

No operation replaces an existing destination. Run snapshot using native Python;
run install as the backend image's unprivileged inventory user.
"""

import argparse
import hashlib
import json
import shutil
import sqlite3
from pathlib import Path


def manifest(path):
    with sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True) as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        tables = [
            r[0]
            for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]
        result = {}
        for table in tables:
            quoted = '"' + table.replace('"', '""') + '"'
            rows = sorted(
                json.dumps(row, default=str) for row in db.execute(f"SELECT * FROM {quoted}")
            )
            result[table] = {
                "rows": len(rows),
                "sha256": hashlib.sha256("\n".join(rows).encode()).hexdigest(),
            }
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["snapshot", "install", "inspect"])
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path, nargs="?")
    args = parser.parse_args()
    if args.action == "inspect":
        print(json.dumps(manifest(args.source), indent=2))
        return
    if not args.source.is_file() or not args.destination:
        raise SystemExit("Existing source and a new destination are required.")
    if args.destination.exists():
        raise SystemExit(
            "Refusing to overwrite an existing database; preserve/backup it separately."
        )
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    if args.action == "snapshot":
        # Reserve the filename exclusively; SQLite backup includes committed WAL data.
        with args.destination.open("xb"):
            pass
        with sqlite3.connect(f"{args.source.resolve().as_uri()}?mode=ro", uri=True) as source:
            with sqlite3.connect(args.destination) as target:
                source.backup(target)
    else:
        manifest(args.source)
        with args.source.open("rb") as source, args.destination.open("xb") as target:
            shutil.copyfileobj(source, target)
    result = manifest(args.destination)
    if args.action == "install":
        assert result == manifest(args.source), "Copied records differ from snapshot"
    evidence = args.destination.with_suffix(".manifest.json")
    evidence.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {"action": args.action, "destination": str(args.destination), "tables": result},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
