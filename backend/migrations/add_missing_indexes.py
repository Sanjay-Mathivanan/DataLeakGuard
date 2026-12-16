"""Forward-only SQLite migration adding missing indexes to all tables.

Run explicitly after backup verification:

    python -m migrations.add_missing_indexes --database .\\test.db

This script never creates a missing database and refuses to run without
required tables. It is safe to rerun when indexes already exist.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


# Expected indexes per table (index_name, table_name, columns, unique)
# Note: Primary key columns automatically get implicit indexes (sqlite_autoindex_*),
# so we don't create separate named indexes for them unless the model explicitly
# defines index=True AND we want a named index. For this project, we skip PK indexes
# since the implicit index is sufficient.
EXPECTED_INDEXES = [
    # datasets
    ("ix_datasets_name", "datasets", ("name",), False),
    ("ix_datasets_owner_user_id", "datasets", ("owner_user_id",), False),
    # leakage_findings
    ("ix_leakage_findings_dataset_id", "leakage_findings", ("dataset_id",), False),
    # users
    ("ix_users_email", "users", ("email",), True),
    # auth_sessions
    ("ix_auth_sessions_user_id", "auth_sessions", ("user_id",), False),
    ("ix_auth_sessions_token_hash", "auth_sessions", ("token_hash",), True),
    ("ix_auth_sessions_expires_at", "auth_sessions", ("expires_at",), False),
    # repair_records
    ("ix_repair_records_dataset_id", "repair_records", ("dataset_id",), False),
    ("ix_repair_records_finding_id", "repair_records", ("finding_id",), False),
    ("ix_repair_records_status", "repair_records", ("status",), False),
    # audit_events
    ("ix_audit_events_user_id", "audit_events", ("user_id",), False),
    ("ix_audit_events_dataset_id", "audit_events", ("dataset_id",), False),
    ("ix_audit_events_finding_id", "audit_events", ("finding_id",), False),
    ("ix_audit_events_operation_id", "audit_events", ("operation_id",), False),
    ("ix_audit_events_event_type", "audit_events", ("event_type",), False),
    ("ix_audit_events_created_at", "audit_events", ("created_at",), False),
    # notifications
    ("ix_notifications_user_id", "notifications", ("user_id",), False),
    ("ix_notifications_event_type", "notifications", ("event_type",), False),
    ("ix_notifications_created_at", "notifications", ("created_at",), False),
    ("ix_notifications_dataset_id", "notifications", ("dataset_id",), False),
    ("ix_notifications_finding_id", "notifications", ("finding_id",), False),
    ("ix_notifications_operation_id", "notifications", ("operation_id",), False),
    # model_artifacts
    ("ix_model_artifacts_owner_user_id", "model_artifacts", ("owner_user_id",), False),
    ("ix_model_artifacts_sha256", "model_artifacts", ("sha256",), False),
    # provenance_records
    ("ix_provenance_records_owner_user_id", "provenance_records", ("owner_user_id",), False),
    ("ix_provenance_records_dataset_id", "provenance_records", ("dataset_id",), False),
    # distribution_comparisons
    ("ix_distribution_comparisons_owner_user_id", "distribution_comparisons", ("owner_user_id",), False),
    ("ix_distribution_comparisons_reference_dataset_id", "distribution_comparisons", ("reference_dataset_id",), False),
    ("ix_distribution_comparisons_comparison_dataset_id", "distribution_comparisons", ("comparison_dataset_id",), False),
    # impact_metrics
    ("ix_impact_metrics_owner_user_id", "impact_metrics", ("owner_user_id",), False),
    ("ix_impact_metrics_dataset_id", "impact_metrics", ("dataset_id",), False),
    # report_metadata
    ("ix_report_metadata_owner_user_id", "report_metadata", ("owner_user_id",), False),
    ("ix_report_metadata_dataset_id", "report_metadata", ("dataset_id",), False),
    # model_evaluations
    ("ix_model_evaluations_owner_user_id", "model_evaluations", ("owner_user_id",), False),
    ("ix_model_evaluations_model_artifact_id", "model_evaluations", ("model_artifact_id",), False),
    ("ix_model_evaluations_dataset_id", "model_evaluations", ("dataset_id",), False),
    ("ix_model_evaluations_status", "model_evaluations", ("status",), False),
    # model_evaluation_comparisons
    ("ix_model_evaluation_comparisons_owner_user_id", "model_evaluation_comparisons", ("owner_user_id",), False),
    ("ix_model_evaluation_comparisons_baseline_evaluation_id", "model_evaluation_comparisons", ("baseline_evaluation_id",), False),
    ("ix_model_evaluation_comparisons_corrected_evaluation_id", "model_evaluation_comparisons", ("corrected_evaluation_id",), False),
    ("ix_model_evaluation_comparisons_dataset_id", "model_evaluation_comparisons", ("dataset_id",), False),
]


def upgrade_database(database_path: str | Path) -> bool:
    """Add missing indexes to all tables.

    Returns True if any schema change occurred.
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
        required_tables = {
            "datasets", "leakage_findings", "users", "auth_sessions",
            "repair_records", "audit_events", "notifications",
            "model_artifacts", "provenance_records", "distribution_comparisons",
            "impact_metrics", "report_metadata", "model_evaluations",
            "model_evaluation_comparisons"
        }
        missing_required = required_tables - existing_tables
        if missing_required:
            raise RuntimeError(f"Database missing required tables: {missing_required}")

        # Get existing indexes
        existing_indexes = {
            row[1]
            for row in connection.execute(
                "SELECT type, name, tbl_name, rootpage, sql FROM sqlite_master WHERE type = 'index' AND name NOT LIKE 'sqlite_%'"
            )
        }

        changed = False
        for index_name, table_name, columns, unique in EXPECTED_INDEXES:
            if index_name in existing_indexes:
                # Verify index is correct
                if not _validate_index(connection, index_name, table_name, columns, unique):
                    raise RuntimeError(f"Index {index_name} exists but has incompatible definition")
                continue

            # Create the index
            columns_str = ", ".join(columns)
            unique_str = "UNIQUE " if unique else ""
            sql = f"CREATE {unique_str}INDEX {index_name} ON {table_name} ({columns_str})"
            connection.execute(sql)
            changed = True

        connection.commit()
        return changed
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _validate_index(
    connection: sqlite3.Connection,
    index_name: str,
    expected_table: str,
    expected_columns: tuple,
    expected_unique: bool
) -> bool:
    """Validate an existing index matches expected definition."""
    row = connection.execute(
        "SELECT tbl_name FROM sqlite_master WHERE type = 'index' AND name = ?",
        (index_name,),
    ).fetchone()
    if row is None:
        return False
    if row[0] != expected_table:
        return False

    index_info = connection.execute(
        f'PRAGMA index_list("{expected_table}")'
    ).fetchall()
    details = next((item for item in index_info if item[1] == index_name), None)
    if details is None:
        return False
    if bool(details[2]) != expected_unique:
        return False

    columns = tuple(
        item[2]
        for item in connection.execute(f'PRAGMA index_info("{index_name}")')
    )
    if columns != expected_columns:
        return False

    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, help="Existing SQLite database file")
    args = parser.parse_args()
    changed = upgrade_database(args.database)
    print("Missing indexes added." if changed else "All required indexes already exist; no changes made.")


if __name__ == "__main__":
    main()