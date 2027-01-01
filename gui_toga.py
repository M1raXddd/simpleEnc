"""Графічний інтерфейс simpleEnc для iOS (BeeWare Toga).

Дублює функціонал desktop-версії:
  * вибір файлу
  * опціональний пароль
  * шифрування / дешифрування AES-256-GCM
  * прогрес та статус
"""

import os
import threading

import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW

from crypto import encrypt_file, decrypt_file, ALGO_AES256_GCM, ALGO_NAMES


class SimpleEncApp(toga.App):
    def __init__(self):
        super().__init__(
            formal_name="simpleEnc",
            app_id="com.simpleenc.app",
        )
        self.input_path = None
        self.output_path = None
        self.password = ""
        self.algorithm = ALGO_AES256_GCM

    def startup(self):
        """Створити інтерфейс при запуску."""
        self.main_window = toga.MainWindow(title=self.name)

        # Заголовок
        title_label = toga.Label(
            "simpleEnc",
            style=Pack(font_size=24, font_weight="bold", color="#38bdf8", padding_bottom=8),
        )
        tagline_label = toga.Label(
            "Шифруй файли безпечно і просто",
            style=Pack(font_size=14, color="#94a3b8", padding_bottom=20),
        )

        # Режими
        self.mode_label = toga.Label(
            "Режим:",
            style=Pack(font_size=14, font_weight="bold", color="#cbd5e1", padding_bottom=6),
        )
        self.mode_group = toga.Selection(
            items=["Зашифрувати", "Дешифрувати"],
            value="Зашифрувати",
            on_select=self._on_mode_changed,
            style=Pack(padding_bottom=16),
        )

        # Вхідний файл
        self.input_label = toga.Label(
            "Обрати файл:",
            style=Pack(font_size=14, font_weight="bold", color="#cbd5e1", padding_bottom=6),
        )
        input_box = toga.Box(style=Pack(direction=ROW, padding_bottom=16))
        self.input_field = toga.TextInput(
            placeholder="Шлях до файлу…",
            style=Pack(flex=1, padding_right=8),
            readonly=True,
        )
        btn_input = toga.Button("Огляд…", on_press=self._choose_input, style=Pack(width=100))
        input_box.add(self.input_field)
        input_box.add(btn_input)

        # Вихідний файл
        self.output_label = toga.Label(
            "Куди зберегти результат:",
            style=Pack(font_size=14, font_weight="bold", color="#cbd5e1", padding_bottom=6),
        )
        output_box = toga.Box(style=Pack(direction=ROW, padding_bottom=16))
        self.output_field = toga.TextInput(
            placeholder="Шлях для результату…",
            style=Pack(flex=1, padding_right=8),
            readonly=True,
        )
        btn_output = toga.Button("Огляд…", on_press=self._choose_output, style=Pack(width=100))
        output_box.add(self.output_field)
        output_box.add(btn_output)

        # Пароль
        self.pwd_label = toga.Label(
            "Пароль (опціонально):",
            style=Pack(font_size=14, font_weight="bold", color="#cbd5e1", padding_bottom=6),
        )
        self.pwd_field = toga.TextInput(
            placeholder="Залиште порожнім — ключ буде в файлі",
            style=Pack(padding_bottom=16),
        )

        # Інформація
        info_label = toga.Label(
            "Ключ AES-256 генерується випадково. "
            "З паролем — ключ захищено паролем. Без паролю — ключ в файлі.",
            style=Pack(font_size=12, color="#94a3b8", padding_bottom=20),
        )

        # Кнопка дії
        self.btn_action = toga.Button(
            "🔐 Зашифрувати файл",
            on_press=self._start_action,
            style=Pack(height=44, padding_bottom=16),
        )

        # Прогрес
        self.progress = toga.ProgressBar(
            max=100, style=Pack(padding_bottom=8),
        )

        # Статус
        self.status_label = toga.Label(
            "Готово до роботи",
            style=Pack(font_size=13, color="#94a3b8", padding_bottom=16),
        )

        # Версія
        version_label = toga.Label(
            "v0.0.2",
            style=Pack(font_size=11, color="#475569", padding_top=10),
        )

        # Основний контейнер
        content = toga.Box(
            children=[
                title_label,
                tagline_label,
                self.mode_label,
                self.mode_group,
                self.input_label,
                input_box,
                self.output_label,
                output_box,
                self.pwd_label,
                self.pwd_field,
                info_label,
                self.btn_action,
                self.progress,
                self.status_label,
                version_label,
            ],
            style=Pack(direction=COLUMN, padding=24),
        )

        self.main_window.content = content
        self.main_window.show()

    # ------------------------------------------------------------------ дії

    def _on_mode_changed(self, widget, value):
        is_encrypt = value == "Зашифрувати"
        self.btn_action.text = (
            "🔐 Зашифрувати файл" if is_encrypt else "🔓 Дешифрувати файл"
        )
        self.pwd_label.enabled = is_encrypt
        self.pwd_field.enabled = is_encrypt

    def _choose_input(self, widget):
        if self.mode_group.value == "Зашифрувати":
            # Для шифрування — будь-який файл
            self.main_window.file_dialog(
                title="Обрати файл для шифрування",
                on_result=self._on_input_selected,
            )
        else:
            self.main_window.file_dialog(
                title="Обрати зашифрований файл",
                file_types=["enc"],
                on_result=self._on_input_selected,
            )

    def _on_input_selected(self, file):
        if file:
            self.input_field.value = str(file)
            base, ext = os.path.splitext(str(file))
            if self.mode_group.value == "Зашифрувати":
                self.output_field.value = base + ".enc"
            else:
                self.output_field.value = base + "_decrypted" + ext

    def _choose_output(self, widget):
        self.main_window.save_file_dialog(
            title="Зберегти результат як",
            on_result=self._on_output_selected,
        )

    def _on_output_selected(self, file):
        if file:
            self.output_field.value = str(file)

    def _start_action(self, widget):
        inp = self.input_field.value
        out = self.output_field.value
        pwd = self.pwd_field.value or None

        if not inp:
            self.main_window.error_dialog("Увага", "Оберіть вихідний файл")
            return
        if not os.path.isfile(inp):
            self.main_window.error_dialog("Помилка", "Вихідний файл не знайдено")
            return
        if not out:
            self.main_window.error_dialog("Увага", "Оберіть файл для результату")
            return

        self.btn_action.enabled = False
        self.progress.value = 0
        self.status_label.text = "Виконується…"

        algo = ALGO_AES256_GCM

        thread = threading.Thread(
            target=self._run_crypto,
            args=(inp, out, pwd, algo, self.mode_group.value),
            daemon=True,
        )
        thread.start()

    def _run_crypto(self, inp, out, pwd, algo, mode):
        try:
            if mode == "Зашифрувати":
                encrypt_file(inp, out, pwd, algo)
                algo_name = ALGO_NAMES[algo]
                if pwd:
                    msg = f"Файл зашифровано ({algo_name}). Ключ захищено паролем."
                else:
                    msg = f"Файл зашифровано ({algo_name}). Ключ вшито у файл."
            else:
                algo_name = decrypt_file(inp, out, pwd)
                msg = f"Файл дешифровано ({algo_name})."

            self.main_window.info_dialog("simpleEnc — Готово", msg)
            self.status_label.text = msg
            self.progress.value = 100
        except Exception as exc:  # noqa: BLE001
            self.main_window.error_dialog("simpleEnc — Помилка", str(exc))
            self.status_label.text = "Помилка: " + str(exc)
        finally:
            self.btn_action.enabled = True


def main():
    return SimpleEncApp()