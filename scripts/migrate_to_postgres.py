"""Copy an immutable SQLite snapshot into EMPTY PostgreSQL; never replace data.

Reads the target URL from private environment configuration, never CLI arguments.
Copies all mapped records in one transaction, verifies digests and repairs serial
sequences so later app inserts cannot collide with copied primary keys.
"""

import argparse
import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from dotenv import dotenv_values
from sqlalchemy import Integer, create_engine, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

from backend.app.config import ROOT
from backend.app.database import Base
from backend.app.models import entities  # noqa: F401


def canonical(row):
    def normalize(value):
        if isinstance(value, datetime):
            return (
                value.replace(tzinfo=timezone.utc)
                if value.tzinfo is None
                else value.astimezone(timezone.utc)
            )
        return value

    return json.dumps(
        {k: normalize(v) for k, v in row.items()},
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    )


def table_manifest(connection, table):
    values = sorted(canonical(dict(row)) for row in connection.execute(select(table)).mappings())
    return {"rows": len(values), "sha256": hashlib.sha256("\n".join(values).encode()).hexdigest()}


def transfer(source_path, target_url):
    if not source_path.is_file():
        raise ValueError("An existing immutable SQLite snapshot is required")
    url = make_url(target_url)
    if url.get_backend_name() not in ("postgres", "postgresql"):
        raise ValueError("Target must be PostgreSQL; SQLite originals are never migration targets")
    target = create_engine(url.set(drivername="postgresql+psycopg"), pool_pre_ping=True)
    source = create_engine(
        "sqlite://",
        creator=lambda: sqlite3.connect(source_path.resolve().as_uri() + "?mode=ro", uri=True),
        poolclass=NullPool,
    )
    tables = Base.metadata.sorted_tables
    try:
        # Apply real versioned schema, not metadata.create_all().
        with target.begin() as connection:
            config = Config(str(ROOT / "alembic.ini"))
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        with source.connect() as original, target.begin() as destination:
            assert original.exec_driver_sql("PRAGMA integrity_check").scalar() == "ok"
            assert not original.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
            destination.execute(text("SELECT pg_advisory_xact_lock(74618021)"))
            names = ", ".join(destination.dialect.identifier_preparer.quote(t.name) for t in tables)
            destination.exec_driver_sql("LOCK TABLE " + names + " IN ACCESS EXCLUSIVE MODE")
            if any(destination.scalar(select(func.count()).select_from(t)) for t in tables):
                raise ValueError("Target contains records; refusing to overwrite or merge")
            report = {}
            for table in tables:
                rows = original.execute(select(table)).mappings()
                while batch := rows.fetchmany(1000):
                    converted = [
                        {
                            k: v.replace(tzinfo=timezone.utc)
                            if isinstance(v, datetime) and v.tzinfo is None
                            else v
                            for k, v in row.items()
                        }
                        for row in batch
                    ]
                    destination.execute(table.insert(), converted)
                before = table_manifest(original, table)
                after = table_manifest(destination, table)
                if before != after:
                    raise ValueError("Copied record digest differs; transaction will roll back")
                report[table.name] = after
                for column in table.primary_key:
                    if isinstance(column.type, Integer):
                        sequence = destination.scalar(
                            text("SELECT pg_get_serial_sequence(:table_name, :column_name)"),
                            {"table_name": table.name, "column_name": column.name},
                        )
                        if sequence:
                            maximum = destination.scalar(select(func.max(column)))
                            destination.execute(
                                text(
                                    "SELECT setval(CAST(:sequence AS regclass), :maximum, :has_rows)"
                                ),
                                {
                                    "sequence": sequence,
                                    "maximum": maximum or 1,
                                    "has_rows": maximum is not None,
                                },
                            )
            return report
    finally:
        source.dispose()
        target.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--target-env", default="RENDER_DATABASE_URL")
    parser.add_argument("--confirm-empty-target", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "runtime/render-data-transfer.json")
    args = parser.parse_args()
    if not args.confirm_empty_target:
        raise SystemExit("No data copied. Explicit --confirm-empty-target is required.")
    private = {**dotenv_values(ROOT / ".env"), **dotenv_values(ROOT / ".env.render")}
    target = os.getenv(args.target_env) or private.get(args.target_env)
    if not target:
        raise SystemExit("Target URL missing from private environment configuration")
    try:
        report = transfer(args.source, target)
    except Exception as error:
        print(
            json.dumps(
                {
                    "copied": False,
                    "error_type": type(error).__name__,
                    "message": "Migration stopped safely. No existing records were overwritten; private database URLs were withheld.",
                }
            )
        )
        return 1
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(
        json.dumps(
            {
                "copied": True,
                "tables": report,
                "source_preserved": True,
                "target": "PostgreSQL (URL withheld)",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "copied": True,
                "tables": {k: v["rows"] for k, v in report.items()},
                "all_record_digests_match": True,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
