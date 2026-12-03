"""Resources owned exclusively by one model-vault browser-test server."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def browser_test_resources():
    """Yield a fresh DB/vault root and remove only that root on context exit."""
    with TemporaryDirectory(prefix="dlcv-vault-browser-") as directory:
        root = Path(directory)
        vault = root / "vault"
        vault.mkdir()
        yield {
            "root": root,
            "database": root / "fixture.sqlite",
            "vault": vault,
        }
