"""Обгортка над crypto.py для шифрування файлів у VPN-тунелі.

Використовує тимчасові файли, тому що encrypt_file/decrypt_file з crypto.py
працюють зі шляхами до файлів, а не з байтами в пам'яті.
"""

import os
import tempfile

from crypto import (
    encrypt_file,
    decrypt_file,
    ALGO_AES256_GCM,
    KDF_ITERATIONS,
)


def encrypt_to_bytes(input_path: str, password: str | None = None,
                     iterations: int = KDF_ITERATIONS) -> bytes:
    """Зашифрувати файл у байти (через тимчасовий .enc файл)."""
    tmp_dir = tempfile.gettempdir()
    tmp_enc = os.path.join(tmp_dir, f"vpn_tunnel_enc_{os.getpid()}.tmp")
    try:
        encrypt_file(
            input_path,
            tmp_enc,
            password=password,
            algorithm=ALGO_AES256_GCM,
            iterations=iterations,
        )
        with open(tmp_enc, "rb") as f:
            data = f.read()
        return data
    finally:
        if os.path.exists(tmp_enc):
            try:
                os.remove(tmp_enc)
            except OSError:
                pass


def decrypt_from_bytes(data: bytes, output_path: str, password: str | None = None,
                       iterations: int = KDF_ITERATIONS) -> None:
    """Розшифрувати байти у файл (через тимчасовий .enc файл)."""
    tmp_dir = tempfile.gettempdir()
    tmp_enc = os.path.join(tmp_dir, f"vpn_tunnel_dec_{os.getpid()}.tmp")
    try:
        with open(tmp_enc, "wb") as f:
            f.write(data)
        decrypt_file(tmp_enc, output_path, password=password)
    finally:
        if os.path.exists(tmp_enc):
            try:
                os.remove(tmp_enc)
            except OSError:
                pass
