"""Командний рядок simpleEnc — шифрування та дешифрування файлів.

Використання:
    python cli.py encrypt <input> [--output <output>] [--password <pwd>] [--iterations N] [--shred]
    python cli.py decrypt <input> [--output <output>] [--password <pwd>]
    python cli.py info <input>
"""

import argparse
import os
import sys

from crypto import (
    encrypt_file,
    decrypt_file,
    get_orig_name,
    ALGO_AES256_GCM,
    KDF_ITERATIONS,
    ALGO_NAMES,
    FLAG_PASSWORD,
    FLAG_HAS_ORIG_NAME,
    FLAG_ENCRYPTED_ORIG_NAME,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="simpleEnc",
        description="Шифрування та дешифрування файлів AES-256-GCM",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # encrypt
    p_enc = sub.add_parser("encrypt", help="Зашифрувати файл")
    p_enc.add_argument("input", help="Вихідний файл для шифрування")
    p_enc.add_argument("--output", "-o", help="Вихідний файл (за замовчуванням input + .enc)")
    p_enc.add_argument("--password", "-p", default=None, help="Пароль (опціонально)")
    p_enc.add_argument("--iterations", "-i", type=int, default=KDF_ITERATIONS,
                       help=f"Кількість ітерацій PBKDF2 (за замовчуванням {KDF_ITERATIONS})")
    p_enc.add_argument("--shred", action="store_true",
                       help="Безповоротно видалити оригінальний файл після шифрування")

    # decrypt
    p_dec = sub.add_parser("decrypt", help="Розшифрувати файл")
    p_dec.add_argument("input", help="Зашифрований файл")
    p_dec.add_argument("--output", "-o", help="Вихідний файл (за замовчуванням оригінальне ім'я + _decrypted)")
    p_dec.add_argument("--password", "-p", default=None, help="Пароль (якщо файл зашифрований з паролем)")

    # info
    p_info = sub.add_parser("info", help="Показати інформацію про зашифрований файл")
    p_info.add_argument("input", help="Зашифрований файл")

    return parser


def cmd_encrypt(args: argparse.Namespace) -> int:
    inp = args.input
    if not os.path.isfile(inp):
        print(f"Помилка: файл не знайдено: {inp}", file=sys.stderr)
        return 1

    out = args.output
    if not out:
        out = inp + ".enc"

    try:
        encrypt_file(
            inp,
            out,
            password=args.password,
            algorithm=ALGO_AES256_GCM,
            iterations=args.iterations,
            shred_original=args.shred,
        )
    except Exception as exc:
        print(f"Помилка шифрування: {exc}", file=sys.stderr)
        return 1

    pwd_txt = "з паролем" if args.password else "без паролю (ключ у файлі)"
    print(f"Зашифровано: {inp} -> {out} ({ALGO_NAMES[ALGO_AES256_GCM]}, {pwd_txt})")
    if args.shred:
        print(f"Оригінальний файл безповотно видалено: {inp}")
    return 0


def cmd_decrypt(args: argparse.Namespace) -> int:
    inp = args.input
    if not os.path.isfile(inp):
        print(f"Помилка: файл не знайдено: {inp}", file=sys.stderr)
        return 1

    out = args.output
    if not out:
        orig_name = get_orig_name(inp)
        if orig_name:
            base, ext = os.path.splitext(orig_name)
            out = base + "_decrypted" + ext
        else:
            out = inp + "_decrypted"

    try:
        algo_name, orig_name = decrypt_file(inp, out, password=args.password)
    except Exception as exc:
        print(f"Помилка дешифрування: {exc}", file=sys.stderr)
        return 1

    name_txt = f", оригінальне ім'я: {orig_name}" if orig_name else ""
    print(f"Розшифровано: {inp} -> {out} ({algo_name}{name_txt})")
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    inp = args.input
    if not os.path.isfile(inp):
        print(f"Помилка: файл не знайдено: {inp}", file=sys.stderr)
        return 1

    try:
        with open(inp, "rb") as f:
            magic = f.read(4)
            if magic != b"ENCF":
                print("Помилка: це не зашифрований файл simpleEnc", file=sys.stderr)
                return 1

            import struct
            version = struct.unpack("B", f.read(1))[0]
            flags = struct.unpack("B", f.read(1))[0]
            algorithm = struct.unpack("B", f.read(1))[0]
            iterations = struct.unpack("<I", f.read(4))[0]
            salt_len = struct.unpack("<I", f.read(4))[0]
            f.read(salt_len)  # пропускаємо сіль
            key_blob_len = struct.unpack("<I", f.read(4))[0]
            f.read(key_blob_len)  # пропускаємо ключ

            if flags & FLAG_HAS_ORIG_NAME:
                orig_name_len = struct.unpack("<I", f.read(4))[0]
                orig_name_bytes = f.read(orig_name_len)
                if flags & FLAG_ENCRYPTED_ORIG_NAME:
                    orig_name_display = "[зашифровано — пароль потрібний для перегляду]"
                else:
                    orig_name_display = orig_name_bytes.decode("utf-8", errors="replace") if len(orig_name_bytes) == orig_name_len else None
            else:
                orig_name_display = None

    except Exception as exc:
        print(f"Помилка читання файлу: {exc}", file=sys.stderr)
        return 1

    algo_name = ALGO_NAMES.get(algorithm, f"невідомий ({algorithm})")
    pwd = "зашифрований паролем" if flags & FLAG_PASSWORD else "без паролю (ключ відкритий)"
    orig_name_enc = "зашифроване" if flags & FLAG_ENCRYPTED_ORIG_NAME else "відкрите"

    print(f"Файл: {inp}")
    print(f"  Версія: {version}")
    print(f"  Алгоритм: {algo_name}")
    print(f"  Ключ: {pwd}")
    print(f"  Ім'я оригінального файла: {orig_name_display or 'не вказано'} ({orig_name_enc})")
    print(f"  Ітерації PBKDF2: {iterations}")
    return 0


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    if args.command == "encrypt":
        sys.exit(cmd_encrypt(args))
    elif args.command == "decrypt":
        sys.exit(cmd_decrypt(args))
    elif args.command == "info":
        sys.exit(cmd_info(args))


if __name__ == "__main__":
    main()
