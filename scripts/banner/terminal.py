"""terminal teması: Gece Şehri renklerinde terminal penceresi, noktalı portre, bilgi paneli ve İstanbul silüeti."""

from __future__ import annotations

import html

import numpy as np

from portrait import GRID_H, GRID_W, SEED, num, portrait_layer

W, H = 1200, 640
MONO = "ui-monospace,SFMono-Regular,Consolas,'Cascadia Mono',monospace"

# Gece Şehri paleti (portfolio/app/globals.css içindeki --c-* değerleri)
PALETTE = {
    "dark": {
        "bg": "#0b0f15", "surface": "#131a25", "elevated": "#1b2432",
        "line": "#293444", "ink": "#eceff4", "muted": "#9ca7b8",
        "subtle": "#6b788b", "accent": "#f5c77e", "dots": "#f5c77e",
        "keyword": "#c792ea", "string": "#c3e88d", "prop": "#82aaff",
        "city": "#1f2938",
    },
    "light": {
        "bg": "#dee4ec", "surface": "#ecf0f5", "elevated": "#e5eaf1",
        "line": "#c4cdd9", "ink": "#161e2e", "muted": "#485468",
        "subtle": "#68758a", "accent": "#a64d0a", "dots": "#1d2638",
        "keyword": "#763ad0", "string": "#1e6e3c", "prop": "#2450be",
        "city": "#cfd7e2",
    },
}

# Sağ panel satırları: (grup, anahtar, değer). Grup rengi sözdizimi renklerinden gelir.
ROWS = [
    ("user", "name", "Miraç Deprem"),
    ("user", "role", "Full-stack Software Developer"),
    ("user", "location", "Istanbul, Türkiye"),
    ("user", "education", "BSc Computer Engineering · 2026"),
    ("user", "status", "Open to full-stack roles and freelance work"),
    ("work", "internships", "Çetin Group · Atia Software"),
    ("stack", "languages", "C# · Go · TypeScript · Python · C++"),
    ("stack", "web", "React · Next.js · ASP.NET Core · Node.js"),
    ("stack", "apps", "React Native · Expo · Flutter · Qt · JavaFX"),
    ("stack", "data", "PostgreSQL · SQLite · Redis"),
    ("stack", "ai", "LLM APIs · RAG · MCP · ONNX"),
    ("pub", "paper", "Cipher · IJANA 2026"),
    ("link", "site", "miracdeprem.com"),
    ("link", "linkedin", "/in/miracdeprem"),
    ("link", "github", "MrcDprm"),
]
GROUP_COLOR = {"user": "prop", "work": "accent", "stack": "keyword", "pub": "accent", "link": "string"}


def text_w(text: str, size: float) -> float:
    # Monospace yazıda karakter genişliği ~0.6 em; textLength ile sabitlenir
    return len(text) * size * 0.6


# ---------------------------------------------------------------- silüet


def skyline(t: dict[str, str], rng: np.random.Generator) -> str:
    """Pencerenin altına ince bir İstanbul silüeti: binalar, cami, Galata Kulesi, yanan pencereler."""
    base, left, right = 628, 14, 1186
    parts = [f'<g fill="{t["city"]}">']
    windows: list[str] = []
    x = left
    while x < right:
        w = int(rng.integers(14, 34))
        if (x + w > 272 and x < 308) or (x + w > 840 and x < 940):  # anıtlar için boşluk
            x += 8
            continue
        h = int(rng.integers(10, 34))
        parts.append(f'<rect x="{x}" y="{base - h}" width="{w}" height="{h}"/>')
        for wy in range(base - h + 5, base - 4, 7):
            for wx in range(x + 3, x + w - 3, 6):
                if rng.random() < 0.13:
                    blink = ""
                    if rng.random() < 0.3:
                        d = num(5 + rng.random() * 7)
                        blink = (f'<animate attributeName="opacity" values="1;1;.15;1" keyTimes="0;.6;.75;1" '
                                 f'dur="{d}s" begin="{num(rng.random() * 6)}s" repeatCount="indefinite"/>')
                    windows.append(f'<rect x="{wx}" y="{wy}" width="2" height="3" '
                                   f'opacity="{num(0.45 + rng.random() * 0.5)}">{blink}</rect>')
        x += w + int(rng.integers(0, 3))

    # Galata Kulesi
    cx = 290
    parts.append(f'<rect x="{cx - 6}" y="{base - 52}" width="12" height="52"/>'
                 f'<rect x="{cx - 8}" y="{base - 58}" width="16" height="6"/>'
                 f'<polygon points="{cx - 7},{base - 58} {cx + 7},{base - 58} {cx},{base - 78}"/>')
    windows.append(f'<rect x="{cx - 5}" y="{base - 57}" width="2" height="3"/>'
                   f'<rect x="{cx - 1}" y="{base - 57}" width="2" height="3"/>'
                   f'<rect x="{cx + 3}" y="{base - 57}" width="2" height="3"/>')

    # Cami: kubbe, yarım kubbeler, dört minare
    cx, s = 890, 0.3
    parts.append(f'<rect x="{num(cx - 95 * s)}" y="{num(base - 40 * s)}" width="{num(190 * s)}" height="{num(40 * s)}"/>'
                 f'<path d="M{num(cx - 70 * s)} {num(base - 40 * s)}A{num(70 * s)} {num(62 * s)} 0 0 1 '
                 f'{num(cx + 70 * s)} {num(base - 40 * s)}Z"/>'
                 f'<path d="M{num(cx - 110 * s)} {num(base - 20 * s)}A{num(34 * s)} {num(30 * s)} 0 0 1 '
                 f'{num(cx - 42 * s)} {num(base - 20 * s)}Z"/>'
                 f'<path d="M{num(cx + 42 * s)} {num(base - 20 * s)}A{num(34 * s)} {num(30 * s)} 0 0 1 '
                 f'{num(cx + 110 * s)} {num(base - 20 * s)}Z"/>')
    for mx in (cx - 125 * s, cx - 100 * s, cx + 100 * s, cx + 125 * s):
        parts.append(f'<rect x="{num(mx - 1.2)}" y="{num(base - 170 * s)}" width="2.4" height="{num(170 * s)}"/>'
                     f'<polygon points="{num(mx - 1.2)},{num(base - 170 * s)} {num(mx + 1.2)},'
                     f'{num(base - 170 * s)} {num(mx)},{num(base - 196 * s)}"/>')
    parts.append("</g>")
    parts.append(f'<g fill="{t["accent"]}">{"".join(windows)}</g>')
    return "".join(parts)


def banner(mode: str) -> str:
    t = PALETTE[mode]
    # Tohum sabit: aynı fotoğraf her üretimde aynı noktaları verir
    rng = np.random.default_rng(SEED + list(PALETTE).index(mode))
    layer, point_count = portrait_layer(mode, rng, t["dots"], [t["dots"]])

    p: list[str] = [
        (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         'role="img" aria-labelledby="t d">'),
        '<title id="t">Miraç Deprem · Full-stack Software Developer</title>',
        ('<desc id="d">Animated terminal profile: a dithered portrait whose dots flow into code symbols, '
         'a system info panel and an Istanbul skyline.</desc>'),
        "<defs>",
        f'<clipPath id="win"><rect x="12" y="12" width="{W - 24}" height="{H - 24}" rx="14"/></clipPath>',
        '<clipPath id="vis"><rect x="44" y="116" width="396" height="426" rx="4"/></clipPath>',
        "</defs>",
        f'<rect width="{W}" height="{H}" rx="18" fill="{t["bg"]}"/>',
        f'<rect x="12" y="12" width="{W - 24}" height="{H - 24}" rx="14" fill="{t["surface"]}" stroke="{t["line"]}"/>',
        f'<path d="M12 60H{W - 12}" stroke="{t["line"]}"/>',
        # Pencere düğmeleri: amber ışık + iki sönük
        (f'<circle cx="36" cy="36" r="6" fill="{t["accent"]}"/>'
         f'<circle cx="56" cy="36" r="6" fill="{t["line"]}"/><circle cx="76" cy="36" r="6" fill="{t["line"]}"/>'),
        (f'<text x="{W / 2}" y="41" text-anchor="middle" fill="{t["muted"]}" font-family="{MONO}" '
         'font-size="13" letter-spacing=".4">mirac@istanbul: ~ $ ./whoami --live</text>'),
        # Sol panel
        f'<rect x="32" y="78" width="420" height="476" rx="6" fill="{t["elevated"]}" stroke="{t["line"]}"/>',
        f'<path d="M32 112H452" stroke="{t["line"]}"/>',
        (f'<text x="46" y="100" fill="{t["accent"]}" font-family="{MONO}" font-size="13" '
         'font-weight="700" letter-spacing="1.2">VISUAL.MAP</text>'),
        (f'<text x="438" y="100" text-anchor="end" fill="{t["subtle"]}" font-family="{MONO}" '
         f'font-size="11">{GRID_W}×{GRID_H} / 1-BIT</text>'),
        (f'<path d="M48 128h12M48 128v12M436 128h-12M436 128v12M48 528h12M48 528v-12M436 528h-12M436 528v-12" '
         f'fill="none" stroke="{t["accent"]}" opacity=".5"/>'),
        '<g clip-path="url(#vis)" shape-rendering="crispEdges">',
    ]

    p += [layer, "</g>"]
    p.append(f'<text x="48" y="546" fill="{t["subtle"]}" font-family="{MONO}" font-size="10">'
             f'PTS {point_count:05d} · FLOYD-STEINBERG</text>')

    # Sağ panel
    p += [
        f'<rect x="472" y="78" width="696" height="476" rx="6" fill="{t["elevated"]}" stroke="{t["line"]}"/>',
        f'<path d="M472 112H1168" stroke="{t["line"]}"/>',
        (f'<text x="488" y="100" fill="{t["accent"]}" font-family="{MONO}" font-size="13" '
         'font-weight="700" letter-spacing="1.2">SYSTEM.INFO</text>'),
        (f'<circle cx="958" cy="95" r="4" fill="{t["accent"]}">'
         '<animate attributeName="opacity" values="1;.25;1" dur="1.8s" repeatCount="indefinite"/></circle>'),
        f'<text x="969" y="100" fill="{t["accent"]}" font-family="{MONO}" font-size="12" font-weight="700">LIVE</text>',
        (f'<rect x="1018" y="84" width="134" height="22" rx="11" fill="{t["accent"]}" fill-opacity=".14" '
         f'stroke="{t["accent"]}" stroke-opacity=".6"/>'),
        (f'<text x="1085" y="100" text-anchor="middle" fill="{t["accent"]}" font-family="{MONO}" '
         'font-size="13" font-weight="700">@MrcDprm</text>'),
    ]

    size, right, y = 14, 1150.0, 142.0
    for group, key, value in ROWS:
        label = f"{group}.{key}"
        lw, vw = text_w(label, size), text_w(value, size)
        x0, x1 = 490 + lw + 12, right - vw - 12
        dots = "".join(f"M{num(x)} {num(y - 4)}h1" for x in np.arange(x0, x1, 5.0))
        p += [
            (f'<text x="490" y="{num(y)}" font-family="{MONO}" font-size="{size}" '
             f'textLength="{num(lw)}" lengthAdjust="spacingAndGlyphs">'
             f'<tspan fill="{t[GROUP_COLOR[group]]}">{group}</tspan>'
             f'<tspan fill="{t["muted"]}">.{html.escape(key)}</tspan></text>'),
            f'<path d="{dots}" stroke="{t["line"]}" shape-rendering="crispEdges"/>',
            (f'<text x="{num(right)}" y="{num(y)}" text-anchor="end" fill="{t["ink"]}" font-family="{MONO}" '
             f'font-size="{size}" textLength="{num(vw)}" lengthAdjust="spacingAndGlyphs">{html.escape(value)}</text>'),
        ]
        y += 24

    p += [
        f'<path d="M488 512H1152" stroke="{t["line"]}"/>',
        (f'<text x="490" y="534" fill="{t["accent"]}" font-family="{MONO}" font-size="11">'
         "● building · shipping · learning</text>"),
        (f'<text x="1150" y="534" text-anchor="end" fill="{t["subtle"]}" font-family="{MONO}" font-size="11">'
         "UTC+3 · ISTANBUL NODE</text>"),
        f'<g clip-path="url(#win)">{skyline(t, rng)}</g>',
        "</svg>",
    ]
    return "".join(p)
