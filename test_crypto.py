"""Функціональні тести шифрування simpleEnc (з паролем і без)."""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from crypto import (
    encrypt_file,
    decrypt_file,
    ALGO_AES256_GCM,
    ALGO_NAMES,
)


def make_test_file(path, size_kb):
    with open(path, "wb") as f:
        f.write(os.urandom(size_kb * 1024))


def run():
    tmp = tempfile.mkdtemp()
    orig = os.path.join(tmp, "original.bin")
    enc = os.path.join(tmp, "encrypted.enc")
    dec = os.path.join(tmp, "decrypted.bin")

    algo = ALGO_AES256_GCM

    # Тест 1: шифрування БЕЗ паролю (ключ відкрито у файлі)
    make_test_file(orig, 256)
    encrypt_file(orig, enc, password=None, algorithm=algo)
    algo_name, orig_name = decrypt_file(enc, dec, password=None)

    with open(orig, "rb") as f:
        original_data = f.read()
    with open(dec, "rb") as f:
        decrypted_data = f.read()

    assert original_data == decrypted_data, "Data mismatch (no password)"
    assert algo_name == ALGO_NAMES[algo]
    assert orig_name == os.path.basename(orig), f"Expected {os.path.basename(orig)}, got {orig_name}"
    print("OK: шифрування без паролю (ключ у файлі, оригінальне ім'я збережено)")

    # Тест 2: шифрування З паролем (ключ захищений паролем)
    make_test_file(orig, 256)
    encrypt_file(orig, enc, password="my-secret-pass", algorithm=algo)
    algo_name, orig_name = decrypt_file(enc, dec, password="my-secret-pass")

    with open(orig, "rb") as f:
        original_data = f.read()
    with open(dec, "rb") as f:
        decrypted_data = f.read()

    assert original_data == decrypted_data, "Data mismatch (with password)"
    assert orig_name == os.path.basename(orig), f"Expected {os.path.basename(orig)}, got {orig_name}"
    print("OK: шифрування з паролем (ключ захищений)")

    # Тест 3: неправильний пароль має бути відхилений
    try:
        decrypt_file(enc, dec, password="wrong-password")
        print("FAIL: неправильний пароль не відхилено")
    except ValueError as e:
        print(f"OK: неправильний пароль відхилено — {e}")

    # Тест 4: зашифрований з паролем файл без пароля має бути відхилений
    try:
        decrypt_file(enc, dec, password=None)
        print("FAIL: файл з паролем розшифровано без пароля")
    except ValueError as e:
        print(f"OK: файл з паролем не розшифровується без пароля — {e}")

    # Тест 5: великий файл (2 МБ) з паролем
    make_test_file(orig, 2048)
    encrypt_file(orig, enc, password="big-file-pass", algorithm=algo)
    decrypt_file(enc, dec, password="big-file-pass")

    with open(orig, "rb") as f:
        original_data = f.read()
    with open(dec, "rb") as f:
        decrypted_data = f.read()

    assert original_data == decrypted_data, "Large file mismatch"
    print("OK: великий файл (2 МБ) з паролем")

    # Тест 6: пошкоджений файл (біти в зашифрованих даних, а не резервній сіль заголовка)
    with open(enc, "r+b") as f:
        f.seek(200)
        f.write(b"\x00" * 16)
    try:
        decrypt_file(enc, dec, password="big-file-pass")
        print("FAIL: пошкоджений файл не виявлено")
    except ValueError as e:
        print(f"OK: пошкоджений файл виявлено — {e}")

    # Тест 7: шифрування з кастомною кількістю ітерацій PBKDF2
    make_test_file(orig, 64)
    encrypt_file(orig, enc, password="custom-iter-pass", algorithm=algo, iterations=10_000)
    algo_name, _ = decrypt_file(enc, dec, password="custom-iter-pass")
    with open(orig, "rb") as f:
        original_data = f.read()
    with open(dec, "rb") as f:
        decrypted_data = f.read()
    assert original_data == decrypted_data, "Data mismatch (custom iterations)"
    print("OK: кастомні ітерації PBKDF2 (10 000)")

    # Тест 8: безповоротне видалення оригіналу після шифрування
    make_test_file(orig, 32)
    shred_target = os.path.join(tmp, "to_shred.bin")
    with open(shred_target, "wb") as f:
        f.write(b"sensitive data that must be destroyed")
    encrypt_file(shred_target, enc, password="shred-pass", algorithm=algo, shred_original=True)
    assert not os.path.exists(shred_target), "Оригінальний файл не видалено після шифрування"
    algo_name, _ = decrypt_file(enc, dec, password="shred-pass")
    with open(dec, "rb") as f:
        decrypted_data = f.read()
    assert decrypted_data == b"sensitive data that must be destroyed"
    print("OK: безповоротне видалення оригінального файла")

    print("\nВсі тести пройдено успішно.")


if __name__ == "__main__":
    run()