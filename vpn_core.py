"""Мережеве ядро simpleEnc VPN — TCP-тунел для передачі файлів між двома ПК.

Клас TunnelPeer працює або як сервер (чекає з'єднання), або як клієнт
(ід ноє з'єднання). Обидві боки можуть одночасно надсилати та отримувати файли.
"""

import os
import time
import socket
import threading

from tunnel_protocol import (
    make_packet,
    parse_header,
    compute_checksum,
    verify_checksum,
    ACK,
    NAK,
    FLAG_ENCRYPTED,
    FLAG_NO_PASSWORD,
)
from tunnel_crypto import encrypt_to_bytes, decrypt_from_bytes


class TunnelPeer:
    """Одна точка з'єднання (клієнт або сервер)."""

    def __init__(self, send_folder: str, receive_folder: str,
                 password: str | None = None, log_callback=None):
        self.send_folder = send_folder
        self.receive_folder = receive_folder
        self.password = password
        self.log = log_callback or print

        self.sock: socket.socket | None = None
        self.running = False
        self.send_lock = threading.Lock()

        # Відслідковування вже відправлених файлів (щоб не надсилати повторно)
        self.sent_files: set[str] = set()

    # ------------------------------------------------------------------ запуск

    def start_server(self, port: int) -> None:
        """Запустити у ролі сервера: слухати порт та чекати одного кlijenta."""
        self.running = True
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("0.0.0.0", port))
        server.listen(1)
        self.log(f"Сервер слухає порт {port}...")

        conn, addr = server.accept()
        self.log(f"Підключено від {addr[0]}:{addr[1]}")
        server.close()
        self.sock = conn

        self._start_threads()

    def start_client(self, host: str, port: int) -> None:
        """Запустити у ролі клієнта: ід ноє з'єднання до сервера."""
        self.running = True
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((host, port))
        self.log(f"Підключено до {host}:{port}")
        self._start_threads()

    def _start_threads(self) -> None:
        threading.Thread(target=self._receive_loop, daemon=True).start()
        threading.Thread(target=self._send_loop, daemon=True).start()

    # ------------------------------------------------------------------ надсилання

    def _send_loop(self) -> None:
        """Перодично сканувати send_folder і надсилати нові файли."""
        while self.running:
            try:
                if not os.path.isdir(self.send_folder):
                    time.sleep(2)
                    continue

                files = sorted(os.listdir(self.send_folder))
                for fname in files:
                    if not self.running:
                        break
                    fpath = os.path.join(self.send_folder, fname)
                    if not os.path.isfile(fpath):
                        continue
                    if fname in self.sent_files:
                        continue
                    self._send_file(fpath, fname)
            except Exception as exc:
                self.log(f"Помилка сканування папки відправки: {exc}")
            time.sleep(2)

    def _send_file(self, fpath: str, fname: str) -> None:
        """Зашифрувати і надіслати один файл, потім почекати ACK."""
        name_bytes = fname.encode("utf-8")

        try:
            data = encrypt_to_bytes(fpath, self.password)
        except Exception as exc:
            self.log(f"Помилка шифрування {fname}: {exc}")
            return

        checksum = compute_checksum(data)
        flags = FLAG_ENCRYPTED if self.password else FLAG_NO_PASSWORD

        packet = make_packet(flags, name_bytes, data, checksum)

        with self.send_lock:
            try:
                self.sock.sendall(packet)
                # Очікуємо ACK / NAK
                resp = self._recv_exact(1)
                if resp and resp[0] == ACK:
                    self.log(f"Відправлено: {fname}")
                    self.sent_files.add(fname)
                else:
                    self.log(f"Сервер відхилив файл: {fname}")
            except Exception as exc:
                self.log(f"Помилка відправлення {fname}: {exc}")

    # ------------------------------------------------------------------ приймання

    def _receive_loop(self) -> None:
        """Читати потік, розбирати пакети файлів і розшифровувати."""
        buf = b""

        while self.running:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    self.log("З'єднання закрито іншою стороною")
                    break
                buf += chunk

                while True:
                    parsed = parse_header(buf)
                    if parsed is None:
                        break  # недостатньо даних для заголовка

                    flags, name, data_size, checksum, consumed = parsed
                    total_needed = consumed + data_size
                    if len(buf) < total_needed:
                        break  # дані файла ще не прийшли повністю

                    data = buf[consumed:consumed + data_size]
                    buf = buf[total_needed:]

                    # Перевірка контрольної суми ще до розшифрування
                    if not verify_checksum(data, checksum):
                        self.log(f"Контрольна сума не співпала: {name.decode('utf-8', errors='replace')}")
                        self._send_byte(NAK)
                        continue

                    # Розшифрування у папку прийняття
                    out_name = name.decode("utf-8", errors="replace")
                    out_path = os.path.join(self.receive_folder, out_name)

                    try:
                        decrypt_from_bytes(data, out_path, self.password)
                        self.log(f"Отримано: {out_name}")
                        self._send_byte(ACK)
                    except Exception as exc:
                        self.log(f"Помилка розшифрування {out_name}: {exc}")
                        self._send_byte(NAK)

            except Exception as exc:
                self.log(f"Помилка приймання даних: {exc}")
                break

    def _send_byte(self, value: int) -> None:
        """Надіслати один байт (ACK або NAK)."""
        with self.send_lock:
            try:
                if self.sock:
                    self.sock.sendall(bytes([value]))
            except OSError:
                pass

    def _recv_exact(self, n: int) -> bytes | None:
        """Прочитати точно n байт з сокета."""
        data = b""
        while len(data) < n:
            try:
                chunk = self.sock.recv(n - len(data))
            except OSError:
                return None
            if not chunk:
                return None
            data += chunk
        return data

    # ------------------------------------------------------------------ управління

    def stop(self) -> None:
        """Зупинити роботу peers."""
        self.running = False
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None
