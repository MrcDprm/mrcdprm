"""Yazıyı Onest yazı tipiyle SVG çizgisine çevirir.

README'deki SVG'ler dışarıdan yazı tipi yükleyemez; harfler çizgi olarak gömülünce her cihazda aynı görünür.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import Any

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

FONTS = Path(__file__).resolve().parents[2] / "assets/source/fonts"


@cache
def fonts(weight: int) -> list[Any]:
    """Aynı kalınlıkta iki dosya: temel Latin ve ı, ş, ğ gibi harflerin olduğu genişletilmiş Latin."""
    return [instantiateVariableFont(TTFont(FONTS / f"onest-{part}.woff2"), {"wght": weight})
            for part in ("latin", "latin-ext")]


def text(s: str, x: float, y: float, size: float, weight: int, fill: str, track: float = 0) -> str:
    """Taban çizgisi y olan, x'ten başlayan yazı. track: harf aralığı, yazı boyutunun oranı olarak."""
    out: list[str] = []
    for ch in s:
        font = next((f for f in fonts(weight) if ord(ch) in f.getBestCmap()), None)
        if font is None:
            raise SystemExit(f"Yazı tipinde olmayan harf: {ch}")
        glyph = font.getBestCmap()[ord(ch)]
        scale = size / font["head"].unitsPerEm
        glyphs = font.getGlyphSet()
        pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        glyphs[glyph].draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
        out.append(pen.getCommands())
        x += font["hmtx"][glyph][0] * scale + track * size
    return f'<path fill="{fill}" d="{"".join(out)}"/>'
