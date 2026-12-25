"""Noktalarla çizilen portre: fotoğrafı 1 bitlik noktalara çevirir ve hareketli SVG katmanını üretir.

Noktaların bir kısmı sırayla </>, { } ve >_ şekillerine akıp portreye geri döner.
sade ve terminal temaları bu katmanı kullanır.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

SOURCE = Path(__file__).resolve().parents[2] / "assets/source/portrait.png"

# Portre ızgarası ve SVG'deki yeri; başka yere koyacak tema katmanı translate ile kaydırır
GRID_W, GRID_H = 302, 340
GRID_X, GRID_Y = 91, 166

TRAVELLERS = 1400
MAX_DOTS = 32000
SEED = 20261023

# Döngü: portre → </> → { } → >_ → portre (saniye)
INTRO = 1.6
TIMES = [0, 3.4, 4.7, 6.7, 8.0, 10.0, 11.3, 13.3, 14.6, 15.2]
LOOP = TIMES[-1]


def num(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def dither(gray: np.ndarray) -> np.ndarray:
    """Yılan sırasıyla (serpentine) Floyd-Steinberg; True = yanan nokta."""
    work = gray.astype(np.float32) / 255.0
    out = np.zeros(work.shape, dtype=bool)
    h, w = work.shape
    for y in range(h):
        step = 1 if y % 2 == 0 else -1
        for x in range(w) if step == 1 else range(w - 1, -1, -1):
            old = work[y, x]
            new = 1.0 if old >= 0.5 else 0.0
            out[y, x] = new > 0
            err = old - new
            if 0 <= x + step < w:
                work[y, x + step] += err * 7 / 16
            if y + 1 < h:
                if 0 <= x - step < w:
                    work[y + 1, x - step] += err * 3 / 16
                work[y + 1, x] += err * 5 / 16
                if 0 <= x + step < w:
                    work[y + 1, x + step] += err * 1 / 16
    return out


def portrait_points(theme: str, rng: np.random.Generator) -> np.ndarray:
    img = Image.open(SOURCE).convert("RGBA").resize((GRID_W, GRID_H), Image.Resampling.LANCZOS)
    alpha = np.asarray(img.getchannel("A"), dtype=np.float32) / 255.0
    subject = alpha > 0.1

    if theme == "dark":
        # Koyu temada açık bölgeler yanar (ışık noktaları)
        lum = np.asarray(ImageOps.grayscale(img.convert("RGB")), dtype=np.float32)
        gray = Image.fromarray(np.uint8(np.clip(lum * alpha, 0, 255)), "L")
        gray = ImageOps.equalize(gray, mask=Image.fromarray(np.uint8(subject * 255), "L"))
        # Beyaz tişört dolu bir blok gibi durmasın: en parlak tonlar biraz kısılır, benekli görünür
        gray = gray.point(lambda v: round(v * 0.86))
    else:
        # Açık temada koyu bölgeler mürekkep gibi basılır
        white = Image.new("RGBA", img.size, "white")
        white.alpha_composite(img)
        gray = ImageOps.autocontrast(ImageOps.grayscale(white.convert("RGB")), cutoff=1)

    gray = ImageEnhance.Contrast(gray).enhance(1.3)
    gray = gray.filter(ImageFilter.UnsharpMask(radius=2, percent=170, threshold=1))
    bits = dither(np.asarray(gray))
    active = (bits if theme == "dark" else ~bits) & subject

    ys, xs = np.where(active)
    pts = np.column_stack((GRID_X + xs, GRID_Y + ys)).astype(np.float32)
    if len(pts) > MAX_DOTS:
        pts = pts[rng.choice(len(pts), MAX_DOTS, replace=False)]
    return pts


def glyph_mask(text: str) -> Image.Image:
    """Kalın monospace yazı tipiyle şekli çizip 280 px'lik kareye ortalar."""
    font = None
    for name in ("consolab.ttf", "DejaVuSansMono-Bold.ttf", "Menlo.ttc"):
        try:
            font = ImageFont.truetype(name, 320)
            break
        except OSError:
            continue
    if font is None:
        raise SystemExit("Kalın bir monospace yazı tipi bulunamadı (Consolas Bold / DejaVu Sans Mono Bold).")

    canvas = Image.new("L", (900, 600), 0)
    ImageDraw.Draw(canvas).text((40, 40), text, font=font, fill=255)
    canvas = canvas.filter(ImageFilter.MaxFilter(11))  # çizgileri kalınlaştır, noktalar dolu görünsün
    glyph = canvas.crop(canvas.getbbox())
    scale = 280 / max(glyph.size)
    glyph = glyph.resize((max(1, round(glyph.width * scale)), max(1, round(glyph.height * scale))))
    box = Image.new("L", (280, 280), 0)
    box.paste(glyph, ((280 - glyph.width) // 2, (280 - glyph.height) // 2))
    return box


def shape_points(text: str, rng: np.random.Generator, count: int) -> np.ndarray:
    ys, xs = np.where(np.asarray(glyph_mask(text)) > 127)
    pick = rng.choice(len(xs), count, replace=len(xs) < count)
    # 280 px'lik kare, portre ızgarasının ortasına oturur
    ox = GRID_X + (GRID_W - 280) / 2
    oy = GRID_Y + (GRID_H - 280) / 2
    return np.column_stack((ox + xs[pick], oy + ys[pick])).astype(np.float32)


def transport(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """Her noktayı toplam yolu en kısa olacak hedefe eşler (Hungarian algoritması)."""
    rows, cols = linear_sum_assignment(cdist(src, dst, "sqeuclidean"))
    ordered = np.empty_like(dst)
    ordered[rows] = dst[cols]
    return ordered


def runs_path(pts: np.ndarray) -> str:
    """Yan yana tek piksellik noktaları yatay çizgi parçalarına birleştirir (daha küçük SVG)."""
    cells = sorted({(int(x), int(y)) for x, y in np.rint(pts)}, key=lambda p: (p[1], p[0]))
    out: list[str] = []
    i = 0
    while i < len(cells):
        x0, y = cells[i]
        x1 = x0
        i += 1
        while i < len(cells) and cells[i][1] == y and cells[i][0] == x1 + 1:
            x1 = cells[i][0]
            i += 1
        out.append(f"M{x0} {y}.5h{x1 - x0 + 1}")
    return "".join(out)


def portrait_layer(theme: str, rng: np.random.Generator, dots: str, travellers: list[str]) -> tuple[str, int]:
    """Portre katmanı ve nokta sayısı. travellers: şekilden şekle akan noktaların renkleri."""
    if not SOURCE.exists():
        raise SystemExit(f"Kaynak fotoğraf yok: {SOURCE}")
    portrait = portrait_points(theme, rng)
    shapes = [shape_points(s, rng, TRAVELLERS) for s in ("</>", "{ }", ">_")]
    key_times = ";".join(f"{v / LOOP:.4f}".rstrip("0").rstrip(".") for v in TIMES)

    n = min(TRAVELLERS, len(portrait))
    src = portrait[rng.choice(len(portrait), n, replace=False)]
    code = transport(src, shapes[0][:n])
    brace = transport(code, shapes[1][:n])
    prompt = transport(brace, shapes[2][:n])
    frames = [src, src, code, code, brace, brace, prompt, prompt, src, src]

    p: list[str] = []
    # Portre 60 gruba bölünür: girişte gruplar karışık sırayla belirir (fotoğraf çiziliyormuş gibi),
    # döngüde her grup hafifçe kayarak söner, şekiller bitince geri gelir.
    groups = 60
    ids = rng.integers(0, groups, size=len(portrait))
    starts = np.empty(groups)
    starts[rng.permutation(groups)] = np.linspace(0.05, 1.1, groups)
    center = np.array([GRID_X + GRID_W / 2, GRID_Y + GRID_H / 2])
    fade = "1;1;0;0;0;0;0;0;1;1"
    for g in range(groups):
        pts = portrait[ids == g]
        if not len(pts):
            continue
        dx, dy = (center - pts.mean(axis=0)) * 0.2 + rng.normal(0, 4, 2)
        moved = f"{num(dx)} {num(dy)}"
        intro_end = starts[g] + 0.5
        p.append(
            f'<path d="{runs_path(pts)}" stroke="{dots}" stroke-width="1">'
            f'<animate attributeName="opacity" dur="{num(intro_end)}s" fill="freeze" '
            f'keyTimes="0;{num(starts[g] / intro_end)};1" values="0;0;1"/>'
            f'<animate attributeName="opacity" begin="{INTRO}s" dur="{LOOP}s" repeatCount="indefinite" '
            f'keyTimes="{key_times}" values="{fade}"/>'
            f'<animateTransform attributeName="transform" type="translate" begin="{INTRO}s" dur="{LOOP}s" '
            f'repeatCount="indefinite" keyTimes="{key_times}" '
            f'values="0 0;0 0;{moved};{moved};0 0;0 0;0 0;0 0;0 0;0 0"/></path>'
        )

    # Gezgin noktalar: portre sönerken görünür olup şekilden şekle akar.
    # Görünürlük bir renkteki bütün noktalarda aynı olduğu için grupta animasyonlanır (dosya küçülür).
    for c, color in enumerate(travellers):
        p.append(
            f'<g fill="{color}" opacity="0"><animate attributeName="opacity" begin="{INTRO}s" dur="{LOOP}s" '
            f'repeatCount="indefinite" keyTimes="{key_times}" values="0;0;1;1;1;1;1;1;0;0"/>'
        )
        for i in range(c, n, len(travellers)):
            values = ";".join(f"{num(f[i, 0])} {num(f[i, 1])}" for f in frames)
            p.append(
                '<path d="M-.9-.9h1.8v1.8h-1.8z">'
                f'<animateTransform attributeName="transform" type="translate" begin="{INTRO}s" dur="{LOOP}s" '
                f'repeatCount="indefinite" keyTimes="{key_times}" values="{values}"/></path>'
            )
        p.append("</g>")
    return "".join(p), len(portrait)
