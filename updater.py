"""Модуль автооновлення simpleEnc.

Перевіряє версію на віддаленому сервері, завантажує новий .exe,
перевіряє SHA-256 хеш і заміняє поточний файл після завершення програми.

Файл маніфесту (наприклад, update_manifest.json) має бути розміщений
на HTTPS-сервері, керуванні розробника:

{
    "version": "1.0.0",
    "url": "https://example.com/simpleEnc/simpleEnc.exe",
    "sha256": "a1b2c3...",
    "notes": "Опис змін"
}
"""

import json
import os
import sys
import subprocess
import tempfile
import urllib.request
import hashlib
import threading
from tkinter import messagebox

try:
    import customtkinter as ctk
except Exception:
    ctk = None

APP_NAME = "simpleEnc"
CURRENT_VERSION = "0.0.1"

# URL маніфесту оновлень — розробник робить вказівку на свій сервер
MANIFEST_URL = "https://example.com/simpleEnc/update_manifest.json"


def compute_file_hash(file_path: str) -> str:
    """Обчислює SHA-256 хеш файлу."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def fetch_manifest(url: str, timeout: int = 10) -> dict | None:
    """Завантажує JSON-маніфест оновлень з сервера."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "simpleEnc-updater/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data
    except Exception:
        return None


def parse_version(version_str: str) -> tuple[int, ...]:
    """Перетворює рядок версії у кортеж чисел для порівняння."""
    v = version_str.lstrip("vV")
    parts = []
    for p in v.split("."):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def is_newer(remote: str, local: str) -> bool:
    """Перевіряє, чи є віддалена версія новішою за локальну."""
    return parse_version(remote) > parse_version(local)


def download_update(url: str, dest_path: str, expected_sha256: str,
                    progress_callback=None) -> bool:
    """Завантажує оновлення та перевіряє SHA-256.

    Повертає True при успішному завантаженні і перевірці.
    """
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "simpleEnc-updater/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp, open(dest_path, "wb") as out:
            total = int(resp.headers.get("Content-Length", 0) or 0)
            downloaded = 0
            h = hashlib.sha256()
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                out.write(chunk)
                h.update(chunk)
                downloaded += len(chunk)
                if progress_callback and total:
                    progress_callback(downloaded, total)

        actual_hash = h.hexdigest()
        if actual_hash.lower() != expected_sha256.lower():
            os.remove(dest_path)
            return False
        return True
    except Exception:
        try:
            if os.path.isfile(dest_path):
                os.remove(dest_path)
        except Exception:
            pass
        return False


def apply_update_windows(new_exe_path: str, current_exe_path: str) -> None:
    """На Windows неможливо замінити запущений .exe.

    Створює допоміжний .bat файл, який:
      1. Чекає завершення поточного процесу
      2. Заміняє .exe новим файлом
      3. Запускає оновлену програму
      4. Видаляє себе
    """
    bat_path = current_exe_path + ".update.bat"
    pid = os.getpid()
    bat_content = f"""@echo off
setlocal
:wait
tasklist /FI "PID eq {pid}" 2>nul | findstr /I "{pid}" >nul
if errorlevel 1 goto replace
timeout /t 1 >nul
goto wait

:replace
if exist "{current_exe_path}.bak" del "{current_exe_path}.bak"
ren "{current_exe_path}" "{current_exe_path}.bak"
move /Y "{new_exe_path}" "{current_exe_path}"
start "" "{current_exe_path}"
del "{bat_path}"
del "{current_exe_path}.bak"
"""
    with open(bat_path, "w", encoding="utf-8") as f:
        f.write(bat_content)

    subprocess.Popen([bat_path], shell=True, creationflags=subprocess.CREATE_NEW_CONSOLE)


def check_for_updates(parent_window=None, silent: bool = False) -> dict | None:
    """Перевіряє наявність оновлень.

    Повертає словник маніфесту, якщо оновлення доступне, інакше None.
    """
    manifest = fetch_manifest(MANIFEST_URL)
    if not manifest:
        if parent_window and not silent and ctk:
            ctk.CTkMessagebox(title="Оновлення", message="Не вдалося з'єднатися з сервером оновлень.")
        return None

    remote_version = manifest.get("version", "0.0.0")
    if not is_newer(remote_version, CURRENT_VERSION):
        if parent_window and not silent and ctk:
            ctk.CTkMessagebox(
                title="Оновлення",
                message=f"У вас остання версія {CURRENT_VERSION}.",
            )
        return None

    return manifest


def perform_update(manifest: dict, parent_window=None) -> None:
    """Виконує повний цикл оновлення: завантаження, перевірка, заміна."""
    url = manifest.get("url")
    expected_hash = manifest.get("sha256")
    version = manifest.get("version", "?")

    if not url or not expected_hash:
        if parent_window and ctk:
            ctk.CTkMessagebox(title="Помилка", message="Некоректний маніфест оновлення.")
        return

    current_exe = sys.executable if getattr(sys, "frozen", False) else __file__
    temp_dir = tempfile.gettempdir()
    new_exe_path = os.path.join(temp_dir, f"{APP_NAME}_update_{version}.exe")

    def on_progress(downloaded, total):
        if parent_window and ctk:
            pct = int(downloaded / total * 100) if total else 0
            parent_window.after(0, lambda: parent_window.status_label.configure(
                text=f"Завантаження оновлення… {pct}%", text_color="#94a3b8"))

    if parent_window and ctk:
        parent_window.after(0, lambda: parent_window.status_label.configure(
            text="Завантаження оновлення…", text_color="#94a3b8"))
        parent_window.after(0, lambda: parent_window.progress.set(0))

    success = download_update(url, new_exe_path, expected_hash, on_progress)

    if not success:
        if parent_window and ctk:
            parent_window.after(0, lambda: parent_window.status_label.configure(
                text="Помилка оновлення: хеш не співпадає", text_color="#f87171"))
            ctk.CTkMessagebox(title="Помилка", message="Не вдалося завантажити або перевірити оновлення.")
        return

    if parent_window and ctk:
        parent_window.after(0, lambda: parent_window.status_label.configure(
            text="Оновлення завантажено. Завершення програми…", text_color="#34d399"))

    # Заміна .exe
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        apply_update_windows(new_exe_path, current_exe)
        # Поточний процес завершується, .bat файл замінить файл і запустить нову версію
        if parent_window:
            parent_window.after(100, parent_window.destroy)
    else:
        # На Linux/macOS просто заміняємо файл
        try:
            os.replace(new_exe_path, current_exe)
            if parent_window and ctk:
                parent_window.after(0, lambda: parent_window.status_label.configure(
                    text="Оновлення встановлено. Перезапустіть програму.", text_color="#34d399"))
        except Exception as exc:
            if parent_window and ctk:
                parent_window.after(0, lambda: parent_window.status_label.configure(
                    text=f"Помилка встановлення: {exc}", text_color="#f87171"))


class UpdateChecker:
    """Клас для інтеграції оновлень в GUI."""

    def __init__(self, app):
        self.app = app

    def check_now(self, silent: bool = False):
        """Запускає перевірку оновлень у окремому потоці."""
        def worker():
            manifest = check_for_updates(parent_window=self.app, silent=silent)
            if manifest:
                self.app.after(0, lambda: self._prompt_update(manifest))
        threading.Thread(target=worker, daemon=True).start()

    def _prompt_update(self, manifest: dict):
        """Показує діалог підтвердження оновлення."""
        version = manifest.get("version", "?")
        notes = manifest.get("notes", "")
        msg = f"Доступна версія {version}.\n\n{notes}\n\nЗавантажити та встановити оновлення?"
        if ctk:
            dlg = ctk.CTkToplevel(self.app)
            dlg.title("Оновлення simpleEnc")
            dlg.geometry("400x250")
            dlg.resizable(False, False)
            dlg.transient(self.app)
            dlg.grab_set()

            ctk.CTkLabel(
                dlg, text=f"Доступна версія {version}",
                font=ctk.CTkFont(size=16, weight="bold"),
                text_color="#38bdf8",
            ).pack(pady=(24, 10))

            ctk.CTkLabel(
                dlg, text=notes,
                font=ctk.CTkFont(size=12),
                text_color="#cbd5e1",
                wraplength=340,
                justify="left",
            ).pack(padx=30, pady=(0, 20))

            def install():
                dlg.destroy()
                perform_update(manifest, parent_window=self.app)

            ctk.CTkButton(
                dlg, text="Оновити", width=120, height=36,
                fg_color="#2563eb", hover_color="#1d4ed8",
                command=install,
            ).pack(side="left", padx=(30, 12), pady=(0, 24))

            ctk.CTkButton(
                dlg, text="Пізніше", width=120, height=36,
                command=dlg.destroy,
            ).pack(side="left", pady=(0, 24))
        else:
            if messagebox.askyesno("Оновлення", msg):
                perform_update(manifest, parent_window=self.app)