#!/usr/bin/env python
"""
Management command to periodically verify all model artifacts.

This script can be run via cron or a scheduled task to verify the integrity
of all stored model artifacts by recomputing their SHA-256 hashes and
comparing against the stored values.

Usage:
    python -m scripts.verify_model_artifacts [--dry-run] [--fix]

Options:
    --dry-run    Only report issues, don't update database
    --fix        Mark corrupted artifacts as failed (requires --dry-run to be false)

Returns:
    Exit code 0: All artifacts verified successfully
    Exit code 1: One or more artifacts failed verification
    Exit code 2: Database or configuration error
"""

import sys
import argparse
from datetime import datetime, timezone
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.session import SessionLocal
from app.db import models
from app.utils.artifact_storage import get_model_path
import hashlib


def _record_verification(
    artifact: models.ModelArtifact,
    *,
    status: str,
    checked_at: str,
    issue: str | None = None,
    actual_sha256: str | None = None,
) -> None:
    """Replace verification metadata without assuming its legacy JSON shape."""
    metadata = (
        dict(artifact.metadata_json)
        if isinstance(artifact.metadata_json, dict)
        else {}
    )
    metadata["verification_status"] = status
    metadata["last_verified_at"] = checked_at
    if issue is None:
        metadata.pop("verification_issue", None)
    else:
        metadata["verification_issue"] = issue
    if actual_sha256 is None:
        metadata.pop("actual_sha256", None)
    else:
        metadata["actual_sha256"] = actual_sha256
    artifact.metadata_json = metadata


def verify_model_artifacts(db, dry_run: bool = True, fix: bool = False) -> tuple[int, int, list]:
    """
    Verify all model artifacts in the database.

    Returns:
        (verified_count, failed_count, issues_list)
    """
    artifacts = db.query(models.ModelArtifact).all()
    verified = 0
    failed = 0
    issues = []

    for artifact in artifacts:
        checked_at = datetime.now(timezone.utc).isoformat()
        try:
            path = get_model_path(artifact.storage_filename)
            if not path.exists():
                issues.append({
                    "artifact_id": artifact.id,
                    "name": artifact.name,
                    "issue": "file_not_found",
                    "details": f"Storage file not found: {artifact.storage_filename}"
                })
                failed += 1
                if not dry_run and fix:
                    _record_verification(
                        artifact,
                        status="failed",
                        checked_at=checked_at,
                        issue="file_not_found",
                    )
                    db.add(artifact)
                continue

            actual_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual_sha256 != artifact.sha256:
                issues.append({
                    "artifact_id": artifact.id,
                    "name": artifact.name,
                    "issue": "hash_mismatch",
                    "details": f"Expected {artifact.sha256}, got {actual_sha256}"
                })
                failed += 1
                if not dry_run and fix:
                    _record_verification(
                        artifact,
                        status="failed",
                        checked_at=checked_at,
                        issue="hash_mismatch",
                        actual_sha256=actual_sha256,
                    )
                    db.add(artifact)
            else:
                verified += 1
                if not dry_run:
                    _record_verification(
                        artifact,
                        status="verified",
                        checked_at=checked_at,
                    )
                    db.add(artifact)

        except Exception as e:
            issues.append({
                "artifact_id": artifact.id,
                "name": artifact.name,
                "issue": "error",
                "details": str(e)
            })
            failed += 1
            if not dry_run and fix:
                _record_verification(
                    artifact,
                    status="failed",
                    checked_at=checked_at,
                    issue="verification_error",
                )
                db.add(artifact)

    if not dry_run:
        db.commit()

    return verified, failed, issues


def main():
    parser = argparse.ArgumentParser(description="Verify model artifact integrity")
    parser.add_argument("--dry-run", action="store_true", default=True,
                        help="Only report issues, don't update database (default)")
    parser.add_argument("--fix", action="store_true", default=False,
                        help="Mark corrupted artifacts as failed in database")
    parser.add_argument("--no-dry-run", action="store_false", dest="dry_run",
                        help="Actually update database with verification results")
    args = parser.parse_args()

    if args.fix and args.dry_run:
        print("Error: --fix requires --no-dry-run", file=sys.stderr)
        return 2

    db = SessionLocal()
    try:
        verified, failed, issues = verify_model_artifacts(
            db, dry_run=args.dry_run, fix=args.fix
        )

        print(f"Model Artifact Verification Report")
        print(f"==================================")
        print(f"Total artifacts: {verified + failed}")
        print(f"Verified: {verified}")
        print(f"Failed: {failed}")

        if issues:
            print(f"\nIssues found:")
            for issue in issues:
                print(f"  - {issue['artifact_id']} ({issue['name']}): {issue['issue']} - {issue['details']}")

        if failed > 0:
            print(f"\nWARNING: {failed} artifact(s) failed verification!")
            return 1
        else:
            print(f"\nAll artifacts verified successfully.")
            return 0

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
