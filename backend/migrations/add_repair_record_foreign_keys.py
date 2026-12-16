"""Forward-only SQLite migration adding foreign keys to RepairRecord table.

Run explicitly from the backend directory after making a verified database
backup:

    python -m migrations.add_repair_record_foreign_keys --database ./test.db

This migration refuses to create a missing database file. It is safe to rerun
when the schema already includes the foreign keys. It recreates the table
to add proper FK constraints to datasets and leakage_findings.
"""

import argparse
import sqlite3
from pathlib import Path


def upgrade_database(database_path: str | Path) -> bool:
    """Add foreign keys to repair_records by recreating the table.

    Returns True if any schema change occurred. Existing data is preserved.
    The migration assumes the foundational `datasets` and `leakage_findings`
    tables exist and refuses to run otherwise.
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
        required_tables = {"datasets", "leakage_findings", "repair_records"}
        missing_required = required_tables - existing_tables
        if missing_required:
            raise RuntimeError(f"Database missing required tables: {missing_required}")

        # Check if foreign keys already exist
        fk_list = {
            (row[3], row[2], row[4])
            for row in connection.execute('PRAGMA foreign_key_list("repair_records")')
        }
        expected_fks = {
            ("dataset_id", "datasets", "id"),
            ("finding_id", "leakage_findings", "id"),
        }
        if expected_fks.issubset(fk_list):
            connection.commit()
            return False

        # Check current columns
        columns = {
            row[1]: row
            for row in connection.execute('PRAGMA table_info("repair_records")')
        }

        # Create new table with proper foreign keys
        connection.execute("""
            CREATE TABLE repair_records_new (
                id VARCHAR NOT NULL PRIMARY KEY,
                dataset_id VARCHAR NOT NULL REFERENCES datasets(id),
                finding_id VARCHAR REFERENCES leakage_findings(id),
                operation_type VARCHAR NOT NULL,
                status VARCHAR NOT NULL DEFAULT 'pending',
                input_file_sha256 VARCHAR NOT NULL,
                output_file_sha256 VARCHAR,
                output_filename VARCHAR,
                affected_rows INTEGER NOT NULL DEFAULT 0,
                affected_columns JSON,
                quarantine_info JSON,
                operation_metadata JSON,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                completed_at DATETIME,
                error_info JSON
            )
        """)

        # Copy data
        connection.execute("""
            INSERT INTO repair_records_new (
                id, dataset_id, finding_id, operation_type, status,
                input_file_sha256, output_file_sha256, output_filename,
                affected_rows, affected_columns, quarantine_info,
                operation_metadata, created_at, completed_at, error_info
            )
            SELECT
                id, dataset_id, finding_id, operation_type, status,
                input_file_sha256, output_file_sha256, output_filename,
                affected_rows, affected_columns, quarantine_info,
                operation_metadata, created_at, completed_at, error_info
            FROM repair_records
        """)

        # Drop old table and rename new
        connection.execute('DROP TABLE "repair_records"')
        connection.execute('ALTER TABLE repair_records_new RENAME TO "repair_records"')

        # Recreate indexes
        connection.execute('CREATE INDEX ix_repair_records_dataset_id ON repair_records (dataset_id)')
        connection.execute('CREATE INDEX ix_repair_records_finding_id ON repair_records (finding_id)')
        connection.execute('CREATE INDEX ix_repair_records_status ON repair_records (status)')

        # Validate the final schema
        _validate_schema(connection)

        connection.commit()
        return True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _validate_schema(connection: sqlite3.Connection) -> None:
    """Validate the repaired repair_records table schema."""
    # Check columns
    actual = {
        row[1]: row
        for row in connection.execute('PRAGMA table_info("repair_records")')
    }
    expected_columns = {
        "id": ("VARCHAR", True, True),
        "dataset_id": ("VARCHAR", True, False),
        "finding_id": ("VARCHAR", False, False),
        "operation_type": ("VARCHAR", True, False),
        "status": ("VARCHAR", True, False),
        "input_file_sha256": ("VARCHAR", True, False),
        "output_file_sha256": ("VARCHAR", False, False),
        "output_filename": ("VARCHAR", False, False),
        "affected_rows": ("INTEGER", True, False),
        "affected_columns": ("JSON", False, False),
        "quarantine_info": ("JSON", False, False),
        "operation_metadata": ("JSON", False, False),
        "created_at": ("DATETIME", True, False),
        "completed_at": ("DATETIME", False, False),
        "error_info": ("JSON", False, False),
    }
    for col_name, (expected_type, expected_not_null, expected_pk) in expected_columns.items():
        row = actual.get(col_name)
        if row is None:
            raise RuntimeError(f"Incompatible schema: repair_records.{col_name} is missing")
        actual_type = (row[2] or "").upper()
        if (
            actual_type != expected_type
            or bool(row[3]) != expected_not_null
            or bool(row[5]) != expected_pk
        ):
            raise RuntimeError(f"Incompatible schema definition for repair_records.{col_name}")

    # Check foreign keys
    fk_list = {
        (row[3], row[2], row[4])
        for row in connection.execute('PRAGMA foreign_key_list("repair_records")')
    }
    expected_fks = {
        ("dataset_id", "datasets", "id"),
        ("finding_id", "leakage_findings", "id"),
    }
    if not expected_fks.issubset(fk_list):
        raise RuntimeError("Incompatible foreign keys in repair_records")

    # Check indexes
    expected_indexes = {
        "ix_repair_records_dataset_id": ("repair_records", ("dataset_id",), False),
        "ix_repair_records_finding_id": ("repair_records", ("finding_id",), False),
        "ix_repair_records_status": ("repair_records", ("status",), False),
    }
    for index_name, (expected_table, expected_columns, expected_unique) in expected_indexes.items():
        row = connection.execute(
            "SELECT tbl_name FROM sqlite_master WHERE type = 'index' AND name = ?",
            (index_name,),
        ).fetchone()
        if row is None:
            raise RuntimeError(f"Required index {index_name} is missing")
        index_info = connection.execute(
            f'PRAGMA index_list("{expected_table}")'
        ).fetchall()
        details = next((item for item in index_info if item[1] == index_name), None)
        columns = tuple(
            item[2]
            for item in connection.execute(f'PRAGMA index_info("{index_name}")')
        )
        if (
            row[0] != expected_table
            or details is None
            or bool(details[2]) != expected_unique
            or columns != expected_columns
        ):
            raise RuntimeError(f"Incompatible definition for index {index_name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database",
        required=True,
        help="Existing SQLite database file to migrate; no default database is selected.",
    )
    args = parser.parse_args()
    changed = upgrade_database(args.database)
    print(
        "Added foreign keys to repair_records."
        if changed
        else "Foreign keys already exist on repair_records; no changes made."
    )


if __name__ == "__main__":
    main()