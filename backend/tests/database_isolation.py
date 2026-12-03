"""Fail-closed database configuration shared by the pytest bootstrap and tests."""

from sqlalchemy.engine import make_url


def require_disposable_test_database_url(value: str | None) -> str:
    """Accept only an explicitly configured in-memory SQLite test database."""
    if not value:
        raise RuntimeError(
            "Tests require DLCV_TEST_DATABASE_URL explicitly set to "
            "'sqlite:///:memory:'; refusing the application database default."
        )

    try:
        url = make_url(value)
    except Exception:
        raise RuntimeError("DLCV_TEST_DATABASE_URL is not a valid database URL.") from None

    if url.drivername not in {"sqlite", "sqlite+pysqlite"} or url.database not in {
        None,
        "",
        ":memory:",
    }:
        raise RuntimeError(
            "Tests require an in-memory SQLite database; file-backed databases "
            "are not permitted for the application-level test engine."
        )
    return value
