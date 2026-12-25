"""sade teması: çerçevesiz zeminde büyük ad ve noktalı portre; şekilden şekle akan noktalar renkli."""

from __future__ import annotations

import numpy as np

from lettering import text
from portrait import GRID_H, GRID_W, GRID_X, GRID_Y, SEED, portrait_layer

W, H = 1200, 380
# Portrenin sol üst köşesi
PX, PY = 846, 20

# travellers: README'deki iletişim rozetlerinin renkleri, koyu zeminde bir ton açık
PALETTE: dict[str, dict[str, str]] = {
    "dark": {"ink": "#f0f4fa", "soft": "#a6b1c2", "line": "#3d4756", "dots": "#dfe7f2",
             "travellers": "#4c9bf5 #2cc5ae #ff7a5c #a57bff"},
    "light": {"ink": "#0f1728", "soft": "#4b5872", "line": "#c3ccd9", "dots": "#1d2638",
              "travellers": "#0a66c2 #0f9d8a #e8492e #7a3ff2"},
}


def corners(x: int, y: int, w: int, h: int, color: str) -> str:
    """Portrenin dört köşesine ince köşe işaretleri."""
    a = 16
    return (f'<path fill="none" stroke="{color}" stroke-width="2" d="M{x} {y + a}V{y}h{a}M{x + w - a} {y}h{a}v{a}'
            f'M{x + w} {y + h - a}v{a}h-{a}M{x + a} {y + h}h-{a}v-{a}"/>')


def banner(mode: str) -> str:
    t = PALETTE[mode]
    rng = np.random.default_rng(SEED + list(PALETTE).index(mode))
    layer, _ = portrait_layer(mode, rng, t["dots"], t["travellers"].split())
    return "".join([
        (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        'role="img" aria-labelledby="t d"><title id="t">Miraç Deprem, full-stack software developer</title>'
        '<desc id="d">A dot-drawn portrait whose dots flow into code symbols and back.</desc>'),
        text("Miraç", 0, 150, 138, 800, t["ink"], -0.04),
        text("Deprem", 0, 276, 138, 800, t["ink"], -0.04),
        text("Full-stack software developer", 5, 346, 36, 500, t["soft"], -0.005),
        corners(PX - 22, PY - 12, GRID_W + 44, GRID_H + 24, t["line"]),
        f'<g transform="translate({PX - GRID_X} {PY - GRID_Y})" shape-rendering="crispEdges">{layer}</g>',
        "</svg>",
    ])
