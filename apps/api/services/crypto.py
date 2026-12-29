"""Encrypt-at-rest helpers for AI provider keys and email credentials.

The master key never lives in the database: it's read from APLAI_MASTER_KEY
if set, otherwise auto-generated on first use and written to a local file
(.aplai/secret.key, gitignored) so a fresh clone of the DB alone can't
decrypt anything.
"""

import stat

from cryptography.fernet import Fernet

from apps.api.config import get_settings

_fernet: Fernet | None = None


def _load_or_create_master_key() -> bytes:
    settings = get_settings()
    if settings.master_key:
        return settings.master_key.encode()

    key_path = settings.master_key_path
    if key_path.exists():
        return key_path.read_bytes()

    key_path.parent.mkdir(parents=True, exist_ok=True)
    key = Fernet.generate_key()
    key_path.write_bytes(key)
    try:
        key_path.chmod(stat.S_IRUSR | stat.S_IWUSR)  # 0o600, best-effort on Windows
    except OSError:
        pass
    return key


def get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        _fernet = Fernet(_load_or_create_master_key())
    return _fernet


def encrypt(plaintext: str) -> str:
    return get_fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    return get_fernet().decrypt(ciphertext.encode()).decode()
