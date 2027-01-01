"""Протокол зашифрованого тунела simpleEnc VPN.

Формат пакету одного файлу у потоці:
    [MAGIC "VPNF"][VER 1 байт][FLAGS 1 байт]
    [SIZE 8 байт][CHECKSUM 32 байти][NAME_LEN 2 байти][ІМ'Я ...][ДАНІ ...]

FLAGS:
  bit 0 = 1 — дані зашифровані паролем (simpleEnc)
  bit 0 = 0 — дані без паролю (ключ у файлі)

Після кожного файлу очікується ACK (0x06) або NAK (0x15) від другої сторони.
"""

import struct
import hashlib

MAGIC = b"VPNF"
VERSION = 1

FLAG_ENCRYPTED = 0x01
FLAG_NO_PASSWORD = 0x02

ACK = 0x06
NAK = 0x15

# Фіксована частина заголовка перед ім'ям:
# 4 MAGIC + 1 VER + 1 FLAGS + 8 SIZE + 32 CHECKSUM = 46 байт
HEADER_FIXED_SIZE = 46


def make_packet(flags: int, name: bytes, data: bytes, checksum: bytes) -> bytes:
    """Зберегти весь пакет файлу: заголовок + ім'я + дані."""
    name_len = len(name)
    header = struct.pack(">4sBB", MAGIC, VERSION, flags)          # 6 байт
    header += struct.pack("<Q", len(data))                         # 8 байт SIZE
    header += checksum                                             # 32 байти CHECKSUM
    header += struct.pack(">H", name_len)                          # 2 байти NAME_LEN
    return header + name + data


def parse_header(buf: bytes):
    """Розпарсити заголовок з буфера.

    Повертає (flags, name, data_size, checksum, consumed_bytes) або None,
    якщо даних ще недостатньо.
    """
    if len(buf) < HEADER_FIXED_SIZE + 2:  # +2 для NAME_LEN
        return None

    magic, version, flags = struct.unpack(">4sBB", buf[:6])
    if magic != MAGIC:
        raise ValueError("Поганий MAGIC у пакеті")
    if version != VERSION:
        raise ValueError(f"Непідтримувана версія протоколу: {version}")

    data_size = struct.unpack("<Q", buf[6:14])[0]
    checksum = buf[14:46]
    name_len = struct.unpack(">H", buf[46:48])[0]

    total_header = 48 + name_len
    if len(buf) < total_header:
        return None

    name = buf[48:total_header]
    consumed = total_header
    return flags, name, data_size, checksum, consumed


def compute_checksum(data: bytes) -> bytes:
    """Обчислити SHA-256 контрольну суму даних."""
    return hashlib.sha256(data).digest()


def verify_checksum(data: bytes, expected: bytes) -> bool:
    """Перевірити контрольну суму даних."""
    return hashlib.sha256(data).digest() == expected
