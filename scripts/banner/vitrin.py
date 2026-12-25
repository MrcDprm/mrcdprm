"""vitrin teması: kobalt zeminde ad, sağda iki sütunda ters yönlere akan gerçek proje ekranları."""

from __future__ import annotations

import base64
from pathlib import Path

from lettering import text

SHOTS = Path(__file__).resolve().parents[2] / "assets/source/vitrin"

W, H = 1200, 480
TILE_W, TILE_H, GAP = 304, 171, 16
BG, INK, SOFT = "#1437d6", "#ffffff", "#c9d6ff"


def column(side: str, x: int, y: int) -> tuple[str, int]:
    """Bir ekran sütunu ve boyu. Sütun iki kez çizilir; bir boy kayınca döngü dikişsiz başa döner."""
    files = sorted(SHOTS.glob(f"{side}-*.jpg"))
    if not files:
        raise SystemExit(f"Ekran görüntüsü yok: {SHOTS}/{side}-*.jpg")
    step = TILE_H + GAP
    length = step * len(files)
    tiles = "".join(
        f'<g transform="translate(0 {i * step})"><image clip-path="url(#r)" width="{TILE_W}" height="{TILE_H}" '
        f'href="data:image/jpeg;base64,{base64.b64encode(f.read_bytes()).decode()}"/></g>'
        for i, f in enumerate(files)
    )
    return (f'<g transform="translate({x} {y})"><g class="{side}"><g id="{side}">{tiles}</g>'
            f'<use href="#{side}" y="{length}"/></g></g>'), length


def banner(mode: str) -> str:
    # Kobalt zemin iki görünümde de aynı durur
    left, left_len = column("sol", 552, -60)
    right, right_len = column("sag", 872, 0)
    return "".join([
        (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">'
        "<title>Miraç Deprem, full-stack software developer</title>"),
        ("<style>.sol{animation:sol 70s linear infinite}.sag{animation:sag 70s linear infinite}"
        f"@keyframes sol{{to{{transform:translateY(-{left_len}px)}}}}"
        f"@keyframes sag{{from{{transform:translateY(-{right_len}px)}}}}"
        "@media(prefers-reduced-motion:reduce){.sol,.sag{animation:none}}</style>"),
        (f'<defs><clipPath id="w"><rect width="{W}" height="{H}" rx="20"/></clipPath>'
        f'<clipPath id="r"><rect width="{TILE_W}" height="{TILE_H}" rx="10"/></clipPath></defs>'),
        f'<g clip-path="url(#w)"><rect width="{W}" height="{H}" fill="{BG}"/>{left}{right}</g>',
        text("Miraç", 56, 140, 104, 800, INK, -0.035),
        text("Deprem", 56, 254, 104, 800, INK, -0.035),
        text("Full-stack software developer", 60, 318, 30, 600, INK, -0.01),
        text("Web, iPhone and desktop apps,", 60, 364, 25, 400, SOFT),
        text("designed, built and shipped.", 60, 396, 25, 400, SOFT),
        "</svg>",
    ])
