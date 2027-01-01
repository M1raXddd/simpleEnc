"""Захист програми simpleEnc від зворотної інженерії та модифікації.

Крос-платформенний:
  * Windows — anti-debug (IsDebuggerPresent), anti-tamper (SHA-256 .exe), DEP, dynamic-code mitigation.
  * Linux/macOS — лише anti-tamper (SHA-256 хеш бінарника), якщо можливо.
"""

import ctypes
import hashlib
import os
import sys
import platform

TAMPER_CHECK_BYTES = 64 * 1024  # 64 KB з початку бінарника


def _is_windows() -> bool:
    return platform.system() == "Windows"


def is_debugger_present() -> bool:
    """Перевіряє наявність налагоджувача (тільки Windows)."""
    if not _is_windows():
        return False
    try:
        return bool(ctypes.windll.kernel32.IsDebuggerPresent())
    except Exception:
        return False


def set_process_dep_policy() -> None:
    """Увімкнення DEP (тільки Windows)."""
    if not _is_windows():
        return
    try:
        ctypes.windll.kernel32.SetProcessDEPPolicy(1)
    except Exception:
        pass


def enable_mitigation_policy() -> None:
    """Базові політики уникнення загроз (тільки Windows)."""
    if not _is_windows():
        return
    try:
        ntdll = ctypes.windll.ntdll
        ProcessDynamicCodePolicy = 3
        buffer = ctypes.c_uint32(1)
        ntdll.NtSetInformationProcess(
            ctypes.wintypes.HANDLE(-1),
            ProcessDynamicCodePolicy,
            ctypes.byref(buffer),
            ctypes.sizeof(buffer),
        )
    except Exception:
        pass


def compute_self_hash() -> str:
    """SHA-256 хеш перших TAMPER_CHECK_BYTES власного бінарника/скрипта."""
    if getattr(sys, "frozen", False):
        bin_path = sys.executable
    else:
        bin_path = os.path.abspath(__file__)
    h = hashlib.sha256()
    try:
        with open(bin_path, "rb") as f:
            h.update(f.read(TAMPER_CHECK_BYTES))
    except Exception:
        return ""
    return h.hexdigest()


def verify_integrity() -> bool:
    """Перевіряє цілісність програми. У розробці (.py) завжди True."""
    if not getattr(sys, "frozen", False):
        return True

    bin_dir = os.path.dirname(sys.executable)
    expected_path = os.path.join(bin_dir, ".simpleEnc.hash")
    if not os.path.isfile(expected_path):
        try:
            current = compute_self_hash()
            with open(expected_path, "w") as f:
                f.write(current)
        except Exception:
            pass
        return True

    try:
        with open(expected_path, "r") as f:
            expected = f.read().strip()
        current = compute_self_hash()
        return expected == current
    except Exception:
        return False


def save_expected_hash() -> None:
    """Зберегти поточний хеш як очікуваний (викликати після збирання)."""
    if getattr(sys, "frozen", False):
        bin_path = sys.executable
    else:
        bin_path = os.path.abspath(__file__)
    h = hashlib.sha256()
    with open(bin_path, "rb") as f:
        h.update(f.read(TAMPER_CHECK_BYTES))
    bin_dir = os.path.dirname(bin_path)
    hash_path = os.path.join(bin_dir, ".simpleEnc.hash")
    with open(hash_path, "w") as f:
        f.write(h.hexdigest())


def protect() -> None:
    """Запустити заходи захисту на старті програми."""
    set_process_dep_policy()
    enable_mitigation_policy()

    if is_debugger_present():
        if _is_windows():
            ctypes.windll.user32.MessageBoxW(
                None,
                "Програма виявила налагоджувач. Запуск заборонено.",
                "simpleEnc — захист від взлому",
                0x10,
            )
        sys.exit(1)

    if not verify_integrity():
        if _is_windows():
            ctypes.windll.user32.MessageBoxW(
                None,
                "Цілісність програми пошкоджено. Файл може бути змінено.",
                "simpleEnc — захист від взлому",
                0x10,
            )
        sys.exit(1)