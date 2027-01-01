"""Генерує іконку simpleEnc.ico для додатка."""

from PIL import Image, ImageDraw, ImageFont
import os

# Розміри для .ico (Windows)
SIZES = [16, 32, 48, 64, 128, 256]

# Кольори simpleEnc
BG_COLOR = "#0f172a"        # темний синьо-чорний (згідно з темою додатка)
ACCENT_COLOR = "#38bdf8"    # світло-блакитний (akcent)
LOCK_COLOR = "#94a3b8"      # сіробілий для замочка
TEXT_COLOR = "#ffffff"


def make_icon_image(size: int) -> Image.Image:
    """Створити зображення іконки заданого розміру."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Тіло іконки — заокруглений прямокутник
    pad = size // 8
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=size // 5,
        fill=tuple(int(BG_COLOR[i:i + 2], 16) for i in (1, 3, 5)) + (255,),
    )

    # Замочок у центрі
    lock_w = size // 3
    lock_h = size // 3
    lock_x = (size - lock_w) // 2
    lock_y = size // 3

    # Корпус замочка
    draw.rounded_rectangle(
        [lock_x, lock_y, lock_x + lock_w, lock_y + lock_h],
        radius=lock_w // 6,
        fill=tuple(int(LOCK_COLOR[i:i + 2], 16) for i in (1, 3, 5)) + (200,),
    )

    # Дужка замочка
    shackle_w = lock_w // 2
    shackle_h = lock_h // 3
    shackle_x = lock_x + (lock_w - shackle_w) // 2
    shackle_y = lock_y - shackle_h // 2
    draw.arc(
        [shackle_x, shackle_y, shackle_x + shackle_w, shackle_y + shackle_h],
        start=180,
        end=360,
        fill=tuple(int(LOCK_COLOR[i:i + 2], 16) for i in (1, 3, 5)) + (220,),
        width=max(2, size // 24),
    )

    # Літери "SE" у нижній частині
    try:
        font_size = size // 3
        font = ImageFont.truetype("segoeui.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()

    text = "SE"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]
    text_x = (size - text_w) // 2
    text_y = size - text_h - size // 8

    draw.text(
        (text_x, text_y),
        text,
        font=font,
        fill=tuple(int(ACCENT_COLOR[i:i + 2], 16) for i in (1, 3, 5)) + (255,),
    )

    return img


def main():
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "simpleEnc.ico")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    images = [make_icon_image(s) for s in SIZES]
    images[0].save(
        out_path,
        format="ICO",
        sizes=[(s, s) for s in SIZES],
        append_images=images[1:],
    )
    print(f"Iконка збережена: {out_path}")


if __name__ == "__main__":
    main()