"""Forward-only SQLite migration for ModelArtifact.format column.

Run explicitly after backup verification:

    python -m migrations.add_model_artifact_format --database .\\test.db

This script never creates a missing database and refuses to run without
the model_artifacts table. It is safe to rerun when its schema is already present.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


def upgrade_database(database_path: str | Path) -> bool:
    """Add format column to model_artifacts table.

    Returns True if any schema change occurred. Existing data is not updated
    or removed. The migration assumes the model_artifacts table exists and
    refuses to run otherwise.
    """
    path = Path(database_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Database file does not exist: {path}")

    connection = sqlite3.connect(f"{path.as_uri()}?mode=rw", uri=True, timeout=30)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        existing_tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        if "model_artifacts" not in existing_tables:
            raise RuntimeError("Database missing required table: model_artifacts")

        # Check if format column already exists
        columns = {
            row[1] for row in connection.execute('PRAGMA table_info("model_artifacts")')
        }

        changed = False
        if "format" not in columns:
            connection.execute(
                'ALTER TABLE model_artifacts ADD COLUMN format VARCHAR'
            )
            changed = True

        # Validate the column contract
        actual = {
            row[1]: row
            for row in connection.execute('PRAGMA table_info("model_artifacts")')
        }
        format_row = actual.get("format")
        if format_row is None:
            raise RuntimeError("Incompatible schema: model_artifacts.format is missing")
        actual_type = (format_row[2] or "").upper()
        if actual_type != "VARCHAR":
            raise RuntimeError(
                f"Incompatible schema definition for model_artifacts.format: expected VARCHAR, got {actual_type}"
            )
        # format is nullable (no NOT NULL constraint)
        if bool(format_row[3]):
            raise RuntimeError(
                "Incompatible schema definition for model_artifacts.format: expected nullable"
            )
        if bool(format_row[5]):
            raise RuntimeError(
                "Incompatible schema definition for model_artifacts.format: expected non-primary-key"
            )

        connection.commit()
        return changed
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, help="Existing SQLite database file")
    args = parser.parse_args()
    changed = upgrade_database(args.database)
    print("ModelArtifact.format column added." if changed else "ModelArtifact.format column already exists; no changes made.")


if __name__ == "__main__":
    main()