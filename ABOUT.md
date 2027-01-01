# simpleEnc — загальна інформація / General Information

simpleEnc — програма для локального шифрування файлів алгоритмом AES-256-GCM.  
simpleEnc — a local file encryption application using AES-256-GCM algorithm.

---

## 🇺🇦 Українська / Ukrainian

### Що таке simpleEnc?
simpleEnc — це додаток для безпечного шифрування файлів на комп'ютері. Ви можете зашифрувати будь-який файл і розшифрувати його пізніше, використовуючи опціональний пароль або без нього (ключ зберігається у зашифрованому файлі).

### Основні можливості

| Можливість | Опис |
|------------|------|
| **Алгоритм шифрування** | AES-256-GCM (256-бітовий ключ, генерація випадкового ключа кожного разу) |
| **Захист паролем** | Ключ шифрується через PBKDF2-HMAC-SHA256 (200 000 ітерацій за замовчуванням, конфігурується) |
| **Шифрування без паролю** | Ключ записується у файл відкрито (для сумісності та швидкості) |
| **Шифрування імені файла** | Оригінальне ім'я файла зберігається в заголовку зашифрованого файлу (опціонально зашифроване) |
| **Безповоротне видалення** | Оригінальний файл можна безповотно видалити після успішного шифрування (перезапис випадковими даними) |
| **Графічний інтерфейс** | customtkinter, підтримка мов (uk/en) та тем (dark/light) |
| **Командний рядок (CLI)** | `cli.py` з командами `encrypt`, `decrypt`, `info` |
| **Автооновлення** | Перевірка нової версії через JSON-маніфест SHA-256 |
| **Захист від зворотної інженерії** | anti-debug, anti-tamper (SHA-256), DEP, динамічний код (тільки Windows) |

### Формат зашифрованого файлу (ENCF)

```
[MAJIC "ENCF"][VER 1 байт][FLAGS 1 байт][ALGO 1 байт]
[KDF_ITER 4 байти][SALT_LEN 4 байти][SALT ...][KEY_BLOB_LEN 4 байти][KEY_BLOB ...]
[ORIG_NAME_LEN 4 байти][ORIG_NAME_BLOCK ...]  — тільки якщо FLAG_HAS_ORIG_NAME
потім шматки: [ІНДЕКС 4 байти][NONCE 12 байт][ДОВЖИНА 4 байти][ШИФРОТЕКСТ+ТЕГ]
```

Флаги:
- `0x01` — ключ зашифрований паролем
- `0x02` — у файлі зберігається оригінальне ім'я
- `0x04` — ім'я оригінального файла зашифроване

### Як користуватися

**Графічний інтерфейс:**
1. Запустіть `simpleEnc.exe` (або `python main.py`)
2. Оберіть режим: "Зашифрувати" або "Дешифрувати"
3. Оберіть вхідний файл і вихідний шлях
4. За бажанням введіть пароль
5. Натисніть кнопку дії

**Командний рядок:**
```bash
# Шифрування
python cli.py encrypt файл.txt --password 비밀 --output файл.enc

# Дешифрування
python cli.py decrypt файл.enc --password 비밀 --output файл_decrypted.txt

# Інформація про файл
python cli.py info файл.enc
```

### Технічні деталі

- **Мова:** Python 3.9+
- **Графічні бібліотеки:** customtkinter, darkdetect
- **Криптографічна бібліотека:** cryptography>=42.0.0
- **Збірка Windows:** PyInstaller
- **Збірка iOS:** BeeWare Briefcase + Toga (лише macOS + Xcode)
- **Версія:** 0.0.3

### Файли проєкту

| Файл | Призначення |
|------|-------------|
| `main.py` | Точка входу програми (захист + GUI) |
| `gui.py` | Графічний інтерфейс desktop |
| `crypto.py` | Логіка шифрування AES-256-GCM |
| `protection.py` | Захист від зворотної інженерії |
| `updater.py` | Автооновлення через маніфест |
| `cli.py` | Командний рядок (encrypt/decrypt/info) |
| `test_crypto.py` | Функціональні тести |
| `pyproject.toml` | Конфігурація проєкту (iOS / Briefcase) |
| `simpleEnc.spec` | Специфікація PyInstaller |
| `build_release.ps1` | Скрипт збірки релізу |
| `update_manifest.json` | Маніфест автооновлення |
| `CHANGELOG.md` | Журнал змін по версіях |

---

## 🇬🇧 English

### What is simpleEnc?
simpleEnc is a local file encryption application. You can encrypt any file and decrypt it later, using an optional password or without one (the key is stored inside the encrypted file).

### Key Features

| Feature | Description |
|---------|-------------|
| **Encryption algorithm** | AES-256-GCM (256-bit key, randomly generated key each time) |
| **Password protection** | Key encrypted via PBKDF2-HMAC-SHA256 (200,000 iterations by default, configurable) |
| **Encryption without password** | Key stored openly in the file (for compatibility and speed) |
| **Original filename encryption** | Original filename stored in the encrypted file header (optionally encrypted) |
| **Secure deletion** | Original file can be securely deleted after successful encryption (overwritten with random data) |
| **Graphical interface** | customtkinter, language (uk/en) and theme (dark/light) support |
| **Command line (CLI)** | `cli.py` with commands `encrypt`, `decrypt`, `info` |
| **Auto-update** | New version check via JSON manifest with SHA-256 |
| **Reverse engineering protection** | anti-debug, anti-tamper (SHA-256), DEP, dynamic code (Windows only) |

### Encrypted File Format (ENCF)

```
[MAJIC "ENCF"][VER 1 byte][FLAGS 1 byte][ALGO 1 byte]
[KDF_ITER 4 bytes][SALT_LEN 4 bytes][SALT ...][KEY_BLOB_LEN 4 bytes][KEY_BLOB ...]
[ORIG_NAME_LEN 4 bytes][ORIG_NAME_BLOCK ...]  — only if FLAG_HAS_ORIG_NAME
then chunks: [INDEX 4 bytes][NONCE 12 bytes][LENGTH 4 bytes][CIPHERTEXT+TAG]
```

Flags:
- `0x01` — key encrypted with password
- `0x02` — original filename stored in file
- `0x04` — original filename encrypted

### How to Use

**Graphical interface:**
1. Run `simpleEnc.exe` (or `python main.py`)
2. Select mode: "Encrypt" or "Decrypt"
3. Select input file and output path
4. Optionally enter a password
5. Click the action button

**Command line:**
```bash
# Encrypt
python cli.py encrypt file.txt --password 비밀 --output file.enc

# Decrypt
python cli.py decrypt file.enc --password 비밀 --output file_decrypted.txt

# File info
python cli.py info file.enc
```

### Technical Details

- **Language:** Python 3.9+
- **GUI libraries:** customtkinter, darkdetect
- **Cryptographic library:** cryptography>=42.0.0
- **Windows build:** PyInstaller
- **iOS build:** BeeWare Briefcase + Toga (macOS + Xcode only)
- **Version:** 0.0.3

### Project Files

| File | Purpose |
|------|---------|
| `main.py` | Application entry point (protection + GUI) |
| `gui.py` | Desktop graphical interface |
| `crypto.py` | AES-256-GCM encryption logic |
| `protection.py` | Reverse engineering protection |
| `updater.py` | Auto-update via manifest |
| `cli.py` | Command line interface (encrypt/decrypt/info) |
| `test_crypto.py` | Functional tests |
| `pyproject.toml` | Project configuration (iOS / Briefcase) |
| `simpleEnc.spec` | PyInstaller specification |
| `build_release.ps1` | Release build script |
| `update_manifest.json` | Auto-update manifest |
| `CHANGELOG.md` | Version changelog |

---

### Ліцензія / License

CC0 — публічне достояниє / Public domain.

---

Автор / Author: Gatech3D (simpleEnc)  
Версія / Version: 0.0.3  
Дата / Date: 2027-01-01
