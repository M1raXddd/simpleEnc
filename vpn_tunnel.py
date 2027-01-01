"""simpleEnc VPN — точка входу.

Запускає графічний інтерфейс для зашифрованої передачі файлів між двома ПК
через TCP-тунел (AES-256-GCM через crypto.py simpleEnc).

Використання:
    python vpn_tunnel.py
"""

from vpn_gui import main


if __name__ == "__main__":
    main()
