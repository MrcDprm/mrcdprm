"""scripts/cards.py için birim testleri: seri hesabı, biçimlendirme, GitHub istekleri ve uçtan uca kart üretimi.

Testler ağa çıkmaz; ağ çağrıları ve bugünün tarihi sahte fonksiyonlarla değiştirilir.
"""

from __future__ import annotations

import datetime as dt
import io
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

import cards

SVG = "{http://www.w3.org/2000/svg}"
THEME = cards.THEMES["dark"]
EMPTY: cards.Streak = (0, None, None)


def day(n: int) -> dt.date:
    return dt.date(2026, 12, n)


def days_from(start: dt.date, counts: list[int]) -> list[tuple[dt.date, int]]:
    """Başlangıç gününden itibaren art arda günler ve katkı sayıları."""
    return [(start + dt.timedelta(days=i), count) for i, count in enumerate(counts)]


def parse(svg: str) -> ET.Element:
    """Kart iyi biçimli bir XML olmalı; GitHub bozuk SVG'yi resim olarak göstermez."""
    return ET.fromstring(svg)


def texts(root: ET.Element) -> list[str]:
    return [node.text or "" for node in root.iter(f"{SVG}text")]


# ---------------------------------------------------------------- seriler


def test_streaks_of_empty_history() -> None:
    assert cards.streaks([]) == (EMPTY, EMPTY)


def test_streaks_without_contributions() -> None:
    assert cards.streaks(days_from(day(1), [0, 0, 0])) == (EMPTY, EMPTY)


def test_current_streak_includes_today() -> None:
    current, _ = cards.streaks(days_from(day(1), [0, 1, 2, 3]))
    assert current == (3, day(2), day(4))


def test_current_streak_survives_an_empty_today() -> None:
    # Gün bitmedi: bugün katkı yoksa seri dünden geriye sayılır
    current, _ = cards.streaks(days_from(day(1), [1, 1, 0]))
    assert current == (2, day(1), day(2))


def test_current_streak_ends_after_an_empty_yesterday() -> None:
    current, _ = cards.streaks(days_from(day(1), [1, 0, 0]))
    assert current == EMPTY


def test_longest_streak_picks_the_longest_run() -> None:
    _, longest = cards.streaks(days_from(day(1), [1, 0, 1, 1, 1, 0, 1, 1]))
    assert longest == (3, day(3), day(5))


def test_longest_streak_keeps_the_first_of_equal_runs() -> None:
    _, longest = cards.streaks(days_from(day(1), [1, 1, 0, 1, 1]))
    assert longest == (2, day(1), day(2))


# ---------------------------------------------------------------- tarih ve biçimlendirme


def test_today_in_uses_the_time_zone() -> None:
    # İki saat dilimi arasında 25 saat var: aynı anda hep farklı günlerdeler
    assert cards.today_in("Pacific/Kiritimati") > cards.today_in("Pacific/Pago_Pago")


def test_fmt_range_without_dates() -> None:
    assert cards.fmt_range(None, day(1)) == "—"
    assert cards.fmt_range(day(1), None) == "—"


def test_fmt_range_of_a_single_day() -> None:
    assert cards.fmt_range(day(1), day(1)) == "Dec 1, 2026"


def test_fmt_range_in_the_same_year() -> None:
    assert cards.fmt_range(dt.date(2026, 3, 9), day(1)) == "Mar 9 – Dec 1, 2026"


def test_fmt_range_across_years() -> None:
    assert cards.fmt_range(dt.date(2025, 12, 30), dt.date(2026, 1, 2)) == "Dec 30, 2025 – Jan 2, 2026"


@pytest.mark.parametrize(
    ("size", "text"),
    [(0, "0 kB"), (999_499, "999 kB"), (1_000_000, "1.00 MB"), (12_345_678, "12.35 MB")],
)
def test_fmt_bytes(size: int, text: str) -> None:
    assert cards.fmt_bytes(size) == text


# ---------------------------------------------------------------- kartlar


def test_stats_card_escapes_the_user_name() -> None:
    # Kullanıcı adı SVG'ye kaçışlanarak yazılır: etiket olarak çalışmaz, metin olarak kalır
    root = parse(cards.stats_card(THEME, "<b>&x", [("12", "Repos")]))
    assert "<b>&x" in texts(root)
    assert root.get("aria-label") == "<b>&x GitHub statistics"


def test_languages_card_shows_each_share() -> None:
    root = parse(cards.languages_card(THEME, [("Python", 3_000), ("C#", 1_000)], 4_000))
    assert {"Python", "C#", "75.0%", "25.0%"} <= set(texts(root))


def test_languages_card_without_languages() -> None:
    # Hiç dil yoksa kart boş ama geçerli bir SVG olur
    assert texts(parse(cards.languages_card(THEME, [], 1))) == ["Most used languages"]


def test_streak_card_without_contributions() -> None:
    shown = texts(parse(cards.streak_card(THEME, 0, None, day(1), EMPTY, EMPTY)))
    assert shown.count("—") == 3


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
    # Ders metni: en büyüğü olsa da dil kartına sayılmaz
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
        {"name": "app", "fork": False, "stargazers_count": 2, "languages_url": "https://api.github.com/repos/test/app/languages"},
        # Profil reposu dil kartına sayılmaz, fork ise hiç sayılmaz; dil adresleri istenirse test düşer
        {"name": "MrcDprm", "fork": False, "stargazers_count": 1, "languages_url": "https://api.github.com/x/profile"},
        {"name": "copy", "fork": True, "stargazers_count": 9, "languages_url": "https://api.github.com/x/fork"},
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
                "totalCommitContributions": 4,
                "totalIssueContributions": 0,
                "totalPullRequestContributions": 1,
                "contributionCalendar": {"weeks": [{"contributionDays": days}]},
            }
            return {"data": {"user": {"contributionsCollection": collection}}}
        if "/users/test/repos?" in url:
            return repos
        if url == "https://api.github.com/repos/test/app/languages":
            return LANGUAGES
        if url == "https://api.github.com/users/test":
            return {"public_repos": 3, "followers": 7}
        raise AssertionError(f"beklenmeyen istek: {url}")

    return request


def run_main(monkeypatch: pytest.MonkeyPatch, out: Path) -> None:
    monkeypatch.setattr(sys, "argv", ["cards.py", "--user", "test", "--out", str(out)])
    cards.main()


@pytest.mark.parametrize(
    ("today", "this_year"),
    [
        (dt.date(2026, 6, 15), "5"),
        # Yılın son günü: yarın bir sonraki yıla düşüyor
        (dt.date(2026, 12, 31), "5"),
        # Yılın ilk günü: seri önceki yıldan geliyor, bu yılın katkısı yok
        (dt.date(2027, 1, 1), "0"),
    ],
    ids=["mid-year", "last-day-of-year", "first-day-of-year"],
)
def test_main_writes_the_six_cards(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, today: dt.date, this_year: str
) -> None:
    monkeypatch.setattr(cards, "today_in", lambda _tz: today)
    monkeypatch.setattr(cards, "request", fake_github(today))
    monkeypatch.setenv("GITHUB_TOKEN", "test-token")
    run_main(monkeypatch, tmp_path)

    # cards.yml bu altı dosyayı adıyla yayınlar
    expected = {f"card-{kind}-{theme}.svg" for kind in ("streak", "stats", "languages") for theme in ("dark", "light")}
    assert {path.name for path in tmp_path.iterdir()} == expected

    def card(name: str) -> list[str]:
        return texts(parse((tmp_path / name).read_text(encoding="utf-8")))

    # Toplam, mevcut seri ve en uzun seri: yarınki 5 katkı sayılmaz, bugün boş olduğu için seri dünden sayılır
    streak = card("card-streak-dark.svg")
    assert (streak[0], streak[3], streak[6]) == ("5", "2", "2")

    # Hesap iki takvim yılını kapsıyor: commit ve PR sayıları iki yılın toplamı
    stats = card("card-stats-light.svg")
    assert dict(zip(stats[3::2], stats[2::2], strict=True)) == {
        "Total contributions": "5",
        f"{today.year} contributions": this_year,
        "Commits": "8",
        "Pull requests": "2",
        "Issues": "0",
        "Public repos": "3",
        "Stars earned": "3",
        "Followers": "7",
    }

    # Diller büyükten küçüğe sıralanır ve ilk sekizi gösterilir: Rust dokuzuncu kalır
    languages = card("card-languages-dark.svg")
    assert languages[1::3] == ["Python", "TypeScript", "Go", "Java", "C#", "Kotlin", "Swift", "Dart"]


def test_main_requires_a_token(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    with pytest.raises(SystemExit, match="GITHUB_TOKEN"):
        run_main(monkeypatch, tmp_path)
    assert not any(tmp_path.iterdir())
