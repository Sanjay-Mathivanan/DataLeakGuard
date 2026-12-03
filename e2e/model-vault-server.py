"""Disposable loopback server for model-vault-browser.mjs; never opens the project DB."""
import os
import socket
import sys
from pathlib import Path

from isolation_resources import browser_test_resources


def main():
    build = Path(sys.argv[1]).resolve(strict=True)
    backend = Path(__file__).resolve().parents[1] / "backend"
    sys.path[:0] = [str(backend), str(backend / "tests")]

    import uvicorn
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles

    with browser_test_resources() as resources:
        root = resources["root"]
        os.environ.update(
            DATABASE_URL=f"sqlite:///{resources['database'].as_posix()}",
            AUTH_COOKIE_SECURE="false",
            AUTH_RATE_LIMIT_STORAGE_URI="memory://",
        )

        # Import application settings/session only after binding the isolated DB.
        from app.core.config import settings
        from app.db.base import Base
        from app.db.session import engine
        from app.main import app
        from app.utils import artifact_storage
        from test_model_worker import example

        artifact_storage.MODEL_DIR = resources["vault"]
        Base.metadata.create_all(engine)
        for fmt, suffix in [
            ("ONNX", "onnx"),
            ("PyTorch", "pth"),
            ("TorchScript", "torchscript"),
        ]:
            content = example(fmt)[0]
            (root / f"fixture.{suffix}").write_bytes(content)
            if fmt == "PyTorch":
                (root / "fixture.pt").write_bytes(content)

        app.mount("/assets", StaticFiles(directory=build / "assets"))

        @app.get("/{route:path}")
        def spa(route: str):
            return FileResponse(build / "index.html")

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
            origin = f"http://127.0.0.1:{port}"
            settings.BACKEND_CORS_ORIGINS = [origin]
            print(f"READY\t{origin}\t{root}", flush=True)
            uvicorn.Server(uvicorn.Config(app, log_level="warning")).run(
                sockets=[sock]
            )


if __name__ == "__main__":
    main()
