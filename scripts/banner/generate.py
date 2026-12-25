"""Tema paketlerinin banner'larını üretir: themes/<tema>/banner-dark.svg ve banner-light.svg.

Yerelde, bir temanın çizimi değişince çalıştırılır; hangi temanın görüneceğini
.github/workflows/cards.yml seçer:
    pip install -r scripts/banner/requirements.txt
    python scripts/banner/generate.py            # hepsi
    python scripts/banner/generate.py sade       # tek tema
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

import bogaz
import sade
import terminal
import vitrin

ROOT = Path(__file__).resolve().parents[2]

BANNERS: dict[str, Callable[[str], str]] = {
    "sade": sade.banner,
    "vitrin": vitrin.banner,
    "bogaz": bogaz.banner,
    "terminal": terminal.banner,
}


def main() -> None:
    names = sys.argv[1:] or list(BANNERS)
    if unknown := [n for n in names if n not in BANNERS]:
        raise SystemExit(f"Bilinmeyen tema: {', '.join(unknown)}. Seçenekler: {', '.join(BANNERS)}")
    for name in names:
        for mode in ("dark", "light"):
            out = ROOT / "themes" / name / f"banner-{mode}.svg"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(BANNERS[name](mode), encoding="utf-8", newline="\n")
            print(f"{out.relative_to(ROOT).as_posix()}: {out.stat().st_size / 1024:.0f} KiB")


if __name__ == "__main__":
    main()
