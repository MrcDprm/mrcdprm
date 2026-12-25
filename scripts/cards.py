"""Seçili temanın banner'ını ve GitHub etkinlik kartını hazırlar (sadece standart kütüphane).

Ortak servisler (github-readme-stats, streak-stats) sık sık çöküyor ya da kota
doluyor; bu görseller repodaki dosyalar olduğu için GitHub açık olduğu sürece görünür.
GitHub Actions her saat çalıştırır (.github/workflows/cards.yml).

    GITHUB_TOKEN=... python scripts/cards.py --user MrcDprm --theme sade --out dist
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import shutil
import urllib.request
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

API = "https://api.github.com"
FONT = "'Segoe UI',ui-sans-serif,-apple-system,Helvetica,Arial,sans-serif"

# Her tema bir klasör: banner-dark.svg, banner-light.svg ve kart renklerini tutan theme.json
THEMES_DIR = Path(__file__).resolve().parents[1] / "themes"

# GitHub'ın (linguist) dil renkleri
LANG_COLOR = {
    "Python": "#3572A5", "JavaScript": "#f1e05a", "Java": "#b07219", "C#": "#178600",
    "C++": "#f34b7d", "TypeScript": "#3178c6", "Go": "#00ADD8", "HTML": "#e34c26",
    "CSS": "#663399", "C": "#555555", "Shell": "#89e051", "PowerShell": "#012456",
    "Dart": "#00B4AB", "PHP": "#4F5D95", "Kotlin": "#A97BFF", "Swift": "#F05138",
    "Rust": "#dea584", "CMake": "#DA3434", "Dockerfile": "#384d54", "Jupyter Notebook": "#DA5B0B",
}

# Dil dağılımına sayılmayan repolar (bu profil reposu SVG ve script'ten ibaret)
SKIP_REPOS = {"mrcdprm"}

# Dil dağılımına sayılmayan diller: ders sitelerindeki MDX dosyaları kod değil, ders metni
SKIP_LANGUAGES = {"MDX", "Markdown"}

# Tema: renk adından renk koduna
type Theme = dict[str, str]


# ---------------------------------------------------------------- API


def request(url: str, token: str, body: dict[str, Any] | None = None) -> Any:
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data=data, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "mrcdprm-profile-cards",
        **({"Content-Type": "application/json"} if body else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def graphql(query: str, variables: dict[str, Any], token: str) -> dict[str, Any]:
    res = request(f"{API}/graphql", token, {"query": query, "variables": variables})
    if res.get("errors"):
        raise SystemExit(f"GraphQL hatası: {res['errors']}")
    data: dict[str, Any] = res["data"]
    return data


YEAR_QUERY = """
query($login:String!,$from:DateTime!,$to:DateTime!){
  user(login:$login){
    contributionsCollection(from:$from,to:$to){
      totalPullRequestContributions
      contributionCalendar{ weeks{ contributionDays{ date contributionCount } } }
    }
  }
}
"""


def today_in(tz: str) -> dt.date:
    """Verilen saat dilimine göre bugünün tarihi. Testler bu fonksiyonu sabit bir günle değiştirir."""
    return dt.datetime.now(ZoneInfo(tz)).date()


def fetch_days(user: str, token: str, tz: str) -> tuple[list[tuple[dt.date, int]], int]:
    """Hesap açıldığından bugüne her günün katkı sayısı ve toplam PR sayısı."""
    created = graphql("query($l:String!){user(login:$l){createdAt}}", {"l": user}, token)["user"]["createdAt"]
    # "Bugün" kullanıcının saat dilimine göre: UTC'ye göre alınırsa gece yarısından sonraki
    # katkılar (İstanbul'da 00:00-03:00) bir sonraki çalışmaya kadar sayılmaz
    today = today_in(tz)
    days: dict[dt.date, int] = {}
    prs = 0
    # GraphQL tek sorguda en fazla 1 yıl veriyor; yıl yıl istenir
    for year in range(int(created[:4]), today.year + 1):
        coll = graphql(YEAR_QUERY, {"login": user, "from": f"{year}-01-01T00:00:00Z",
                                    "to": f"{year}-12-31T23:59:59Z"}, token)["user"]["contributionsCollection"]
        prs += coll["totalPullRequestContributions"]
        for week in coll["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                day = dt.date.fromisoformat(d["date"])
                if day <= today:
                    days[day] = d["contributionCount"]
    return sorted(days.items()), prs


def fetch_repos(user: str, token: str) -> list[dict[str, Any]]:
    repos: list[dict[str, Any]] = []
    page = 1
    while True:
        batch = request(f"{API}/users/{user}/repos?per_page=100&type=owner&page={page}", token)
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


# ---------------------------------------------------------------- hesaplar


def current_streak(days: list[tuple[dt.date, int]]) -> int:
    """Bugüne kadar kesintisiz katkı yapılan gün sayısı."""
    # Bugün henüz bitmedi: bugün katkı yoksa seri dünden geriye sayılır
    past = days[:-1] if days and days[-1][1] == 0 else days
    run = 0
    for _, count in reversed(past):
        if not count:
            break
        run += 1
    return run


def last_year(days: list[tuple[dt.date, int]]) -> int:
    """Son 365 günün katkı toplamı. Takvim yılı alınsaydı sayı her 1 Ocak'ta sıfırlanırdı."""
    return sum(count for _, count in days[-365:])


def fmt_num(n: int) -> str:
    return f"{n:,}"


def esc(s: str) -> str:
    return html.escape(s)


# ---------------------------------------------------------------- kartlar


def activity_card(t: Theme, tiles: list[tuple[str, str]], langs: list[tuple[str, int]], total: int) -> str:
    """Zeminsiz tek kart: üstte dört sayı, altta dil çubuğu ve açıklaması."""
    w, h, y_bar = 1000, 176, 104
    parts = [f'<clipPath id="bar"><rect y="{y_bar}" width="{w}" height="12" rx="6"/></clipPath>']
    for i, (value, label) in enumerate(tiles):
        x = i * w // len(tiles)
        parts.append(f'<text x="{x}" y="42" font-size="40" font-weight="700" fill="{t["number"]}">{esc(value)}</text>'
                     f'<text x="{x + 1}" y="70" font-size="17" fill="{t["muted"]}">{esc(label)}</text>')
    # Gösterilmeyen küçük diller çubuğun sonunda boş kalır
    parts.append(f'<g clip-path="url(#bar)"><rect y="{y_bar}" width="{w}" height="12" fill="{t["track"]}"/>')
    x_bar = 0.0
    for name, size in langs:
        seg = w * size / total
        parts.append(f'<rect x="{x_bar:.1f}" y="{y_bar}" width="{seg:.1f}" height="12" '
                     f'fill="{LANG_COLOR.get(name, t["muted"])}"/>')
        x_bar += seg
    parts.append("</g>")
    x_text = 0.0
    for name, size in langs:
        label = "Jupyter" if name == "Jupyter Notebook" else name
        # SVG'de yazı genişliği ölçülemez; harf başına ortalama genişlik ve yüzde için pay
        step = len(label) * 8.6 + 78
        if x_text + step > w:
            break  # sığmayan küçük dillerin adı yazılmaz, payı çubukta kalır
        parts.append(f'<circle cx="{x_text + 6:.0f}" cy="149" r="6" fill="{LANG_COLOR.get(name, t["muted"])}"/>'
                     f'<text x="{x_text + 19:.0f}" y="155" font-size="16" fill="{t["ink"]}">{esc(label)} '
                     f'<tspan fill="{t["muted"]}">{100 * size / total:.0f}%</tspan></text>')
        x_text += step
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="GitHub activity" font-family="{FONT}">{"".join(parts)}</svg>')


# ---------------------------------------------------------------- tema


def theme_names() -> list[str]:
    return sorted(p.parent.name for p in THEMES_DIR.glob("*/theme.json"))


def load_theme(name: str) -> dict[str, Theme]:
    """Kart renkleri. Ad yalnızca var olan klasörlerden biri olabilir, yol olarak kullanılamaz."""
    if name not in theme_names():
        raise SystemExit(f"Bilinmeyen tema: {name!r}. Seçenekler: {', '.join(theme_names())}")
    theme: dict[str, Theme] = json.loads((THEMES_DIR / name / "theme.json").read_text(encoding="utf-8"))
    return theme


# ---------------------------------------------------------------- çalıştır


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--theme", required=True)
    ap.add_argument("--out", default="dist")
    ap.add_argument("--tz", default="Europe/Istanbul")
    args = ap.parse_args()

    theme = load_theme(args.theme)
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN ortam değişkeni gerekli.")

    days, prs = fetch_days(args.user, token, args.tz)
    year_total, streak = last_year(days), current_streak(days)

    profile = request(f"{API}/users/{args.user}", token)
    repos = [r for r in fetch_repos(args.user, token) if not r["fork"]]

    lang_bytes: dict[str, int] = {}
    for r in repos:
        if r["name"].lower() in SKIP_REPOS:
            continue
        for name, size in request(r["languages_url"], token).items():
            if name in SKIP_LANGUAGES:
                continue
            lang_bytes[name] = lang_bytes.get(name, 0) + size
    lang_total = sum(lang_bytes.values()) or 1
    top = sorted(lang_bytes.items(), key=lambda kv: -kv[1])[:7]

    tiles = [
        (fmt_num(year_total), "contributions in the last year"),
        (fmt_num(streak), "day streak"),
        (fmt_num(prs), "pull requests"),
        (fmt_num(profile["public_repos"]), "public repositories"),
    ]

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for mode, colors in theme.items():
        card = activity_card(colors, tiles, top, lang_total)
        (out / f"card-activity-{mode}.svg").write_text(card, encoding="utf-8")
        shutil.copyfile(THEMES_DIR / args.theme / f"banner-{mode}.svg", out / f"banner-{mode}.svg")
    # Saatlik çalışma son seçilen temayı bu dosyadan okur
    (out / "theme.txt").write_text(f"{args.theme}\n", encoding="utf-8")

    print(f"tema {args.theme}, son bir yıl {year_total}, seri {streak}, PR {prs}, "
          f"repo {profile['public_repos']}, dil {len(lang_bytes)}")


if __name__ == "__main__":
    main()
