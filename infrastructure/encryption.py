import os
import base64
from cryptography.fernet import Fernet


def _get_or_create_key() -> bytes:
    """
    Load the encryption key from the environment or from a local key file.

    The key file lives outside the data directory so it's not accidentally
    included in exports. In production you'd use a secrets manager instead.
    """
    key_path = os.getenv("ENCRYPTION_KEY_PATH", "./data/.secret.key")

    env_key = os.getenv("ENCRYPTION_KEY")
    if env_key:
        return base64.urlsafe_b64decode(env_key.encode())

    if os.path.exists(key_path):
        with open(key_path, "rb") as f:
            return f.read()

    # First run: generate and persist a new key
    key = Fernet.generate_key()
    os.makedirs(os.path.dirname(key_path), exist_ok=True)
    with open(key_path, "wb") as f:
        f.write(key)
    return key


_fernet = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        _fernet = Fernet(_get_or_create_key())
    return _fernet


def encrypt(plaintext: str) -> str:
    """Encrypt a string and return a base64-encoded ciphertext string."""
    token = _get_fernet().encrypt(plaintext.encode("utf-8"))
    return token.decode("utf-8")


def decrypt(ciphertext: str) -> str:
    """Decrypt a base64-encoded ciphertext string and return plaintext."""
    plaintext = _get_fernet().decrypt(ciphertext.encode("utf-8"))
    return plaintext.decode("utf-8")
