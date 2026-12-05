from __future__ import annotations

import base64
import hashlib
import os

from cryptography.fernet import Fernet, InvalidToken

from app.errors import AppError


DEFAULT_SECRET = "dev-checkup-secret-change-me"


def _fernet() -> Fernet:
    secret = os.environ.get("CHECKUP_SECRET_KEY", DEFAULT_SECRET)
    key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode("utf-8")).digest())
    return Fernet(key)


def encrypt_secret(value: str) -> str:
    return _fernet().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_secret(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError) as exc:
        raise AppError(
            422,
            "CREDENTIAL_DECRYPT_FAILED",
            "连接凭据无法解密，请检查 CHECKUP_SECRET_KEY 是否与保存时一致",
        ) from exc


def has_custom_secret() -> bool:
    return bool(os.environ.get("CHECKUP_SECRET_KEY"))
