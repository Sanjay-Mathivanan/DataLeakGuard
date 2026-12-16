"""Versioned provenance serialization and fail-closed Ed25519 signing.

The file provider is for explicitly configured local development only. Production
deployments should implement this narrow interface with their KMS/secret manager.
"""
import base64
import hashlib
import json
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from app.core.config import settings

CANONICALIZATION_VERSION = "dlcv-canonical-json-v1"


def canonical_bytes(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError):
        raise ValueError("Evidence contains unsupported or non-finite values") from None


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


class SigningUnavailable(RuntimeError):
    pass


class Ed25519FileProvider:
    """Explicit local key-file provider; no key generation or fallback."""

    def __init__(self):
        if settings.PROVENANCE_SIGNING_PROVIDER != "local_file":
            raise SigningUnavailable("Provenance signing provider is not configured")
        if not settings.PROVENANCE_SIGNING_KEY_ID or not settings.PROVENANCE_SIGNING_KEY_PATH:
            raise SigningUnavailable("Provenance signing key is not configured")
        try:
            with open(settings.PROVENANCE_SIGNING_KEY_PATH, "rb") as stream:
                key_bytes = stream.read(16385)
            if len(key_bytes) > 16384:
                raise ValueError()
            self.private_key = serialization.load_pem_private_key(key_bytes, password=None)
            if not isinstance(self.private_key, Ed25519PrivateKey):
                raise ValueError()
        except Exception:
            raise SigningUnavailable("Configured provenance signing key is unavailable or invalid") from None
        self.key_id = settings.PROVENANCE_SIGNING_KEY_ID

    def sign(self, payload: bytes) -> bytes:
        return self.private_key.sign(payload)

    def current_public_key(self) -> Ed25519PublicKey:
        return self.private_key.public_key()


def provider():
    return Ed25519FileProvider()


def trusted_public_key(key_id: str) -> Ed25519PublicKey:
    try:
        registry = json.loads(settings.PROVENANCE_TRUSTED_PUBLIC_KEYS)
        if not isinstance(registry, dict):
            raise ValueError()
        encoded = registry.get(key_id)
        if encoded:
            raw = base64.b64decode(encoded, validate=True)
            return Ed25519PublicKey.from_public_bytes(raw)
        active = Ed25519FileProvider()
        if active.key_id == key_id:
            return active.current_public_key()
    except Exception:
        pass
    raise SigningUnavailable("Signing key is unknown or not trusted")


def verify_signature(key_id: str, payload: bytes, signature: str) -> bool:
    try:
        trusted_public_key(key_id).verify(base64.b64decode(signature, validate=True), payload)
        return True
    except InvalidSignature:
        return False
    except Exception:
        return False
