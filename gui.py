"""Графічний інтерфейс програми simpleEnc — шифрування файлів."""

import json
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from crypto import (
    encrypt_file,
    decrypt_file,
    get_orig_name,
    ALGO_AES256_GCM,
    FLAG_PASSWORD,
    ALGO_NAMES,
)

from updater import UpdateChecker, CURRENT_VERSION

APP_NAME = "simpleEnc"

# Мови та переклади
LANGUAGES = {
    "uk": "Українська",
    "en": "English",
}

THEMES = {
    "uk_dark": "Темна",
    "uk_light": "Світла",
    "en_dark": "Dark",
    "en_light": "Light",
}

STRINGS = {
    "uk": {
        "app_tagline": "Шифруй файли безпечно і просто",
        "mode_encrypt": "🔒 Зашифрувати",
        "mode_decrypt": "🔓 Дешифрувати",
        "label_input_file": "Обрати файл:",
        "label_output_file": "Куди зберегти результат:",
        "placeholder_input": "Шлях до файлу…",
        "placeholder_output": "Шлях для результату…",
        "btn_browse": "Огляд…",
        "label_algorithm": "Алгоритм шифрування:",
        "label_password": "Пароль (опціонально):",
        "placeholder_password": "Залиште порожнім — ключ буде в файлі",
        "btn_show_pwd": "👁️ Показати",
        "btn_hide_pwd": "🙈 Приховати",
        "info_key": "ℹ️ Ключ AES-256 генерується випадково. Якщо вказати пароль — ключ зашифрується ним і файл не розшифрується без паролю. Без паролю ключ шивається у файл відкрито.",
        "btn_action_encrypt": "🔐 Зашифрувати файл",
        "btn_action_decrypt": "🔓 Дешифрувати файл",
        "status_ready": "Готово до роботи",
        "status_working": "Виконується…",
        "footer": "simpleEnc — локальне шифрування файлів. Ключ вшивається у зашифрований файл.",
        "warn_no_input": "Оберіть вихідний файл",
        "error_no_input_file": "Вихідний файл не знайдено",
        "warn_no_output": "Оберіть файл для результату",
        "warn_no_password": "Введіть пароль",
        "settings_title": "Налаштування",
        "settings_language": "Мова:",
        "settings_theme": "Тема:",
        "settings_apply": "Застосувати",
        "settings_close": "Закрити",
        "settings_check_update": "Перевірити оновлення",
        "update_title": "Оновлення",
        "update_available": "Доступна версія {version}.",
        "update_notes": "Примітки: {notes}",
        "update_install": "Завантажити та встановити",
        "update_later": "Пізніше",
        "update_no_update": "У вас остання версія {version}.",
        "update_connect_error": "Не вдалося з'єднатися з сервером оновлень.",
        "update_downloading": "Завантаження оновлення…",
        "update_complete": "Оновлення встановлено. Перезапустіть програму.",
        "update_error": "Помилка оновлення: {error}",
        "msg_encrypted": "Файл зашифровано ({algo}). Ключ вшито у файл.",
        "msg_encrypted_pwd": "Файл зашифровано ({algo}). Ключ захищено паролем.",
        "msg_decrypted": "Файл дешифровано ({algo}).",
        "msg_decrypted_with_name": "Файл дешифровано ({algo}). Відновлено ім'я: {name}.",
        "dlg_success_title": "simpleEnc — Готово",
        "dlg_error_title": "simpleEnc — Помилка",
        "version": "0.0.1",
    },
    "en": {
        "app_tagline": "Encrypt files securely and easily",
        "mode_encrypt": "🔒 Encrypt",
        "mode_decrypt": "🔓 Decrypt",
        "label_input_file": "Select file:",
        "label_output_file": "Save result to:",
        "placeholder_input": "File path…",
        "placeholder_output": "Result path…",
        "btn_browse": "Browse…",
        "label_algorithm": "Encryption algorithm:",
        "label_password": "Password (optional):",
        "placeholder_password": "Leave empty — key will be in file",
        "btn_show_pwd": "👁️ Show",
        "btn_hide_pwd": "🙈 Hide",
        "info_key": "ℹ️ AES-256 key is generated randomly. If you specify a password — the key is encrypted with it and the file cannot be decrypted without the password. Without a password the key is written into the file openly.",
        "btn_action_encrypt": "🔐 Encrypt file",
        "btn_action_decrypt": "🔓 Decrypt file",
        "status_ready": "Ready",
        "status_working": "Processing…",
        "footer": "simpleEnc — local file encryption. Key is embedded in the encrypted file.",
        "warn_no_input": "Select input file",
        "error_no_input_file": "Input file not found",
        "warn_no_output": "Select output file",
        "warn_no_password": "Enter password",
        "settings_title": "Settings",
        "settings_language": "Language:",
        "settings_theme": "Theme:",
        "settings_apply": "Apply",
        "settings_close": "Close",
        "settings_check_update": "Check for Updates",
        "update_title": "Update",
        "update_available": "Version {version} available.",
        "update_notes": "Notes: {notes}",
        "update_install": "Download and Install",
        "update_later": "Later",
        "update_no_update": "You have the latest version {version}.",
        "update_connect_error": "Could not connect to update server.",
        "update_downloading": "Downloading update…",
        "update_complete": "Update installed. Restart the program.",
        "update_error": "Update error: {error}",
        "msg_encrypted": "File encrypted ({algo}). Key embedded in file.",
        "msg_encrypted_pwd": "File encrypted ({algo}). Key protected by password.",
        "msg_decrypted": "File decrypted ({algo}).",
        "msg_decrypted_with_name": "File decrypted ({algo}). Original name restored: {name}.",
        "dlg_success_title": "simpleEnc — Done",
        "dlg_error_title": "simpleEnc — Error",
        "version": "0.0.1",
    },
}

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")


def load_settings() -> dict:
    """Завантажує налаштування з файлу або повертає значення за замовчуванням."""
    defaults = {"lang": "uk", "theme": "dark"}
    if os.path.isfile(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            defaults.update(data)
        except Exception:
            pass
    return defaults


def save_settings(settings: dict) -> None:
    """Зберігає налаштування у файл."""
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


class SimpleEncApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Завантаження налаштувань
        self.settings = load_settings()
        self.lang = self.settings.get("lang", "uk")
        self.theme = self.settings.get("theme", "dark")

        # Застосування теми
        ctk.set_appearance_mode(self.theme)
        ctk.set_default_color_theme("blue")

        # Оновлення
        self.updater = UpdateChecker(self)

        self.title(APP_NAME)
        self.geometry("820x620")
        self.minsize(760, 560)
        self._apply_window_colors()

        # Автоматична перевірка оновлень при запуску (з затримкою, щоб GUI встановився)
        self.after(2000, lambda: self.updater.check_now(silent=True))

        # Режим роботи
        self.mode = tk.StringVar(value="encrypt")

        # Шляхи
        self.input_path = tk.StringVar(value="")
        self.output_path = tk.StringVar(value="")

        # Алгоритм (тільки для шифрування)
        self.algorithm = tk.IntVar(value=ALGO_AES256_GCM)

        # Пароль (опціонально)
        self.password = tk.StringVar(value="")

        self._build_ui()

    # ------------------------------------------------------------------ UI

    def _apply_window_colors(self):
        """Застосувати кольори вікна залежно від теми."""
        if self.theme == "dark":
            self.configure(fg_color=("#0f172a", "#0f172a"))
        else:
            self.configure(fg_color=("#f8fafc", "#f8fafc"))

    def _t(self, key: str) -> str:
        """Отримати переклад рядка поточною мовою."""
        return STRINGS[self.lang].get(key, key)

    def _build_ui(self):
        # Головний контейнер
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=36, pady=30)

        # ---------- Заголовок ----------
        header = ctk.CTkFrame(container, fg_color="transparent", height=110)
        header.pack(fill="x", pady=(0, 26))
        header.pack_propagate(False)

        # Верхній рядок заголовка: назва зліва, шестерня справа
        header_top = ctk.CTkFrame(header, fg_color="transparent")
        header_top.pack(fill="x", pady=(0, 4))

        # Назва програми — ліворуч
        ctk.CTkLabel(
            header_top,
            text=APP_NAME,
            font=ctk.CTkFont(family="Segoe UI", size=34, weight="bold"),
            text_color="#38bdf8",
        ).pack(side="left")

        # Кнопка налаштувань (шестерня) — крайнь праворуч, на одному рівні з назвою
        self.btn_settings = ctk.CTkButton(
            header_top,
            text="⚙️",
            width=36,
            height=34,
            corner_radius=10,
            fg_color="transparent",
            hover_color=("#334155", "#e2e8f0"),
            text_color=("#94a3b8", "#64748b"),
            font=ctk.CTkFont(size=18),
            command=self._open_settings,
        )
        self.btn_settings.pack(side="right")

        # Теглайн під назвою
        ctk.CTkLabel(
            header,
            text=self._t("app_tagline"),
            font=ctk.CTkFont(family="Segoe UI", size=14),
            text_color="#94a3b8",
        ).pack(anchor="w", pady=(2, 0))

        # ---------- Режими ----------
        mode_frame = ctk.CTkFrame(container, fg_color="transparent")
        mode_frame.pack(fill="x", pady=(0, 22))

        self.btn_radio_encrypt = ctk.CTkRadioButton(
            mode_frame,
            text=self._t("mode_encrypt"),
            variable=self.mode,
            value="encrypt",
            command=self._toggle_mode,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color_disabled="#475569",
            radiobutton_width=22,
            radiobutton_height=22,
        )
        self.btn_radio_encrypt.pack(side="left", padx=(0, 24))

        self.btn_radio_decrypt = ctk.CTkRadioButton(
            mode_frame,
            text=self._t("mode_decrypt"),
            variable=self.mode,
            value="decrypt",
            command=self._toggle_mode,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color_disabled="#475569",
            radiobutton_width=22,
            radiobutton_height=22,
        )
        self.btn_radio_decrypt.pack(side="left")

        # ---------- Карта з полями ----------
        card = ctk.CTkFrame(container, corner_radius=16)
        card.pack(fill="both", expand=True, pady=(0, 22))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=32, pady=26)

        # Вхідний файл
        self.lbl_input_file = ctk.CTkLabel(
            inner,
            text=self._t("label_input_file"),
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#cbd5e1",
        )
        self.lbl_input_file.pack(anchor="w", pady=(0, 6))

        row_in = ctk.CTkFrame(inner, fg_color="transparent")
        row_in.pack(fill="x", pady=(0, 16))

        self.entry_input = ctk.CTkEntry(
            row_in,
            textvariable=self.input_path,
            placeholder_text=self._t("placeholder_input"),
            height=46,
            corner_radius=10,
            font=ctk.CTkFont(size=13),
        )
        self.entry_input.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_browse_input = ctk.CTkButton(
            row_in,
            text=self._t("btn_browse"),
            width=110,
            height=46,
            corner_radius=10,
            command=self._choose_input,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.btn_browse_input.pack(side="left")

        # Вихідний файл
        self.lbl_output_file = ctk.CTkLabel(
            inner,
            text=self._t("label_output_file"),
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#cbd5e1",
        )
        self.lbl_output_file.pack(anchor="w", pady=(0, 6))

        row_out = ctk.CTkFrame(inner, fg_color="transparent")
        row_out.pack(fill="x", pady=(0, 16))

        self.entry_output = ctk.CTkEntry(
            row_out,
            textvariable=self.output_path,
            placeholder_text=self._t("placeholder_output"),
            height=46,
            corner_radius=10,
            font=ctk.CTkFont(size=13),
        )
        self.entry_output.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_browse_output = ctk.CTkButton(
            row_out,
            text=self._t("btn_browse"),
            width=110,
            height=46,
            corner_radius=10,
            command=self._choose_output,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.btn_browse_output.pack(side="left")

        # Алгоритм (тільки для шифрування)
        self.lbl_algo = ctk.CTkLabel(
            inner,
            text=self._t("label_algorithm"),
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#cbd5e1",
        )
        self.lbl_algo.pack(anchor="w", pady=(0, 6))

        self.algo_var = tk.StringVar(value=ALGO_NAMES[ALGO_AES256_GCM])
        self.algo_menu = ctk.CTkOptionMenu(
            inner,
            values=[ALGO_NAMES[ALGO_AES256_GCM]],
            variable=self.algo_var,
            command=self._on_algo_changed,
            width=260,
            height=42,
            corner_radius=10,
            font=ctk.CTkFont(size=13),
            dropdown_font=ctk.CTkFont(size=13),
        )
        self.algo_menu.pack(anchor="w", pady=(0, 12))

        # Пароль (опціонально)
        self.lbl_password = ctk.CTkLabel(
            inner,
            text=self._t("label_password"),
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#cbd5e1",
        )
        self.lbl_password.pack(anchor="w", pady=(0, 6))

        row_pwd = ctk.CTkFrame(inner, fg_color="transparent")
        row_pwd.pack(fill="x", pady=(0, 16))

        self.entry_password = ctk.CTkEntry(
            row_pwd,
            textvariable=self.password,
            placeholder_text=self._t("placeholder_password"),
            show="•",
            height=46,
            corner_radius=10,
            font=ctk.CTkFont(size=13),
        )
        self.entry_password.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_show_pwd = ctk.CTkButton(
            row_pwd,
            text=self._t("btn_show_pwd"),
            width=130,
            height=46,
            corner_radius=10,
            command=self._toggle_password_visibility,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.btn_show_pwd.pack(side="left")

        # ---------- Інформація про ключ ----------
        self.lbl_info_key = ctk.CTkLabel(
            inner,
            text=self._t("info_key"),
            font=ctk.CTkFont(size=12),
            text_color="#94a3b8",
            wraplength=560,
            justify="left",
        )
        self.lbl_info_key.pack(anchor="w", pady=(0, 22), padx=0)

        # ---------- Кнопка дії ----------
        self.btn_action = ctk.CTkButton(
            container,
            text=self._t("btn_action_encrypt"),
            font=ctk.CTkFont(size=17, weight="bold"),
            height=52,
            corner_radius=12,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            command=self._start_action,
        )
        self.btn_action.pack(fill="x", pady=(0, 12))

        # ---------- Прогрес ----------
        self.progress = ctk.CTkProgressBar(container, width=520, height=10, corner_radius=5)
        self.progress.pack(pady=(0, 6))
        self.progress.set(0)

        self.status_label = ctk.CTkLabel(
            container,
            text=self._t("status_ready"),
            font=ctk.CTkFont(size=13),
            text_color="#94a3b8",
        )
        self.status_label.pack(anchor="w", pady=(0, 6))

        # Підпис та версія
        bottom_row = ctk.CTkFrame(container, fg_color="transparent")
        bottom_row.pack(fill="x", pady=(10, 0))

        footer = ctk.CTkLabel(
            bottom_row,
            text=self._t("footer"),
            font=ctk.CTkFont(size=11, slant="italic"),
            text_color="#475569",
        )
        footer.pack(side="left", anchor="w")

        self.version_label = ctk.CTkLabel(
            bottom_row,
            text=self._t("version"),
            font=ctk.CTkFont(size=11, slant="italic", weight="bold"),
            text_color="#475569",
        )
        self.version_label.pack(side="right", anchor="e")

        self._toggle_mode()

    # ------------------------------------------------------------------ налаштування

    def _open_settings(self):
        """Відкрити вікно налаштувань."""
        settings_win = ctk.CTkToplevel(self)
        settings_win.title(self._t("settings_title"))
        settings_win.geometry("420x260")
        settings_win.resizable(False, False)
        settings_win.transient(self)
        settings_win.grab_set()

        # Центрування відносно головного вікна
        settings_win.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - 420) // 2
        y = self.winfo_rooty() + (self.winfo_height() - 260) // 2
        settings_win.geometry(f"420x260+{x}+{y}")

        ctk.CTkLabel(
            settings_win,
            text=self._t("settings_title"),
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#38bdf8",
        ).pack(pady=(24, 16))

        # Мова
        ctk.CTkLabel(
            settings_win,
            text=self._t("settings_language"),
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#cbd5e1",
        ).pack(anchor="w", padx=30, pady=(0, 6))

        lang_var = tk.StringVar(value=LANGUAGES[self.lang])
        lang_menu = ctk.CTkOptionMenu(
            settings_win,
            values=[LANGUAGES[k] for k in LANGUAGES],
            variable=lang_var,
            width=200,
            height=36,
            corner_radius=8,
        )
        lang_menu.pack(padx=30, pady=(0, 18))

        # Тема
        ctk.CTkLabel(
            settings_win,
            text=self._t("settings_theme"),
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#cbd5e1",
        ).pack(anchor="w", padx=30, pady=(0, 6))

        theme_var = tk.StringVar(value=THEMES[f"{self.lang}_{self.theme}"])
        theme_menu = ctk.CTkOptionMenu(
            settings_win,
            values=[THEMES[f"{self.lang}_dark"], THEMES[f"{self.lang}_light"]],
            variable=theme_var,
            width=200,
            height=36,
            corner_radius=8,
        )
        theme_menu.pack(padx=30, pady=(0, 22))

        def apply_settings():
            # Визначення обраної мови за назвою
            selected_lang_name = lang_var.get()
            new_lang = None
            for code, name in LANGUAGES.items():
                if name == selected_lang_name:
                    new_lang = code
                    break

            # Визначення обраної теми за назвою
            selected_theme_name = theme_var.get()
            new_theme = "dark" if "Темна" in selected_theme_name or "Dark" in selected_theme_name else "light"

            # Збереження
            self.lang = new_lang
            self.theme = new_theme
            self.settings = {"lang": new_lang, "theme": new_theme}
            save_settings(self.settings)

            # Застосування теми
            ctk.set_appearance_mode(new_theme)
            self._apply_window_colors()

            # Оновлення тексту інтерфейсу
            self._refresh_ui_texts()

            settings_win.destroy()

        btn_row = ctk.CTkFrame(settings_win, fg_color="transparent")
        btn_row.pack(pady=(0, 24))

        ctk.CTkButton(
            btn_row,
            text=self._t("settings_apply"),
            width=120,
            height=36,
            corner_radius=8,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            command=apply_settings,
        ).pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            btn_row,
            text=self._t("settings_close"),
            width=120,
            height=36,
            corner_radius=8,
            command=settings_win.destroy,
        ).pack(side="left", padx=(12, 0))

        ctk.CTkButton(
            btn_row,
            text=self._t("settings_check_update"),
            width=150,
            height=36,
            corner_radius=8,
            fg_color="#059669",
            hover_color="#047857",
            command=lambda: self.updater.check_now(silent=False),
        ).pack(side="left", pady=(0, 0))

    def _refresh_ui_texts(self):
        """Оновити всі тексти інтерфейсу поточною мовою."""
        self.btn_radio_encrypt.configure(text=self._t("mode_encrypt"))
        self.btn_radio_decrypt.configure(text=self._t("mode_decrypt"))
        self.lbl_input_file.configure(text=self._t("label_input_file"))
        self.lbl_output_file.configure(text=self._t("label_output_file"))
        self.entry_input.configure(placeholder_text=self._t("placeholder_input"))
        self.entry_output.configure(placeholder_text=self._t("placeholder_output"))
        self.btn_browse_input.configure(text=self._t("btn_browse"))
        self.btn_browse_output.configure(text=self._t("btn_browse"))
        self.lbl_algo.configure(text=self._t("label_algorithm"))
        self.lbl_password.configure(text=self._t("label_password"))
        self.entry_password.configure(placeholder_text=self._t("placeholder_password"))
        self.btn_show_pwd.configure(
            text=self._t("btn_show_pwd") if self.entry_password.cget("show") == "•" else self._t("btn_hide_pwd")
        )
        self.lbl_info_key.configure(text=self._t("info_key"))
        self.btn_action.configure(
            text=self._t("btn_action_encrypt") if self.mode.get() == "encrypt" else self._t("btn_action_decrypt")
        )
        self.status_label.configure(text=self._t("status_ready"))
        self.version_label.configure(text=self._t("version"))

    # ------------------------------------------------------------------ дії

    def _toggle_mode(self):
        is_encrypt = self.mode.get() == "encrypt"
        self.btn_action.configure(
            text=self._t("btn_action_encrypt") if is_encrypt else self._t("btn_action_decrypt"),
            fg_color="#2563eb" if is_encrypt else "#059669",
            hover_color="#1d4ed8" if is_encrypt else "#047857",
        )
        state = "normal" if is_encrypt else "disabled"
        self.lbl_algo.configure(text_color="#cbd5e1" if is_encrypt else "#475569")
        self.algo_menu.configure(state=state)
        self.entry_password.configure(state=state)
        self.btn_show_pwd.configure(state=state)
        if not is_encrypt:
            self.algo_var.set(ALGO_NAMES[ALGO_AES256_GCM])

    def _toggle_password_visibility(self):
        current = self.entry_password.cget("show")
        self.entry_password.configure(show="" if current == "•" else "•")
        self.btn_show_pwd.configure(
            text=self._t("btn_hide_pwd") if current == "•" else self._t("btn_show_pwd")
        )

    def _on_algo_changed(self, choice: str):
        for algo_id, name in ALGO_NAMES.items():
            if name == choice:
                self.algorithm.set(algo_id)
                break

    def _choose_input(self):
        if self.mode.get() == "encrypt":
            path = filedialog.askopenfilename(title=self._t("warn_no_input") if False else "Обрати файл для шифрування" if self.lang == "uk" else "Select file for encryption")
        else:
            path = filedialog.askopenfilename(
                title="Обрати зашифрований файл" if self.lang == "uk" else "Select encrypted file",
                filetypes=[("Зашифровані файли", "*.enc"), ("Усі файли", "*.*")] if self.lang == "uk" else [("Encrypted files", "*.enc"), ("All files", "*.*")],
            )
        if path:
            self.input_path.set(path)
            if self.mode.get() == "encrypt":
                suggested = base + ".enc"
            else:
                # При дешифруванні спробуємо отримати оригінальне ім'я з заголовка
                orig_name = get_orig_name(path)
                if orig_name:
                    # Залишаємо оригінальне розширення, додаючи суфіс _decrypted
                    base_name, ext = os.path.splitext(orig_name)
                    suggested = base_name + "_decrypted" + ext
                else:
                    base, ext = os.path.splitext(path)
                    if ext.lower() == ".enc":
                        base = base
                    suggested = base + "_decrypted"
            self.output_path.set(suggested)

    def _choose_output(self):
        if self.mode.get() == "encrypt":
            path = filedialog.asksaveasfilename(
                title="Зберегти зашифрований файл як" if self.lang == "uk" else "Save encrypted file as",
                defaultextension=".enc",
                filetypes=[("Зашифрований файл", "*.enc"), ("Усі файли", "*.*")] if self.lang == "uk" else [("Encrypted file", "*.enc"), ("All files", "*.*")],
            )
        else:
            path = filedialog.asksaveasfilename(
                title="Зберегти розшифрований файл як" if self.lang == "uk" else "Save decrypted file as",
                defaultextension="",
                filetypes=[("Усі файли", "*.*")],
            )
        if path:
            self.output_path.set(path)

    def _start_action(self):
        inp = self.input_path.get().strip()
        out = self.output_path.get().strip()
        pwd = self.password.get().strip()

        if not inp:
            messagebox.showwarning(self._t("dlg_error_title"), self._t("warn_no_input"))
            return
        if not os.path.isfile(inp):
            messagebox.showerror(self._t("dlg_error_title"), self._t("error_no_input_file"))
            return
        if not out:
            messagebox.showwarning(self._t("dlg_error_title"), self._t("warn_no_output"))
            return

        self._set_ui_enabled(False)
        self.progress.set(0)
        self.status_label.configure(text=self._t("status_working"), text_color="#94a3b8")

        algo = self.algorithm.get() if self.mode.get() == "encrypt" else ALGO_AES256_GCM

        thread = threading.Thread(
            target=self._run_crypto,
            args=(inp, out, pwd if pwd else None, algo, self.mode.get()),
            daemon=True,
        )
        thread.start()

    def _run_crypto(self, inp, out, pwd, algo, mode):
        try:
            if mode == "encrypt":
                encrypt_file(inp, out, pwd, algo)
                algo_name = ALGO_NAMES[algo]
                if pwd:
                    msg = self._t("msg_encrypted_pwd").format(algo=algo_name)
                else:
                    msg = self._t("msg_encrypted").format(algo=algo_name)
            else:
                algo_name, orig_name = decrypt_file(inp, out, pwd)
                if orig_name:
                    msg = self._t("msg_decrypted_with_name").format(algo=algo_name, name=orig_name)
                else:
                    msg = self._t("msg_decrypted").format(algo=algo_name)

            self.after(0, lambda: self._on_success(msg))
        except Exception as exc:  # noqa: BLE001
            self.after(0, lambda: self._on_error(str(exc)))

    def _on_success(self, msg: str):
        self.progress.set(1)
        self.status_label.configure(text=msg, text_color="#34d399")
        self._set_ui_enabled(True)
        messagebox.showinfo(self._t("dlg_success_title"), msg)

    def _on_error(self, err: str):
        self.progress.set(0)
        self.status_label.configure(text="Помилка: " + err, text_color="#f87171")
        self._set_ui_enabled(True)
        messagebox.showerror(self._t("dlg_error_title"), err)

    def _set_ui_enabled(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self.entry_input.configure(state=state)
        self.entry_output.configure(state=state)
        self.entry_password.configure(state=state)
        self.btn_show_pwd.configure(state=state)
        self.algo_menu.configure(state=state if self.mode.get() == "encrypt" else "disabled")
        self.btn_action.configure(state=state)
