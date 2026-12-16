"""Forward-only SQLite migration for Model Evaluation tables.

Run explicitly after backup verification:

    python -m migrations.add_model_evaluations --database .\\test.db

This script never creates a missing database and refuses to run without
the foundational datasets and model_artifacts tables. It is safe to rerun
when its schema is already present.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


_TABLES = {
    "model_evaluations": """
        CREATE TABLE model_evaluations (
            id VARCHAR NOT NULL PRIMARY KEY,
            owner_user_id VARCHAR NOT NULL REFERENCES users(id),
            model_artifact_id VARCHAR NOT NULL REFERENCES model_artifacts(id),
            dataset_id VARCHAR NOT NULL REFERENCES datasets(id),
            evaluation_type VARCHAR NOT NULL,
            split_strategy VARCHAR NOT NULL,
            split_config JSON,
            target_column JSON,
            metrics_json JSON,
            raw_predictions_path VARCHAR,
            status VARCHAR NOT NULL DEFAULT 'pending',
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            completed_at DATETIME,
            error_info JSON
        )
    """,
    "model_evaluation_comparisons": """
        CREATE TABLE model_evaluation_comparisons (
            id VARCHAR NOT NULL PRIMARY KEY,
            owner_user_id VARCHAR NOT NULL REFERENCES users(id),
            baseline_evaluation_id VARCHAR NOT NULL REFERENCES model_evaluations(id),
            corrected_evaluation_id VARCHAR NOT NULL REFERENCES model_evaluations(id),
            dataset_id VARCHAR NOT NULL REFERENCES datasets(id),
            comparison_json JSON NOT NULL,
            conclusion VARCHAR NOT NULL,
            created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """,
}

_INDEXES = {
    "ix_model_evaluations_owner_user_id": "CREATE INDEX ix_model_evaluations_owner_user_id ON model_evaluations (owner_user_id)",
    "ix_model_evaluations_model_artifact_id": "CREATE INDEX ix_model_evaluations_model_artifact_id ON model_evaluations (model_artifact_id)",
    "ix_model_evaluations_dataset_id": "CREATE INDEX ix_model_evaluations_dataset_id ON model_evaluations (dataset_id)",
    "ix_model_evaluations_status": "CREATE INDEX ix_model_evaluations_status ON model_evaluations (status)",
    "ix_model_evaluation_comparisons_owner_user_id": "CREATE INDEX ix_model_evaluation_comparisons_owner_user_id ON model_evaluation_comparisons (owner_user_id)",
    "ix_model_evaluation_comparisons_baseline_evaluation_id": "CREATE INDEX ix_model_evaluation_comparisons_baseline_evaluation_id ON model_evaluation_comparisons (baseline_evaluation_id)",
    "ix_model_evaluation_comparisons_corrected_evaluation_id": "CREATE INDEX ix_model_evaluation_comparisons_corrected_evaluation_id ON model_evaluation_comparisons (corrected_evaluation_id)",
    "ix_model_evaluation_comparisons_dataset_id": "CREATE INDEX ix_model_evaluation_comparisons_dataset_id ON model_evaluation_comparisons (dataset_id)",
}

_COLUMN_CONTRACTS = {
    "model_evaluations": {
        "id": ("VARCHAR", True, True),
        "owner_user_id": ("VARCHAR", True, False),
        "model_artifact_id": ("VARCHAR", True, False),
        "dataset_id": ("VARCHAR", True, False),
        "evaluation_type": ("VARCHAR", True, False),
        "split_strategy": ("VARCHAR", True, False),
        "split_config": ("JSON", False, False),
        "target_column": ("JSON", False, False),
        "metrics_json": ("JSON", False, False),
        "raw_predictions_path": ("VARCHAR", False, False),
        "status": ("VARCHAR", True, False),
        "created_at": ("DATETIME", True, False),
        "completed_at": ("DATETIME", False, False),
        "error_info": ("JSON", False, False),
    },
    "model_evaluation_comparisons": {
        "id": ("VARCHAR", True, True),
        "owner_user_id": ("VARCHAR", True, False),
        "baseline_evaluation_id": ("VARCHAR", True, False),
        "corrected_evaluation_id": ("VARCHAR", True, False),
        "dataset_id": ("VARCHAR", True, False),
        "comparison_json": ("JSON", True, False),
        "conclusion": ("VARCHAR", True, False),
        "created_at": ("DATETIME", True, False),
    },
}

_EXPECTED_FOREIGN_KEYS = {
    "model_evaluations": {
        ("owner_user_id", "users", "id"),
        ("model_artifact_id", "model_artifacts", "id"),
        ("dataset_id", "datasets", "id"),
    },
    "model_evaluation_comparisons": {
        ("owner_user_id", "users", "id"),
        ("baseline_evaluation_id", "model_evaluations", "id"),
        ("corrected_evaluation_id", "model_evaluations", "id"),
        ("dataset_id", "datasets", "id"),
    },
}

# Default values that SQLAlchemy may not have set; we validate presence but accept None
_EXPECTED_DEFAULTS = {
    ("model_evaluations", "status"): "PENDING",
    ("model_evaluations", "created_at"): "CURRENT_TIMESTAMP",
    ("model_evaluation_comparisons", "created_at"): "CURRENT_TIMESTAMP",
}

_INDEX_CONTRACTS = {
    "ix_model_evaluations_owner_user_id": ("model_evaluations", ("owner_user_id",), False),
    "ix_model_evaluations_model_artifact_id": ("model_evaluations", ("model_artifact_id",), False),
    "ix_model_evaluations_dataset_id": ("model_evaluations", ("dataset_id",), False),
    "ix_model_evaluations_status": ("model_evaluations", ("status",), False),
    "ix_model_evaluation_comparisons_owner_user_id": ("model_evaluation_comparisons", ("owner_user_id",), False),
    "ix_model_evaluation_comparisons_baseline_evaluation_id": ("model_evaluation_comparisons", ("baseline_evaluation_id",), False),
    "ix_model_evaluation_comparisons_corrected_evaluation_id": ("model_evaluation_comparisons", ("corrected_evaluation_id",), False),
    "ix_model_evaluation_comparisons_dataset_id": ("model_evaluation_comparisons", ("dataset_id",), False),
}


def _validate_column_contracts(connection: sqlite3.Connection) -> None:
    for table_name, expected_columns in _COLUMN_CONTRACTS.items():
        actual = {
            row[1]: row
            for row in connection.execute(f'PRAGMA table_info("{table_name}")')
        }
        for column_name, (expected_type, expected_not_null, expected_pk) in expected_columns.items():
            row = actual.get(column_name)
            if row is None:
                raise RuntimeError(
                    f"Incompatible schema: {table_name}.{column_name} is missing"
                )
            actual_type = (row[2] or "").upper()
            if (
                actual_type != expected_type
                or bool(row[3]) != expected_not_null
                or bool(row[5]) != expected_pk
            ):
                raise RuntimeError(
                    f"Incompatible schema definition for {table_name}.{column_name}"
                )
            expected_default = _EXPECTED_DEFAULTS.get((table_name, column_name))
            actual_default = (row[4] or "").strip(" ()'\"").upper()
            # Accept None default (SQLAlchemy behavior) or matching expected default
            if expected_default and actual_default and actual_default != expected_default:
                raise RuntimeError(
                    f"Incompatible default for {table_name}.{column_name}"
                )

    for table_name, expected in _EXPECTED_FOREIGN_KEYS.items():
        actual = {
            (row[3], row[2], row[4])
            for row in connection.execute(f'PRAGMA foreign_key_list("{table_name}")')
        }
        if not expected.issubset(actual):
            raise RuntimeError(f"Incompatible foreign keys in {table_name}")


def _validate_index_contracts(connection: sqlite3.Connection) -> None:
    for index_name, (expected_table, expected_columns, expected_unique) in _INDEX_CONTRACTS.items():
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


def _validate_schema(connection: sqlite3.Connection) -> None:
    _validate_column_contracts(connection)
    _validate_index_contracts(connection)


def upgrade_database(database_path: str | Path) -> bool:
    """Create model evaluation tables with proper foreign keys and indexes.

    Returns True if any schema change occurred. Existing data is not updated
    or removed. The migration assumes the foundational `datasets`, `users`,
    and `model_artifacts` tables exist and refuses to run otherwise.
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
        required_tables = {"datasets", "users", "model_artifacts"}
        missing_required = required_tables - existing_tables
        if missing_required:
            raise RuntimeError(f"Database missing required tables: {missing_required}")

        changed = False
        for table_name, create_sql in _TABLES.items():
            if table_name not in existing_tables:
                connection.execute(create_sql)
                changed = True

        existing_indexes = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index'"
            )
        }
        for index_name, create_sql in _INDEXES.items():
            if index_name not in existing_indexes:
                connection.execute(create_sql)
                changed = True

        # Validate the final schema before commit. Any mismatch raises inside
        # the transaction, rolling back all DDL performed by this invocation.
        _validate_schema(connection)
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
    print("Model evaluation tables added." if changed else "Model evaluation tables already exist; no changes made.")


if __name__ == "__main__":
    main()