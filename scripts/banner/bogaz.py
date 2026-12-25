"""bogaz teması: köprü, yalılar, erguvanlar ve geçen bir vapur; açık görünümde gündüz, koyu görünümde akşam."""

from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass

from lettering import text

W, H = 1200, 480
SHORE = 352  # kıyı çizgisi
SEED = 7


@dataclass(frozen=True)
class Scene:
    sky: tuple[tuple[float, str], ...]
    sea: tuple[tuple[float, str], ...]
    sun: str
    sun_r: int
    hills: tuple[str, str, str]
    trees: tuple[str, ...]
    judas: tuple[str, ...]  # erguvan
    steel: str
    houses: tuple[str, ...]
    roof: str
    window: str
    glint: str
    hull: str
    cabin: str
    ferry_window: str
    gull: str
    ink: str
    soft: str
    lights: bool


SCENES = {
    "light": Scene(
        sky=((0, "#7CCBEA"), (0.72, "#D8F0F3")), sea=((0, "#1C93AC"), (1, "#0B5F80")),
        sun="#FFF3C4", sun_r=34, hills=("#8FC3CE", "#5FA6A6", "#2F7F68"),
        trees=("#2F7F68", "#3B8F6C", "#27705E"), judas=("#D9417F", "#E8649A", "#C22E6C"), steel="#4C6A7C",
        houses=("#FFF6E6", "#F2B8A0", "#F7DE9C", "#E6EEF0", "#C8573F"), roof="#A4462F", window="#3C6373",
        glint="#BFEAF0", hull="#1D3A4C", cabin="#FFFFFF", ferry_window="#2C6D88", gull="#FFFFFF",
        ink="#0B2F45", soft="#12465F", lights=False),
    "dark": Scene(
        sky=((0, "#0E2A47"), (0.5, "#245A7A"), (0.74, "#E9967F")), sea=((0, "#2B6E8A"), (1, "#0A2C47")),
        sun="#FDF3D7", sun_r=26, hills=("#4A6F88", "#2C5672", "#173F4C"),
        trees=("#173F4C", "#1D4C54", "#123541"), judas=("#C93C78", "#DE5C92", "#A92B63"), steel="#0F2B40",
        houses=("#D9CDBE", "#C08D80", "#C7AE7E", "#A8B4BC", "#9A4738"), roof="#5B2B25", window="#FFDF8E",
        glint="#F6B9A2", hull="#0B1E2C", cabin="#EEF3F5", ferry_window="#FFD676", gull="#DCE9F0",
        ink="#FFFFFF", soft="#CFE4F0", lights=True),
}

STYLE = (
    "<style>.ferry{animation:f 80s linear infinite}@keyframes f{from{transform:translateX(-240px)}"
    "to{transform:translateX(1240px)}}.s0{animation:s 7s ease-in-out infinite alternate}"
    ".s1{animation:s 9s ease-in-out infinite alternate-reverse}@keyframes s{from{transform:translateX(-14px)}"
    "to{transform:translateX(14px)}}.g0{animation:g 11s ease-in-out infinite alternate}"
    ".g1{animation:g 14s ease-in-out infinite alternate-reverse}@keyframes g{from{transform:translate(-18px,4px)}"
    "to{transform:translate(22px,-8px)}}@media(prefers-reduced-motion:reduce){*{animation:none!important}"
    ".ferry{transform:translateX(640px)}}</style>"
)


def gradient(name: str, stops: tuple[tuple[float, str], ...]) -> str:
    inner = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="{name}" x2="0" y2="1">{inner}</linearGradient>'


def ridge(y: int, amp: int, seed: int, step: int, color: str) -> str:
    """Soldan sağa yumuşak dalgalanan bir tepe çizgisi."""
    r = random.Random(seed)
    pts = [(x, y + r.uniform(-amp, amp)) for x in range(-60, W + 121, step)]
    d = f"M-60 {H}L{pts[0][0]} {pts[0][1]:.0f}"
    for (x0, y0), (x1, y1) in itertools.pairwise(pts):
        mid = (x0 + x1) / 2
        d += f"C{mid:.0f} {y0:.0f} {mid:.0f} {y1:.0f} {x1} {y1:.0f}"
    return f'<path d="{d}L{W + 120} {H}Z" fill="{color}"/>'


def bridge(k: Scene) -> str:
    x0, x1, deck, top = 690, 1010, 300, 196

    def cable(x: float) -> float:
        # Ana halat iki ayağın arasında parabol çizer
        return (deck - 10) - (deck - 10 - top) * (2 * (x - x0) / (x1 - x0) - 1) ** 2

    hangers = "".join(f"M{x} {cable(x):.0f}V{deck}" for x in range(x0 + 14, x1, 14))
    main = "".join(f"L{x} {cable(x):.1f}" for x in range(x0, x1 + 1, 8))
    out = [(f'<g fill="none" stroke="{k.steel}"><path d="{hangers}"/>'
           f'<path stroke-width="3" d="M{x0 - 190} {deck}L{x0} {top}{main}L{x1 + 190} {deck}"/>'
           f'<path stroke-width="6" d="M480 {deck + 2}H1200"/></g>')]
    for x in (x0, x1):
        out.append(f'<path fill="{k.steel}" d="M{x - 11} {SHORE}V{top - 4}h5V{SHORE}zM{x + 6} {SHORE}V{top - 4}h5'
                   f'V{SHORE}zM{x - 11} {top + 4}h22v5h-22zM{x - 11} {top + 48}h22v5h-22z"/>')
    if k.lights:
        out += [f'<circle cx="{x}" cy="{cable(x):.0f}" r="2.2" fill="#FFE9B8"/>' for x in range(x0, x1 + 1, 16)]
    return "".join(out)


def shore(k: Scene, r: random.Random) -> str:
    """Yakın kıyı: ağaçlar, erguvan kümeleri ve yalılar."""
    out: list[str] = []
    for _ in range(150):
        x, y, q = r.uniform(-10, W + 10), r.uniform(312, 342), r.uniform(8, 17)
        out.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{q:.0f}" ry="{q * .8:.0f}" fill="{r.choice(k.trees)}"/>')
    for cx in (70, 150, 560, 615, 655, 1050, 1120, 1175):
        for _ in range(26):
            a, d = r.uniform(0, 2 * math.pi), math.sqrt(r.random())
            out.append(f'<circle cx="{cx + math.cos(a) * d * 32:.0f}" cy="{322 + math.sin(a) * d * 19:.0f}" '
                       f'r="{r.uniform(4, 9):.1f}" fill="{r.choice(k.judas)}"/>')
    x0 = 210
    while x0 < 520:
        w, h = r.choice((26, 32, 38)), r.choice((20, 26, 30))
        top = SHORE - h
        out.append(f'<path d="M{x0 - 3} {top}L{x0 + w / 2} {top - 11}L{x0 + w + 3} {top}z" fill="{k.roof}"/>'
                   f'<rect x="{x0}" y="{top}" width="{w}" height="{h}" fill="{r.choice(k.houses)}"/>')
        out += [f'<rect x="{wx}" y="{wy}" width="4" height="6" fill="{k.window}"/>'
                for wx in range(x0 + 4, x0 + w - 4, 8) for wy in range(top + 5, SHORE - 7, 11)]
        x0 += w + r.choice((3, 8, 16))
    return "".join(out)


def water(k: Scene, r: random.Random) -> str:
    out = [f'<rect y="{SHORE}" width="{W}" height="{H - SHORE}" fill="url(#sea)"/>']
    for n in range(4):
        d = "".join(f"M{r.uniform(0, W):.0f} {SHORE + 10 + n * 30 + r.uniform(0, 24):.0f}h{r.uniform(20, 90):.0f}"
                    for _ in range(16))
        out.append(f'<path class="s{n % 2}" d="{d}" stroke="{k.glint}" stroke-width="{1.5 + n * .5}" '
                   f'stroke-linecap="round" opacity="{.35 + .1 * n:.2f}"/>')
    return "".join(out)


def ferry(k: Scene) -> str:
    lower = "".join(f'<rect x="{x}" y="3" width="10" height="8" rx="1"/>' for x in range(18, 190, 16))
    upper = "".join(f'<rect x="{x}" y="-15" width="9" height="8" rx="1"/>' for x in range(34, 160, 15))
    return (f'<g class="ferry"><g transform="translate(0 392)">'
            f'<path d="M-14 22h232c-6 14-12 20-22 20H8C-4 42-10 34-14 22z" fill="{k.hull}"/>'
            f'<path d="M-10 22h224v-5H-10z" fill="#E8542F"/>'
            f'<path d="M8 17V-2h188l10 19zM26-2v-18h140l12 18zM128-20v-15h30l8 15z" fill="{k.cabin}"/>'
            f'<path d="M80-20l3-28h22l3 28z" fill="#E8542F"/><path d="M82-41h24l-.8-7H83z" fill="{k.hull}"/>'
            f'<g fill="{k.ferry_window}">{lower}{upper}<rect x="134" y="-31" width="20" height="7"/></g></g></g>')


def gull(k: Scene, x: int, y: int, s: float, cls: str) -> str:
    return (f'<path class="{cls}" d="M{x - 16 * s:.1f} {y - 5 * s:.1f}q{8 * s:.1f} {-9 * s:.1f} {16 * s:.1f} {5 * s:.1f}'
            f'q{8 * s:.1f} {-14 * s:.1f} {16 * s:.1f} {-5 * s:.1f}" fill="none" stroke="{k.gull}" '
            f'stroke-width="{2.6 * s:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')


def banner(mode: str) -> str:
    k, r = SCENES[mode], random.Random(SEED)
    return "".join([
        (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">'
        f"<title>Miraç Deprem, full-stack software developer</title>{STYLE}"),
        f'<defs><clipPath id="w"><rect width="{W}" height="{H}" rx="20"/></clipPath>',
        gradient("sky", k.sky), gradient("sea", k.sea), '</defs><g clip-path="url(#w)">',
        f'<rect width="{W}" height="{H}" fill="url(#sky)"/>',
        f'<circle cx="1070" cy="84" r="{k.sun_r}" fill="{k.sun}"/>',
        ridge(268, 16, 3, 150, k.hills[0]), ridge(296, 18, 11, 130, k.hills[1]), bridge(k),
        ridge(330, 10, 5, 90, k.hills[2]), shore(k, r), water(k, r), ferry(k),
        gull(k, 760, 96, 1, "g0"), gull(k, 830, 132, .7, "g1"), gull(k, 940, 84, .8, "g0"), gull(k, 620, 196, .6, "g1"),
        "</g>",
        text("Miraç Deprem", 56, 122, 92, 800, k.ink, -0.035),
        text("Full-stack software developer", 60, 184, 31, 600, k.ink, -0.01),
        text("Web, iPhone and desktop apps", 60, 224, 25, 500, k.soft),
        "</svg>",
    ])
