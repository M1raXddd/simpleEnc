"""Графічний інтерфейс simpleEnc VPN — передача файлів між двома ПК через TCP-тунел."""

import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from vpn_core import TunnelPeer

APP_NAME = "simpleEnc VPN"

STRINGS = {
    "en": {
        "title": "simpleEnc VPN — File Transfer",
        "mode_server": "🖥️ Server",
        "mode_client": "💻 Client",
        "label_server_ip": "Server IP address:",
        "placeholder_ip": "e.g. 192.168.1.50",
        "label_port": "Port:",
        "placeholder_port": "5000",
        "label_send_folder": "Send folder (files to transmit):",
        "label_receive_folder": "Receive folder (incoming files):",
        "btn_browse": "Browse…",
        "label_password": "Password (optional):",
        "placeholder_password": "Leave empty — no password",
        "chk_auto": "Auto-send new files",
        "btn_start": "Start",
        "btn_stop": "Stop",
        "status_ready": "Ready",
        "status_running": "Running",
        "status_stopped": "Stopped",
        "log_connected": "Connected.",
        "log_disconnected": "Disconnected.",
        "log_sent": "Sent: {}",
        "log_received": "Received: {}",
        "log_error": "Error: {}",
        "warn_no_folder": "Select folder",
        "warn_no_send_folder": "Select send folder",
        "warn_no_receive_folder": "Select receive folder",
        "dlg_success": "simpleEnc VPN — Done",
        "dlg_error": "simpleEnc VPN — Error",
        "confirm_exit": "Are you sure you want to exit?",
        "version": "0.0.3",
    },
    "uk": {
        "title": "simpleEnc VPN — Передача файлів",
        "mode_server": "🖥️ Сервер",
        "mode_client": "💻 Клієнт",
        "label_server_ip": "IP-адреса сервера:",
        "placeholder_ip": "наприклад 192.168.1.50",
        "label_port": "Порт:",
        "placeholder_port": "5000",
        "label_send_folder": "Тека відправки (файли для надсилання):",
        "label_receive_folder": "Тека прийняття (вхідні файли):",
        "btn_browse": "Обрати…",
        "label_password": "Пароль (опціонально):",
        "placeholder_password": "Залиште порожнім — без паролю",
        "chk_auto": "Автоматична відправка нових файлів",
        "btn_start": "Запустити",
        "btn_stop": "Зупинити",
        "status_ready": "Готово",
        "status_running": "Работає",
        "status_stopped": "Зупинено",
        "log_connected": "Підключено.",
        "log_disconnected": "Відключено.",
        "log_sent": "Надіслано: {}",
        "log_received": "Отримано: {}",
        "log_error": "Помилка: {}",
        "warn_no_folder": "Оберіть теку",
        "warn_no_send_folder": "Оберіть теку відправки",
        "warn_no_receive_folder": "Оберіть теку прийняття",
        "dlg_success": "simpleEnc VPN — Готово",
        "dlg_error": "simpleEnc VPN — Помилка",
        "confirm_exit": "Дійсно хочете вийти?",
        "version": "0.0.3",
    },
}

LANGUAGES = {"en": "English", "uk": "Українська"}


class SimpleEncVPN(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.lang = "en"
        self.title(APP_NAME)
        self.geometry("700x650")
        self.minsize(650, 600)

        self.protocol("WM_DELETE_WINDOW", self._on_closing)

        # Стан
        self.mode = tk.StringVar(value="server")  # server / client
        self.send_folder = tk.StringVar(value="")
        self.receive_folder = tk.StringVar(value="")
        self.password = tk.StringVar(value="")
        self.port = tk.StringVar(value="5000")
        self.server_ip = tk.StringVar(value="192.168.1.50")
        self.auto_send = tk.BooleanVar(value=True)
        self.running = False

        self.peer: TunnelPeer | None = None
        self.peer_thread: threading.Thread | None = None

        self._build_ui()
        self._toggle_mode_fields()

    # ------------------------------------------------------------------ UI

    def _build_ui(self):
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=30, pady=25)

        # Заголовок
        ctk.CTkLabel(
            container,
            text=APP_NAME,
            font=ctk.CTkFont(family="Segoe UI", size=26, weight="bold"),
            text_color="#38bdf8",
        ).pack(anchor="w", pady=(0, 6))

        ctk.CTkLabel(
            container,
            text="Encrypted file transfer between two PCs",
            font=ctk.CTkFont(size=13),
            text_color="#94a3b8",
        ).pack(anchor="w", pady=(0, 22))

        # Режим
        mode_frame = ctk.CTkFrame(container, fg_color="transparent")
        mode_frame.pack(fill="x", pady=(0, 18))

        self.rb_server = ctk.CTkRadioButton(
            mode_frame,
            text=self._t("mode_server"),
            variable=self.mode,
            value="server",
            command=self._toggle_mode_fields,
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.rb_server.pack(side="left", padx=(0, 24))

        self.rb_client = ctk.CTkRadioButton(
            mode_frame,
            text=self._t("mode_client"),
            variable=self.mode,
            value="client",
            command=self._toggle_mode_fields,
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.rb_client.pack(side="left")

        # IP сервера (тільки для клієнта)
        self.ip_frame = ctk.CTkFrame(container, fg_color="transparent")
        self.ip_frame.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            self.ip_frame,
            text=self._t("label_server_ip"),
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 4))

        self.entry_ip = ctk.CTkEntry(
            self.ip_frame,
            textvariable=self.server_ip,
            placeholder_text=self._t("placeholder_ip"),
            height=40,
            corner_radius=8,
        )
        self.entry_ip.pack(fill="x")

        # Порт
        port_frame = ctk.CTkFrame(container, fg_color="transparent")
        port_frame.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            port_frame,
            text=self._t("label_port"),
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 4))

        self.entry_port = ctk.CTkEntry(
            port_frame,
            textvariable=self.port,
            placeholder_text=self._t("placeholder_port"),
            height=40,
            corner_radius=8,
            width=120,
        )
        self.entry_port.pack(side="left")

        # Теки
        self._add_folder_row(
            container,
            self._t("label_send_folder"),
            self.send_folder,
            self._choose_send_folder,
        )
        self._add_folder_row(
            container,
            self._t("label_receive_folder"),
            self.receive_folder,
            self._choose_receive_folder,
        )

        # Пароль
        pwd_frame = ctk.CTkFrame(container, fg_color="transparent")
        pwd_frame.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            pwd_frame,
            text=self._t("label_password"),
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 4))

        self.entry_password = ctk.CTkEntry(
            pwd_frame,
            textvariable=self.password,
            placeholder_text=self._t("placeholder_password"),
            show="•",
            height=40,
            corner_radius=8,
        )
        self.entry_password.pack(fill="x")

        # Авто-відправка
        self.chk_auto = ctk.CTkCheckBox(
            container,
            text=self._t("chk_auto"),
            variable=self.auto_send,
            font=ctk.CTkFont(size=12),
            text_color="#94a3b8",
        )
        self.chk_auto.pack(anchor="w", pady=(0, 18))

        # Кнопка запуску
        self.btn_action = ctk.CTkButton(
            container,
            text=self._t("btn_start"),
            font=ctk.CTkFont(size=16, weight="bold"),
            height=50,
            corner_radius=12,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            command=self._toggle_running,
        )
        self.btn_action.pack(fill="x", pady=(0, 12))

        # Статус
        self.status_label = ctk.CTkLabel(
            container,
            text=self._t("status_ready"),
            font=ctk.CTkFont(size=13),
            text_color="#94a3b8",
        )
        self.status_label.pack(anchor="w", pady=(0, 8))

        # Логи
        ctk.CTkLabel(
            container,
            text="Log / Журнал подій:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#64748b",
        ).pack(anchor="w", pady=(10, 4))

        self.log_text = ctk.CTkTextbox(
            container,
            font=ctk.CTkFont(family="Consolas", size=12),
            text_color="#e2e8f0",
            fg_color="#0f172a",
        )
        self.log_text.pack(fill="both", expand=True)

        # Версія
        ctk.CTkLabel(
            container,
            text=f"v{self._t('version')}",
            font=ctk.CTkFont(size=10, slant="italic"),
            text_color="#64748b",
        ).pack(anchor="e", pady=(8, 0))

    def _add_folder_row(self, parent, label_text, var, callback):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            frame,
            text=label_text,
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#cbd5e1",
        ).pack(anchor="w", pady=(0, 4))

        row = ctk.CTkFrame(frame, fg_color="transparent")
        row.pack(fill="x")

        entry = ctk.CTkEntry(
            row,
            textvariable=var,
            placeholder_text="Folder path…",
            height=40,
            corner_radius=8,
        )
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        btn = ctk.CTkButton(
            row,
            text=self._t("btn_browse"),
            width=110,
            height=40,
            corner_radius=8,
            command=callback,
        )
        btn.pack(side="left")

    # ------------------------------------------------------------------ дії

    def _t(self, key: str) -> str:
        return STRINGS[self.lang].get(key, key)

    def _toggle_mode_fields(self):
        is_client = self.mode.get() == "client"
        state = "normal" if is_client else "disabled"
        self.entry_ip.configure(state=state)

    def _choose_send_folder(self):
        path = filedialog.askdirectory(title="Select send folder")
        if path:
            self.send_folder.set(path)

    def _choose_receive_folder(self):
        path = filedialog.askdirectory(title="Select receive folder")
        if path:
            self.receive_folder.set(path)

    def _toggle_running(self):
        if self.running:
            self._stop()
        else:
            self._start()

    def _start(self):
        if not self.send_folder.get():
            messagebox.showwarning(self._t("dlg_error"), self._t("warn_no_send_folder"))
            return
        if not self.receive_folder.get():
            messagebox.showwarning(self._t("dlg_error"), self._t("warn_no_receive_folder"))
            return

        try:
            port = int(self.port.get())
        except ValueError:
            messagebox.showerror(self._t("dlg_error"), "Invalid port")
            return

        password = self.password.get().strip() or None

        self.peer = TunnelPeer(
            send_folder=self.send_folder.get(),
            receive_folder=self.receive_folder.get(),
            password=password,
            log_callback=self._log,
        )

        if self.mode.get() == "server":
            threading.Thread(
                target=self.peer.start_server, args=(port,), daemon=True
            ).start()
        else:
            threading.Thread(
                target=self.peer.start_client, args=(self.server_ip.get(), port),
                daemon=True,
            ).start()

        self.running = True
        self.btn_action.configure(text=self._t("btn_stop"), fg_color="#059669", hover_color="#047857")
        self.status_label.configure(text=self._t("status_running"), text_color="#34d399")
        self._log(self._t("log_connected"))

    def _stop(self):
        if self.peer:
            self.peer.stop()
            self.peer = None

        self.running = False
        self.btn_action.configure(text=self._t("btn_start"), fg_color="#2563eb", hover_color="#1d4ed8")
        self.status_label.configure(text=self._t("status_stopped"), text_color="#94a3b8")
        self._log(self._t("log_disconnected"))

    def _log(self, message: str) -> None:
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")

    def _on_closing(self):
        if self.running:
            if not messagebox.askyesno(APP_NAME, self._t("confirm_exit")):
                return
            self._stop()
        self.destroy()


def main():
    app = SimpleEncVPN()
    app.mainloop()


if __name__ == "__main__":
    main()
