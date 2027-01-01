# Адаптація simpleEnc для iOS (BeeWare Briefcase + Toga)

## Поточний стан
Реалізовано варіант 1 — нативний iOS-.app через BeeWare Briefcase + Toga.

**⚠️ Критично:** збирання iOS-.app можливе **лише на macOS з Xcode**. На Windows це неможливо технічно. Файли нижче потрібно перенести на Mac і зібрати там.

## Структура файлів для iOS

```
file_encryptor/
├── pyproject.toml              ← конфігурація Briefcase
├── src/
│   └── simpleenc/
│       ├── __init__.py         ← пакет simpleenc
│       ├── __main__.py         ← точка входу Briefcase
│       ├── app.py              ← Toga App клас (інтерфейс)
│       └── crypto.py           ← логіка шифрування AES-256-GCM
├── gui_toga.py                 ← копія інтерфейсу (для посилання)
└── IOS_ADAPTATION.md           ← цей файл
```

## Як збирати на macOS

```bash
# 1. Встановити Xcode з App Store
# 2. Встановити Python 3.9+
# 3. Встановити Briefcase
pip install briefcase

# 4. У папці проєкту виконати:
briefcase dev                 # перевірити в режимі розробки
briefcase build iOS           # зібрати iOS-.app
briefcase package iOS         # створити .ipa для App Store
```

## Обмеження iOS

| Обмеження | Опис |
|-----------|------|
| **Sandbox** | Додаток бачить тільки файли у своїй Documents теці та файли, які користувач обрав через Document Picker |
| **Toga iOS backend** | Менш зрілий, ніж desktop версія; деякі віджети можуть працювати інакше |
| **Невірний пароль** | Обробляється через `ValueError` з повідомленням |
| **Великі файли** | Streaming-шифрування працює, але iOS має обмеження на pam'ять |

## Функціонал iOS-версії

- ✅ Вибір файлу через Document Picker
- ✅ Шифрування / дешифрування AES-256-GCM
- ✅ Опціональний пароль (захист ключа через PBKDF2)
- ✅ Прогрес-бар та статус
- ✅ Версія v0.0.2
- ✅ Темна тема (залежно від системних налаштувань iOS)

## Різниця від desktop-версії

| Функція | Windows (.exe) | iOS (.app) |
|---------|---------------|------------|
| Захист від взлому | Anti-debug, anti-tamper, DEP | Літований (лише anti-tamper хеш) |
| Іконка | .ico вbudована | .icns потрібно створити окремо |
| Збірка | PyInstaller на Windows | Briefcase на macOS |
| Розширення | .exe | .app / .ipa |