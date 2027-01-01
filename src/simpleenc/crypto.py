"""Модуль шифрування та дешифрування файлів simpleEnc.

Алгоритм: AES-256-GCM.
Ключ (32 байти) генерується випадково при кожному шифруванні.

Режими:
  * БЕЗ паролю — ключ вшивається у файл відкрито (залишається для сумісності).
  * З паролем — ключ шифрується паролем через PBKDF2 + AES-256-GCM і зберігається
    у файлі у зашифрованому вигляді. Без пароля файл не розшифрувати.

Формат зашифрованого файлу:
  [MAJIC "ENCF"][VER 1 байт][FLAGS 1 байт][ALGO 1 байт]
  [KDF_ITER 4 байти][SOL 32 байти][ENC_KEY до 256 байт]
  потім по черзі шматки:
  [ІНДЕКС 4 байти][NONCE 12 байт][ДОВЖИНА_ШИФРОТЕКСТУ 4 байти][ШИФРОТЕКСТ+ТЕГ]

FLAGS:
  bit 0 = 1 — ключ зашифрований паролем (потрібен пароль для дешифрування)
  bit 0 = 0 — ключ відкритий (старый режим, пароль не потрібен)
"""

import os
import struct
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidTag

MAGIC = b"ENCF"
VERSION = 1

ALGO_AES256_GCM = 1

ALGO_NAMES = {
    ALGO_AES256_GCM: "AES-256-GCM",
}

KEY_SIZE = 32          # 256 біт для AES-256
NONCE_SIZE = 12        # стандарт для GCM
CHUNK_SIZE = 64 * 1024  # 64 KB на шматок
KDF_ITERATIONS = 200_000

FLAG_PASSWORD = 0x01


def derive_key_from_password(password: str, salt: bytes, iterations: int = KDF_ITERATIONS) -> bytes:
    """Отримати 32-байтовий ключ з паролю через PBKDF2-HMAC-SHA256."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    )
    return kdf.derive(password.encode("utf-8"))


def wrap_key(key: bytes, password: str) -> tuple[bytes, bytes, int]:
    """Зашифрувати ключ паролем. Повертає (encrypted_key, salt, iterations)."""
    salt = os.urandom(32)
    iterations = KDF_ITERATIONS
    wrapping_key = derive_key_from_password(password, salt, iterations)
    cipher = AESGCM(wrapping_key)
    nonce = os.urandom(NONCE_SIZE)
    encrypted = cipher.encrypt(nonce, key, None)
    return salt + nonce + encrypted, salt, iterations


def unwrap_key(encrypted_blob: bytes, password: str, iterations: int) -> bytes:
    """Розшифрувати ключ паролем. Викидає ValueError при неправильному паролі."""
    salt = encrypted_blob[:32]
    nonce = encrypted_blob[32:32 + NONCE_SIZE]
    encrypted = encrypted_blob[32 + NONCE_SIZE:]
    wrapping_key = derive_key_from_password(password, salt, iterations)
    cipher = AESGCM(wrapping_key)
    try:
        return cipher.decrypt(nonce, encrypted, None)
    except InvalidTag:
        raise ValueError("Невірний пароль")


def encrypt_file(input_path: str, output_path: str, password: str | None = None,
                 algorithm: int = ALGO_AES256_GCM) -> None:
    """Зашифрувати файл input_path у output_path.

    Якщо password вказано — ключ шифрується паролем перед записом у файл.
    Якщо password is None — ключ записується відкрито (сумісність зі старим форматом).
    """
    key = os.urandom(KEY_SIZE)
    cipher = AESGCM(key)

    flags = 0
    salt_for_header = b""
    iterations_for_header = 0
    key_blob = key  # за замовчуванням відкритий ключ

    if password:
        flags |= FLAG_PASSWORD
        key_blob, salt_for_header, iterations_for_header = wrap_key(key, password)

    with open(input_path, "rb") as fin, open(output_path, "wb") as fout:
        # Заголовок файлу
        fout.write(MAGIC)
        fout.write(struct.pack("B", VERSION))
        fout.write(struct.pack("B", flags))
        fout.write(struct.pack("B", algorithm))
        fout.write(struct.pack("<I", iterations_for_header))
        fout.write(struct.pack("<I", len(salt_for_header)))
        fout.write(salt_for_header)
        fout.write(struct.pack("<I", len(key_blob)))
        fout.write(key_blob)

        chunk_index = 0
        while True:
            plaintext = fin.read(CHUNK_SIZE)
            if not plaintext:
                break
            nonce = os.urandom(NONCE_SIZE)
            encrypted = cipher.encrypt(nonce, plaintext, None)
            fout.write(struct.pack("<I", chunk_index))
            fout.write(nonce)
            fout.write(struct.pack("<I", len(encrypted)))
            fout.write(encrypted)
            chunk_index += 1


def decrypt_file(input_path: str, output_path: str, password: str | None = None) -> str:
    """Дешифрувати файл input_path у output_path.

    Якщо у файлі зашифрований ключ (FLAG_PASSWORD), пароль обов'язковий.
    Повертає назву використаного алгоритму.
    Викидає ValueError, якщо файл пошкоджений або пароль невірний.
    """
    with open(input_path, "rb") as fin:
        magic = fin.read(4)
        if magic != MAGIC:
            raise ValueError("Це не зашифрований файл simpleEnc (поганий формат)")

        version = struct.unpack("B", fin.read(1))[0]
        if version != VERSION:
            raise ValueError(f"Непідтримувана версія формату: {version}")

        flags = struct.unpack("B", fin.read(1))[0]
        algorithm = struct.unpack("B", fin.read(1))[0]
        if algorithm not in ALGO_NAMES:
            raise ValueError(f"Невідомий алгоритм у файлі: {algorithm}")

        iterations = struct.unpack("<I", fin.read(4))[0]
        salt_len = struct.unpack("<I", fin.read(4))[0]
        salt_for_header = fin.read(salt_len) if salt_len else b""

        key_blob_len = struct.unpack("<I", fin.read(4))[0]
        key_blob = fin.read(key_blob_len)
        if len(key_blob) != key_blob_len:
            raise ValueError("Пошкоджений заголовок файлу: ключ не знайдено")

        requires_password = bool(flags & FLAG_PASSWORD)

        if requires_password:
            if not password:
                raise ValueError("Файл зашифровано з паролем — введіть пароль для дешифрування")
            key = unwrap_key(key_blob, password, iterations)
        else:
            # Старий режим: ключ відкритий
            if len(key_blob) != KEY_SIZE:
                raise ValueError("Пошкоджений ключ у файлі")
            key = key_blob

        cipher = AESGCM(key)
        algo_name = ALGO_NAMES[algorithm]

        with open(output_path, "wb") as fout:
            while True:
                idx_data = fin.read(4)
                if not idx_data or len(idx_data) < 4:
                    break  # кінець файлу

                _chunk_index = struct.unpack("<I", idx_data)[0]
                nonce = fin.read(NONCE_SIZE)
                if len(nonce) < NONCE_SIZE:
                    raise ValueError("Пошкоджений файл: відсутній nonce")

                ct_len_data = fin.read(4)
                if len(ct_len_data) < 4:
                    raise ValueError("Пошкоджений файл: відсутня довжина шифротексту")
                ct_len = struct.unpack("<I", ct_len_data)[0]

                encrypted = fin.read(ct_len)
                if len(encrypted) < ct_len:
                    raise ValueError("Пошкоджений файл: обрізано шифротекст")

                try:
                    plaintext = cipher.decrypt(nonce, encrypted, None)
                except InvalidTag:
                    raise ValueError("Невірний пароль або пошкоджений файл")
                fout.write(plaintext)

        return algo_name