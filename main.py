"""Точка входу програми simpleEnc — шифрування файлів."""

import sys
import os

# Додаємо поточну директорію до шляху, щоб importer бачив модулі
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Запуск захисту від взлому (anti-debug, anti-tamper)
from protection import protect
protect()

from gui import SimpleEncApp


def main():
    app = SimpleEncApp()
    app.mainloop()


if __name__ == "__main__":
    main()