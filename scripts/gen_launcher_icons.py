#!/usr/bin/env python3
"""Genera mipmaps / adaptive / ic_stat desde MyCar_logo_aprobado."""
from __future__ import annotations

import os
from PIL import Image, ImageOps, ImageFilter

SRC = r"C:\Users\3795f\.cursor\projects\c-Proyectos-MyCarEquipo1-talleres-apk\assets\image-ddc5cdca-8c32-472a-9185-23840235e0af.jpg"
BRAND = r"C:\Proyectos\MyCarEquipo1-talleres-apk\branding"
RES = r"C:\Proyectos\MyCarEquipo1-talleres-apk\android\app\src\main\res"


def fit_on_canvas(src_img: Image.Image, size: int, scale: float = 0.72, bg=None) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), bg if bg else (0, 0, 0, 0))
    target = max(1, int(size * scale))
    fitted = ImageOps.contain(src_img, (target, target), Image.Resampling.LANCZOS)
    x = (size - fitted.width) // 2
    y = (size - fitted.height) // 2
    canvas.alpha_composite(fitted, (x, y))
    return canvas


def main() -> None:
    os.makedirs(BRAND, exist_ok=True)
    img = Image.open(SRC).convert("RGBA")
    approved = os.path.join(BRAND, "MyCar_logo_aprobado.png")
    img.save(approved, "PNG")
    print("approved", img.size)

    samples = [img.getpixel((img.width // 2, y)) for y in (10, 20, 30, 40)]
    bg_color = max(samples, key=lambda c: c[2] - c[0])
    bg_rgb = (bg_color[0], bg_color[1], bg_color[2], 255)
    print("bg", bg_rgb)

    # Monochrome silhouette (content vs deep-blue background)
    pixels = img.load()
    mono = Image.new("RGBA", img.size, (0, 0, 0, 0))
    mp = mono.load()
    br, bgc, bb = bg_rgb[0], bg_rgb[1], bg_rgb[2]
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = pixels[x, y]
            if a < 20:
                continue
            diff = abs(r - br) + abs(g - bgc) + abs(b - bb)
            if diff > 40:
                mp[x, y] = (255, 255, 255, 255)
    mono = mono.filter(ImageFilter.MinFilter(3))

    drawable = os.path.join(RES, "drawable")
    os.makedirs(drawable, exist_ok=True)
    fit_on_canvas(img, 1080, scale=0.78, bg=(0, 0, 0, 0)).save(
        os.path.join(drawable, "ic_launcher_foreground.png")
    )
    Image.new("RGBA", (1080, 1080), bg_rgb).save(
        os.path.join(drawable, "ic_launcher_background.png")
    )
    fit_on_canvas(mono, 1080, scale=0.78, bg=(0, 0, 0, 0)).save(
        os.path.join(drawable, "ic_launcher_monochrome.png")
    )

    legacy = {
        "mipmap-mdpi": 48,
        "mipmap-hdpi": 72,
        "mipmap-xhdpi": 96,
        "mipmap-xxhdpi": 144,
        "mipmap-xxxhdpi": 192,
    }
    for folder, size in legacy.items():
        out_dir = os.path.join(RES, folder)
        os.makedirs(out_dir, exist_ok=True)
        # Contener casi completo para no recortar "MyCar"
        icon = fit_on_canvas(img, size, scale=0.98, bg=bg_rgb)
        icon.save(os.path.join(out_dir, "ic_launcher.webp"), "WEBP", quality=92)
        icon.save(os.path.join(out_dir, "ic_launcher_round.webp"), "WEBP", quality=92)
        print("legacy", folder, size)

    for folder, size in {
        "drawable-mdpi": 24,
        "drawable-hdpi": 36,
        "drawable-xhdpi": 48,
        "drawable-xxhdpi": 72,
        "drawable-xxxhdpi": 96,
    }.items():
        d = os.path.join(RES, folder)
        os.makedirs(d, exist_ok=True)
        fit_on_canvas(mono, size, scale=0.92, bg=(0, 0, 0, 0)).save(
            os.path.join(d, "ic_stat_mycar.png")
        )

    print("DONE")


if __name__ == "__main__":
    main()
