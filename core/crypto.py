from __future__ import annotations

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


DEFAULT_DATA_DIR = Path(
    os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local"
) / "HoudiniLock"
DEFAULT_KEY_PATH = DEFAULT_DATA_DIR / "vault.key.bin"
NONCE_SIZE = 12  # Recommended 96-bit nonce length for AES-GCM
KEY_SIZE = 32    # 256-bit key for AES-256-GCM


class _DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_byte)),
    ]


def _dpapi_protect(plain_bytes: bytes) -> bytes:
    """Protect raw bytes with Windows DPAPI for the current Windows user."""
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32

    in_buffer = (ctypes.c_byte * len(plain_bytes))(*plain_bytes)
    in_blob = _DATA_BLOB(len(plain_bytes), in_buffer)
    out_blob = _DATA_BLOB()

    if not crypt32.CryptProtectData(
        ctypes.byref(in_blob),
        "HoudiniLockAESKey",
        None,
        None,
        None,
        0,
        ctypes.byref(out_blob),
    ):
        raise OSError("Windows DPAPI failed to wrap the encryption key.")

    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        kernel32.LocalFree(out_blob.pbData)


def _dpapi_unprotect(wrapped_bytes: bytes) -> bytes:
    """Unwrap Windows DPAPI-protected bytes back into raw key bytes."""
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32

    in_buffer = (ctypes.c_byte * len(wrapped_bytes))(*wrapped_bytes)
    in_blob = _DATA_BLOB(len(wrapped_bytes), in_buffer)
    out_blob = _DATA_BLOB()

    if not crypt32.CryptUnprotectData(
        ctypes.byref(in_blob),
        None,
        None,
        None,
        None,
        0,
        ctypes.byref(out_blob),
    ):
        raise OSError("Windows DPAPI failed to unwrap the encryption key.")

    try:
        return ctypes.string_at(out_blob.pbData, out_blob.cbData)
    finally:
        kernel32.LocalFree(out_blob.pbData)

class VaultCrypto:
    """Manages key wrapping and AES-GCM encryption/decryption for vault secrets."""

    def __init__(self, key_path: str | Path = DEFAULT_KEY_PATH) -> None:
        self.key_path = Path(key_path)
        self._aesgcm: AESGCM | None = None

    @property
    def is_unlocked(self) -> bool:
        return self._aesgcm is not None

    def load_or_create_key(self) -> bytes:
        """Load and unwrap the vault key, or generate and wrap a new one."""
        self.key_path.parent.mkdir(parents=True, exist_ok=True)

        if self.key_path.exists():
            key = _dpapi_unprotect(self.key_path.read_bytes())
            if len(key) != KEY_SIZE:
                raise ValueError("Unwrapped vault key has an invalid length.")
            return key

        key = secrets.token_bytes(KEY_SIZE)
        wrapped = _dpapi_protect(key)
        self.key_path.write_bytes(wrapped)
        return key

    def unlock(self) -> None:
        """Load the key into memory so encrypt/decrypt can run."""
        key = self.load_or_create_key()
        self._aesgcm = AESGCM(key)

    def lock(self) -> None:
        """Clear the active cipher reference when the vault is locked."""
        self._aesgcm = None

    def _require_cipher(self) -> AESGCM:
        if self._aesgcm is None:
            raise RuntimeError("Vault crypto is locked. Call unlock() first.")
        return self._aesgcm

    def encrypt(self, plaintext: str) -> bytes:
        """Encrypt a string with AES-GCM and return nonce + ciphertext + tag."""
        if not plaintext:
            raise ValueError("Cannot encrypt an empty password.")
        cipher = self._require_cipher()
        nonce = secrets.token_bytes(NONCE_SIZE)
        ciphertext = cipher.encrypt(nonce, plaintext.encode("utf-8"), None)
        return nonce + ciphertext

    def decrypt(self, payload: bytes) -> str:
        """Decrypt a nonce + ciphertext + tag payload back into a string."""
        cipher = self._require_cipher()
        raw = bytes(payload)
        if len(raw) <= NONCE_SIZE:
            raise ValueError("Encrypted payload is too short or corrupted.")

        nonce = raw[:NONCE_SIZE]
        ciphertext = raw[NONCE_SIZE:]
        try:
            plain_bytes = cipher.decrypt(nonce, ciphertext, None)
            return plain_bytes.decode("utf-8")
        except InvalidTag as exc:
            raise ValueError("Decryption failed: data may be corrupted or tampered with.") from exc