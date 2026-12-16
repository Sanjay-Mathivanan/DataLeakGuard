import pytest

from app.utils import file_storage


def test_original_artifact_resolution_rejects_traversal_and_absolute_paths(
    tmp_path, monkeypatch
):
    root = tmp_path / "original"
    root.mkdir()
    monkeypatch.setattr(file_storage, "ORIGINAL_DIR", root)

    outside = tmp_path / "outside.csv"
    outside.write_text("synthetic,canary\n", encoding="utf-8")

    with pytest.raises(ValueError, match="outside the permitted storage root"):
        file_storage.get_file_path("../outside.csv")
    with pytest.raises(ValueError, match="outside the permitted storage root"):
        file_storage.get_file_path(str(outside))


def test_original_artifact_resolution_rejects_sibling_prefix_collision(
    tmp_path, monkeypatch
):
    root = tmp_path / "store"
    sibling = tmp_path / "store-backup"
    root.mkdir()
    sibling.mkdir()
    (sibling / "private.csv").write_text("synthetic\n", encoding="utf-8")
    monkeypatch.setattr(file_storage, "ORIGINAL_DIR", root)

    with pytest.raises(ValueError, match="outside the permitted storage root"):
        file_storage.get_file_path("../store-backup/private.csv")


def test_original_artifact_resolution_rejects_symlink_escape(tmp_path, monkeypatch):
    root = tmp_path / "original"
    root.mkdir()
    outside = tmp_path / "outside.csv"
    outside.write_text("synthetic,canary\n", encoding="utf-8")
    link = root / "linked.csv"
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Symlink creation is unavailable in this environment: {exc}")
    monkeypatch.setattr(file_storage, "ORIGINAL_DIR", root)

    with pytest.raises(ValueError, match="outside the permitted storage root"):
        file_storage.get_file_path("linked.csv")


def test_original_artifact_resolution_allows_registered_child(tmp_path, monkeypatch):
    root = tmp_path / "original"
    root.mkdir()
    original = root / "registered.csv"
    original.write_text("synthetic\n", encoding="utf-8")
    monkeypatch.setattr(file_storage, "ORIGINAL_DIR", root)

    assert file_storage.get_file_path("registered.csv") == original.resolve()
