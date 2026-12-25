"""scripts/cards.py için birim testleri: seri hesabı, etkinlik kartı, temalar, GitHub istekleri ve uçtan uca üretim.

Testler ağa çıkmaz; ağ çağrıları ve bugünün tarihi sahte fonksiyonlarla değiştirilir.
"""

from __future__ import annotations

import datetime as dt
import io
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

import cards

SVG = "{http://www.w3.org/2000/svg}"
ROOT = Path(__file__).resolve().parents[1]
THEME = cards.load_theme("sade")["dark"]
# cards.py'nin yazdığı ve cards.yml'in adıyla yayınladığı dosyalar
PUBLISHED = {
    "banner-dark.svg", "banner-light.svg", "card-activity-dark.svg", "card-activity-light.svg", "theme.txt",
}


def day(n: int) -> dt.date:
    return dt.date(2026, 12, n)


def days_from(start: dt.date, counts: list[int]) -> list[tuple[dt.date, int]]:
    """Başlangıç gününden itibaren art arda günler ve katkı sayıları."""
    return [(start + dt.timedelta(days=i), count) for i, count in enumerate(counts)]


def parse(svg: str) -> ET.Element:
    """Kart iyi biçimli bir XML olmalı; GitHub bozuk SVG'yi resim olarak göstermez."""
    return ET.fromstring(svg)


def texts(root: ET.Element) -> list[str]:
    """Karttaki yazılar; dil adı ile yüzdesi tek yazıdır: Python 75%."""
    return ["".join(node.itertext()) for node in root.iter(f"{SVG}text")]


# ---------------------------------------------------------------- seriler


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        ([], 0),
        ([0, 0, 0], 0),
        ([0, 1, 2, 3], 3),
        # Gün bitmedi: bugün katkı yoksa seri dünden geriye sayılır
        ([1, 1, 0], 2),
        ([1, 0, 0], 0),
        ([1, 1, 0, 1], 1),
    ],
    ids=["empty", "no-contributions", "includes-today", "empty-today", "empty-yesterday", "after-a-gap"],
)
def test_current_streak(counts: list[int], expected: int) -> None:
    assert cards.current_streak(days_from(day(1), counts)) == expected


def test_last_year_counts_exactly_365_days() -> None:
    assert cards.last_year(days_from(dt.date(2025, 1, 1), [100] + [1] * 365)) == 365
    assert cards.last_year([]) == 0


# ---------------------------------------------------------------- tarih ve biçimlendirme


def test_today_in_uses_the_time_zone() -> None:
    # İki saat dilimi arasında 25 saat var: aynı anda hep farklı günlerdeler
    assert cards.today_in("Pacific/Kiritimati") > cards.today_in("Pacific/Pago_Pago")


# ---------------------------------------------------------------- etkinlik kartı


def test_activity_card_shows_tiles_and_shares() -> None:
    card = cards.activity_card(THEME, [("12", "day streak")], [("Python", 3_000), ("Jupyter Notebook", 1_000)], 4_000)
    assert texts(parse(card)) == ["12", "day streak", "Python 75%", "Jupyter 25%"]


def test_activity_card_draws_the_bar_in_proportion() -> None:
    root = parse(cards.activity_card(THEME, [], [("Python", 3_000), ("Bilinmeyen", 500)], 4_000))
    bar = root.find(f"{SVG}g")
    assert bar is not None
    # Zemin, Python ve rengi tanımlı olmayan dil; gösterilmeyen 500 baytın payı zeminde boş kalır
    assert [(r.get("x"), r.get("width"), r.get("fill")) for r in bar] == [
        (None, "1000", THEME["track"]),
        ("0.0", "750.0", cards.LANG_COLOR["Python"]),
        ("750.0", "125.0", THEME["muted"]),
    ]


def test_activity_card_drops_language_names_that_do_not_fit() -> None:
    langs = [(f"Uzun Adlı Dil {i}", 1) for i in range(7)]
    card = cards.activity_card(THEME, [], langs, 7)
    assert texts(parse(card)) == [f"Uzun Adlı Dil {i} 14%" for i in range(4)]


def test_activity_card_without_languages() -> None:
    # Hiç dil yoksa çubuk boş ama kart geçerli bir SVG olur
    assert texts(parse(cards.activity_card(THEME, [("0", "day streak")], [], 1))) == ["0", "day streak"]


def test_activity_card_escapes_language_names() -> None:
    # Dil adı SVG'ye kaçışlanarak yazılır: etiket olarak çalışmaz, metin olarak kalır
    assert texts(parse(cards.activity_card(THEME, [], [("<b>&x", 1)], 1))) == ["<b>&x 100%"]


# ---------------------------------------------------------------- temalar


@pytest.mark.parametrize("name", cards.theme_names())
def test_theme_package_is_complete(name: str) -> None:
    theme = cards.load_theme(name)
    assert set(theme) == {"dark", "light"}
    for mode, colors in theme.items():
        assert set(colors) == {"number", "ink", "muted", "track"}
        assert all(re.fullmatch(r"#[0-9a-f]{6}", color) for color in colors.values())
        assert parse((ROOT / "themes" / name / f"banner-{mode}.svg").read_text(encoding="utf-8")).tag == f"{SVG}svg"


@pytest.mark.parametrize("name", ["", "yok", "../themes/sade", "sade/../sade"])
def test_unknown_theme_stops_the_run(name: str) -> None:
    with pytest.raises(SystemExit, match="Bilinmeyen tema"):
        cards.load_theme(name)


def test_workflow_menu_lists_every_theme() -> None:
    # Yeni tema klasörü eklenip Actions menüsüne yazılmazsa tema seçilemez
    workflow = (ROOT / ".github/workflows/cards.yml").read_text(encoding="utf-8")
    block = re.search(r"options:\n((?: +- .+\n)+)", workflow)
    assert block is not None
    options = re.findall(r"- (.+)", block[1])
    assert options[0] == "aynı kalsın"
    assert sorted(options[1:]) == cards.theme_names()


def test_workflow_publishes_and_reads_the_same_files() -> None:
    # Ad bir yerde değişirse saatlik çalışma son seçilen temayı bulamaz ve sessizce sade'ye döner
    workflow = (ROOT / ".github/workflows/cards.yml").read_text(encoding="utf-8")
    assert "git show FETCH_HEAD:theme.txt " in workflow
    added = re.search(r"git add ((?:.+\\\n)*.+)", workflow)
    assert added is not None
    assert set(added[1].replace("\\", "").split()) == PUBLISHED


# ---------------------------------------------------------------- GitHub istekleri


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch) -> list[urllib.request.Request]:
    """urlopen'ı değiştirir: istekleri ağa göndermeden toplar ve her birine {"ok": true} döner."""
    requests: list[urllib.request.Request] = []

    def urlopen(req: urllib.request.Request, timeout: float) -> io.BytesIO:
        assert timeout == 30
        requests.append(req)
        return io.BytesIO(b'{"ok": true}')

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return requests


def test_request_get_sends_the_token_only_in_the_header(sent: list[urllib.request.Request]) -> None:
    assert cards.request("https://api.github.com/users/test", "secret-token") == {"ok": True}
    [req] = sent
    assert req.get_method() == "GET"
    assert req.get_header("Authorization") == "Bearer secret-token"
    assert "secret-token" not in req.full_url
    assert req.data is None
    assert not req.has_header("Content-type")


def test_request_post_sends_json(sent: list[urllib.request.Request]) -> None:
    cards.request("https://api.github.com/graphql", "secret-token", {"query": "q"})
    [req] = sent
    assert req.get_method() == "POST"
    assert req.get_header("Content-type") == "application/json"
    assert isinstance(req.data, bytes)
    assert json.loads(req.data) == {"query": "q"}


def test_graphql_error_stops_the_run(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cards, "request", lambda *_args, **_kwargs: {"errors": [{"message": "rate limited"}]})
    with pytest.raises(SystemExit, match="rate limited"):
        cards.graphql("query{viewer{login}}", {}, "test-token")


@pytest.mark.parametrize(("page_sizes", "calls"), [([5], 1), ([100, 0], 2), ([100, 100, 1], 3)])
def test_fetch_repos_reads_every_page(monkeypatch: pytest.MonkeyPatch, page_sizes: list[int], calls: int) -> None:
    # GitHub sayfa başına en fazla 100 repo verir; tam 100 gelen sayfadan sonra sıradaki sayfa da istenir
    seen: list[str] = []

    def request(url: str, token: str, body: dict[str, Any] | None = None) -> Any:
        seen.append(url)
        page = int(url.rsplit("page=", 1)[1])
        return [{"name": f"repo-{page}-{i}"} for i in range(page_sizes[page - 1])]

    monkeypatch.setattr(cards, "request", request)
    assert len(cards.fetch_repos("test", "test-token")) == sum(page_sizes)
    assert len(seen) == calls


# ---------------------------------------------------------------- uçtan uca

LANGUAGES = {
    "Python": 9_000,
    "TypeScript": 8_000,
    "Go": 7_000,
    "Java": 6_000,
    "C#": 5_000,
    "Kotlin": 4_000,
    "Swift": 3_000,
    "Dart": 2_000,
    "Rust": 1_000,
    # Ders metni: en büyüğü olsa da dil dağılımına sayılmaz
    "MDX": 50_000,
}


def fake_github(today: dt.date) -> Callable[..., Any]:
    """GitHub API'sinin yerine geçer: önceki yıl açılmış hesap, üç repo, bugünün çevresindeki katkılar."""
    calendar = {
        today - dt.timedelta(days=2): 2,
        today - dt.timedelta(days=1): 3,
        today: 0,
        # Takvimde bugünden sonraki günler sayılmamalı
        today + dt.timedelta(days=1): 5,
    }
    repos = [
        {"name": "app", "fork": False, "languages_url": "https://api.github.com/repos/test/app/languages"},
        # Profil reposu dil dağılımına sayılmaz, fork ise hiç sayılmaz; dil adresleri istenirse test düşer
        {"name": "MrcDprm", "fork": False, "languages_url": "https://api.github.com/x/profile"},
        {"name": "copy", "fork": True, "languages_url": "https://api.github.com/x/fork"},
    ]

    def request(url: str, token: str, body: dict[str, Any] | None = None) -> Any:
        assert token == "test-token"
        if url.endswith("/graphql"):
            assert body is not None
            if "createdAt" in body["query"]:
                return {"data": {"user": {"createdAt": f"{today.year - 1}-06-01T00:00:00Z"}}}
            year = int(body["variables"]["from"][:4])
            days = [{"date": d.isoformat(), "contributionCount": c} for d, c in calendar.items() if d.year == year]
            collection = {
                "totalPullRequestContributions": 1,
                "contributionCalendar": {"weeks": [{"contributionDays": days}]},
            }
            return {"data": {"user": {"contributionsCollection": collection}}}
        if "/users/test/repos?" in url:
            return repos
        if url == "https://api.github.com/repos/test/app/languages":
            return LANGUAGES
        if url == "https://api.github.com/users/test":
            return {"public_repos": 3}
        raise AssertionError(f"beklenmeyen istek: {url}")

    return request


def run_main(monkeypatch: pytest.MonkeyPatch, out: Path, theme: str = "sade") -> None:
    monkeypatch.setattr(sys, "argv", ["cards.py", "--user", "test", "--theme", theme, "--out", str(out)])
    cards.main()


@pytest.mark.parametrize(
    "today",
    [
        dt.date(2026, 6, 15),
        # Yılın son günü: yarın bir sonraki yıla düşüyor
        dt.date(2026, 12, 31),
        # Yılın ilk günü: seri ve toplam önceki yıldan geliyor, sıfırlanmamalı
        dt.date(2027, 1, 1),
    ],
    ids=["mid-year", "last-day-of-year", "first-day-of-year"],
)
def test_main_writes_the_card_and_the_theme(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, today: dt.date) -> None:
    monkeypatch.setattr(cards, "today_in", lambda _tz: today)
    monkeypatch.setattr(cards, "request", fake_github(today))
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    run_main(monkeypatch, tmp_path, "bogaz")

    assert {path.name for path in tmp_path.iterdir()} == PUBLISHED
    assert (tmp_path / "theme.txt").read_text(encoding="utf-8").strip() == "bogaz"
    for mode in ("dark", "light"):
        banner = (tmp_path / f"banner-{mode}.svg").read_bytes()
        assert banner == (ROOT / "themes/bogaz" / f"banner-{mode}.svg").read_bytes()

    # Yarınki 5 katkı sayılmaz; bugün boş olduğu için seri dünden sayılır. Hesap iki takvim yılını
    # kapsıyor, PR sayısı iki yılın toplamı. Diller büyükten küçüğe ilk yedisi: Dart ve Rust dışarıda.
    card = (tmp_path / "card-activity-dark.svg").read_text(encoding="utf-8")
    assert texts(parse(card)) == [
        "5", "contributions in the last year", "2", "day streak", "2", "pull requests", "3", "public repositories",
        "Python 20%", "TypeScript 18%", "Go 16%", "Java 13%", "C# 11%", "Kotlin 9%", "Swift 7%",
    ]


def test_main_requires_a_token(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    with pytest.raises(SystemExit, match="GITHUB_TOKEN"):
        run_main(monkeypatch, tmp_path)
    assert not any(tmp_path.iterdir())
