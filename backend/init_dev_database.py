"""Safely initialize the dedicated local development SQLite database.

Run from any directory with:
    python init_dev_database.py --database C:/.../backend/dataleakguard_dev.sqlite

The command intentionally accepts only this repository's designated development
database. It never drops objects, runs historical migrations, or selects a DB
from .env / process settings.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from sqlalchemy import create_engine, event, func, inspect, select
from sqlalchemy.engine import Engine, URL

from app.db.base import Base
# Import every current ORM declaration before examining or creating metadata.
from app.db import leakage_models as _leakage_models  # noqa: F401
from app.db import models as _models  # noqa: F401


DEVELOPMENT_DATABASE = Path(__file__).resolve().parent / "dataleakguard_dev.sqlite"
PROTECTED_DATABASE = Path(__file__).resolve().parent / "test.db"


def resolve_designated_database(value: str) -> Path:
    """Reject relative, ambiguous, protected, or unrelated SQLite destinations."""
    requested = Path(value).expanduser()
    if not requested.is_absolute():
        raise ValueError("--database must be an explicit absolute path.")
    if requested.is_symlink() or DEVELOPMENT_DATABASE.is_symlink():
        raise ValueError("Refusing a symbolic-link database target.")
    resolved = requested.resolve(strict=False)
    expected = DEVELOPMENT_DATABASE.resolve(strict=False)
    protected = PROTECTED_DATABASE.resolve(strict=False)
    normalized = lambda path: os.path.normcase(str(path))
    if normalized(resolved) == normalized(protected):
        raise ValueError("Refusing to access the protected historical database.")
    if normalized(resolved) != normalized(expected):
        raise ValueError(
            f"Refusing database path outside the designated development target: {expected}"
        )
    return expected


def _expected_foreign_keys(table) -> set[tuple[tuple[str, ...], str, tuple[str, ...]]]:
    return {
        (
            tuple(element.parent.name for element in constraint.elements),
            constraint.elements[0].column.table.name,
            tuple(element.column.name for element in constraint.elements),
        )
        for constraint in table.foreign_key_constraints
    }


def validate_schema(engine: Engine) -> dict[str, int]:
    """Validate registered ORM columns, keys, uniqueness and indexes."""
    inspector = inspect(engine)
    actual_tables = set(inspector.get_table_names())
    expected_tables = set(Base.metadata.tables)
    missing_tables = sorted(expected_tables - actual_tables)
    if missing_tables:
        raise RuntimeError(f"Development database is missing ORM tables: {missing_tables}")

    for table in Base.metadata.sorted_tables:
        actual_columns = {column["name"]: column for column in inspector.get_columns(table.name)}
        missing_columns = sorted(set(table.columns.keys()) - set(actual_columns))
        if missing_columns:
            raise RuntimeError(f"{table.name} is missing ORM columns: {missing_columns}")

        expected_primary_key = set(table.primary_key.columns.keys())
        actual_primary_key = set(inspector.get_pk_constraint(table.name).get("constrained_columns") or [])
        if expected_primary_key != actual_primary_key:
            raise RuntimeError(f"{table.name} primary key does not match the registered ORM model.")

        expected_foreign_keys = _expected_foreign_keys(table)
        actual_foreign_keys = {
            (
                tuple(foreign_key.get("constrained_columns") or []),
                foreign_key.get("referred_table", ""),
                tuple(foreign_key.get("referred_columns") or []),
            )
            for foreign_key in inspector.get_foreign_keys(table.name)
        }
        if not expected_foreign_keys.issubset(actual_foreign_keys):
            raise RuntimeError(f"{table.name} is missing one or more ORM foreign keys.")

        expected_indexes = {
            (index.name, bool(index.unique), tuple(column.name for column in index.columns))
            for index in table.indexes
        }
        actual_indexes = {
            (
                index.get("name"),
                bool(index.get("unique")),
                tuple(index.get("column_names") or []),
            )
            for index in inspector.get_indexes(table.name)
        }
        if not expected_indexes.issubset(actual_indexes):
            raise RuntimeError(f"{table.name} is missing one or more ORM indexes.")

        expected_unique_constraints = {
            tuple(column.name for column in constraint.columns)
            for constraint in table.constraints
            if constraint.__class__.__name__ == "UniqueConstraint"
        }
        actual_unique_constraints = {
            tuple(constraint.get("column_names") or [])
            for constraint in inspector.get_unique_constraints(table.name)
        }
        actual_unique_constraints.update(
            columns for _, unique, columns in actual_indexes if unique
        )
        if not expected_unique_constraints.issubset(actual_unique_constraints):
            raise RuntimeError(f"{table.name} is missing one or more ORM unique constraints.")

    counts: dict[str, int] = {}
    with engine.connect() as connection:
        foreign_key_violations = connection.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
        if foreign_key_violations:
            raise RuntimeError("Development database contains foreign-key violations.")
        for table in Base.metadata.sorted_tables:
            counts[table.name] = int(
                connection.execute(select(func.count()).select_from(table)).scalar_one()
            )

    return counts


def initialize_database(database_path: Path) -> dict[str, int]:
    if database_path.exists() and not database_path.is_file():
        raise ValueError("The designated database path exists but is not a regular file.")

    existed = database_path.exists() and database_path.stat().st_size > 0
    engine = create_engine(
        URL.create("sqlite+pysqlite", database=str(database_path)),
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()

    try:
        if existed:
            inspector = inspect(engine)
            existing_tables = set(inspector.get_table_names())
            unexpected_tables = sorted(existing_tables - set(Base.metadata.tables))
            if unexpected_tables:
                raise RuntimeError(
                    f"Refusing to initialize a target containing unrelated tables: {unexpected_tables}"
                )

            with engine.connect() as connection:
                populated = any(
                    bool(connection.execute(
                        select(func.count()).select_from(Base.metadata.tables[table_name])
                    ).scalar_one())
                    for table_name in sorted(existing_tables & set(Base.metadata.tables))
                )
            if populated and existing_tables != set(Base.metadata.tables):
                raise RuntimeError(
                    "The target contains records but does not have the complete current ORM schema; "
                    "no changes were made."
                )
            if existing_tables == set(Base.metadata.tables):
                counts = validate_schema(engine)
                return counts

        Base.metadata.create_all(bind=engine)
        return validate_schema(engine)
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database",
        required=True,
        help="Absolute path to backend/dataleakguard_dev.sqlite; no other target is accepted.",
    )
    args = parser.parse_args()
    target = resolve_designated_database(args.database)
    counts = initialize_database(target)
    print(f"Development database schema verified: {target}")
    print(f"Verified {len(counts)} ORM tables; existing record counts: {sum(counts.values())}")


if __name__ == "__main__":
    main()
