import os
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.db import session
from app.core.config import Settings
from tests.database_isolation import require_disposable_test_database_url


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_application_database_url_is_required_and_actionable(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(
        ValidationError, match="DATABASE_URL must be explicitly configured"
    ):
        Settings(_env_file=None)


def test_application_database_url_rejects_blank_value():
    with pytest.raises(
        ValidationError, match="DATABASE_URL must be explicitly configured"
    ):
        Settings(_env_file=None, DATABASE_URL="  ")


def test_explicit_application_database_url_is_accepted_without_opening_it():
    settings = Settings(
        _env_file=None,
        DATABASE_URL="sqlite:///./dataleakguard_dev.sqlite",
    )
    assert settings.DATABASE_URL == "sqlite:///./dataleakguard_dev.sqlite"


def test_missing_disposable_database_configuration_fails_closed():
    with pytest.raises(RuntimeError, match="DLCV_TEST_DATABASE_URL"):
        require_disposable_test_database_url(None)


@pytest.mark.parametrize(
    "database_url",
    [
        "sqlite:///./test.db",
        "sqlite:///backend/test.db",
        "sqlite:///C:/Users/sanja/my_project/dataleakguard-cv/backend/test.db",
        "postgresql://localhost/project",
    ],
)
def test_file_backed_or_non_sqlite_test_database_is_rejected(database_url):
    with pytest.raises(RuntimeError):
        require_disposable_test_database_url(database_url)


def test_test_application_engine_cannot_resolve_to_project_database():
    assert os.environ["DLCV_TEST_DATABASE_URL"] == "sqlite:///:memory:"
    assert session.engine.url.drivername == "sqlite"
    assert session.engine.url.database in {None, "", ":memory:"}
    assert (PROJECT_ROOT / "backend" / "test.db").resolve() != Path(
        str(session.engine.url.database)
    )


def test_api_database_fixture_uses_only_its_owned_tmp_path(test_db, tmp_path):
    factory = session.TestingSessionLocal
    engine = factory.kw["bind"]
    actual = Path(engine.url.database).resolve()
    assert actual.is_relative_to(tmp_path.resolve())
    assert actual != (PROJECT_ROOT / "backend" / "test.db").resolve()
    assert session.SessionLocal is factory


def test_unoverridden_database_dependency_still_uses_disposable_fixture(test_db, tmp_path):
    dependency = session.get_db()
    db = next(dependency)
    try:
        actual = Path(db.get_bind().url.database).resolve()
        assert actual.is_relative_to(tmp_path.resolve())
        assert actual != (PROJECT_ROOT / "backend" / "test.db").resolve()
    finally:
        dependency.close()


def test_browser_database_and_vault_are_private_and_cleanup_is_scoped():
    e2e = PROJECT_ROOT / "e2e"
    sys.path.insert(0, str(e2e))
    try:
        from isolation_resources import browser_test_resources

        outside = PROJECT_ROOT / "backend" / "test.db"
        outside_before = outside.stat()
        with browser_test_resources() as resources:
            root = resources["root"].resolve()
            database = resources["database"].resolve()
            vault = resources["vault"].resolve()
            assert root == database.parent == vault.parent
            assert database.is_relative_to(Path(os.environ["TEMP"]).resolve())
            assert vault.is_dir()
            owned_probe = root / "owned-probe"
            owned_probe.write_text("test-owned", encoding="utf-8")
        assert not root.exists()
        assert outside.exists()
        assert outside.stat().st_size == outside_before.st_size
        assert outside.stat().st_mtime_ns == outside_before.st_mtime_ns
    finally:
        sys.path.remove(str(e2e))


def test_browser_server_binds_database_before_app_import():
    source = (PROJECT_ROOT / "e2e" / "model-vault-server.py").read_text(
        encoding="utf-8"
    )
    assert source.index("os.environ.update(") < source.index(
        "from app.db.session import engine"
    )
    assert "browser_test_resources()" in source
    assert "resources['database'].as_posix()" in source
    assert "artifact_storage.MODEL_DIR = resources[\"vault\"]" in source
