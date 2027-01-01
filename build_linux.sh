#!/usr/bin/env bash
# Скрипт збирання simpleEnc для Linux
# Використання: ./build_linux.sh

set -e

echo "=== Збирання simpleEnc для Linux ==="

# Перевіряємо Python
python3 --version

# Встановлюємо залежності
pip3 install -r requirements.txt
pip3 install pyinstaller

# Видаляємо старі артефакти
rm -rf build dist *.spec

# Генеруємо spec-файл для Linux
cat > simpleEnc.spec << 'SPECEOF'
# -*- mode: python ; coding: utf-8 -*-

import os
import sys

block_cipher = None

# Бінарні файли cryptography (Linux .so)
cryptography_binaries = []
crypto_dir = os.path.dirname(__import__("cryptography").__file__)
for root, dirs, files in os.walk(crypto_dir):
    for f in files:
        if f.endswith((".so", ".pyd")):
            full = os.path.join(root, f)
            rel_dir = os.path.relpath(root, crypto_dir)
            dest = os.path.join("cryptography", rel_dir) if rel_dir != "." else "cryptography"
            cryptography_binaries.append((full, dest))

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=cryptography_binaries,
    datas=[],
    hiddenimports=["customtkinter", "darkdetect", "cryptography"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="simpleEnc",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
    version=None,
)

app = BUNDLE(
    exe,
    name="simpleEnc",
)
SPECEOF

# Збираємо
pyinstaller simpleEnc.spec --noconfirm --clean

# Створюємо хеш для anti-tamper
python3 -c "
import hashlib
h = hashlib.sha256()
with open('dist/simpleEnc', 'rb') as f:
    h.update(f.read(64 * 1024))
with open('dist/.simpleEnc.hash', 'w') as f:
    f.write(h.hexdigest())
print('Хеш збережено:', h.hexdigest())
"

echo "=== Збирання завершено ==="
echo "Виконавчий файл: dist/simpleEnc"
echo "Запуск: ./dist/simpleEnc"