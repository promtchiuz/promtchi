"""O'zbekcha sahifalar yangi lotin alifbosida (Ö, Ğ, Ş, Ç) — app/alphabet.py."""
import html
import json
import re

import pytest

from app.alphabet import convert_html, to_new

OLD_RE = re.compile(r"[oOgG]['ʻ‘’ʼ`][a-z]|[sScC]h")
# Yangi alifboda ham shu ko'rinishda qoladigan atoqli nom va chet so'zlar
ALLOWED = re.compile(
    r"https?://\S+|\S+@\S+|@\w+|promtchi\S*|Chindan Group|chatbot\w*|dashboard\w*|portfolio'\w+"
    r"|\b(?:chat|push|search|sheets|tech|relationship)\w{0,5}\b", re.IGNORECASE)


@pytest.mark.parametrize("old,new", [
    ("O'zbekiston, G'oya, Shahar, Chegirma", "Özbekiston, Ğoya, Şahar, Çegirma"),
    ("qo‘ng‘iroq bo`lim koʻp", "qönğiroq bölim köp"),
    ("SHARTNOMA va CHEKLOV", "ŞARTNOMA va ÇEKLOV"),
    ("to&#39;lov yo&#39;q", "tölov yöq"),
    ("ma'lumot, e'lon, mas'ul", "ma'lumot, e'lon, mas'ul"),
    ("promtchi'ga promtchi®", "promtchi'ga promtchi®"),
    ("Portfolio'dan video'ni blog'da", "Portfolio'dan video'ni blog'da"),
    ("chatbotlarni ishlatish, dashboardga o'tish", "chatbotlarni işlatiş, dashboardga ötiş"),
    ("chat va chati", "chat va chati"),
    ("Chindan Group uchun", "Chindan Group uçun"),
    ("https://promtchi.uz/uz/yechimlar/ @chopar_bot info@shop.uz shop.uz", None),
    ("/uz/yechimlar/savdo-uchun/", None),
])
def test_to_new(old, new):
    assert to_new(old) == (new if new is not None else old)
    assert to_new(to_new(old)) == to_new(old)


def test_html_keeps_markup_and_scripts():
    src = ('<a class="show ch" href="/uz/yechimlar/" title="Ko\'rish">Yechim</a>'
           '<script>x.classList.add("show")</script><style>.ch{}</style>'
           '<script type="application/ld+json">{"@type":"Question","name":"To\'lov \\u003cb>","url":"https://a.uz/yechim/"}</script>')
    out = convert_html(src)
    assert 'class="show ch" href="/uz/yechimlar/" title="Köriş">Yeçim</a>' in out
    assert 'add("show")' in out and "<style>.ch{}</style>" in out
    ld = re.search(r'ld\+json">(.*?)</script>', out).group(1)
    assert "<" not in ld
    assert json.loads(ld) == {"@type": "Question", "name": "Tölov <b>", "url": "https://a.uz/yechim/"}


def _uz_paths(client):
    locs = re.findall(r"<loc>https?://[^/]+(/[^<]*)</loc>", client.get("/sitemap.xml").text)
    return sorted({p for p in locs if p.startswith("/uz/")}) + ["/uz/yoq-sahifa/"]


def test_all_uz_pages_use_new_alphabet(client):
    paths = _uz_paths(client)
    assert len(paths) > 20
    left = {}
    for path in paths:
        page = client.get(path).text
        head = re.findall(r'(?:content|alt|title|placeholder|aria-label)="([^"]*)"', page)
        body = re.sub(r"(?s)<(script|style|code|pre)\b.*?</\1>|<!--.*?-->", " ", page)
        text = html.unescape(re.sub(r"<[^>]+>", " ", body) + " " + " ".join(head))
        text = ALLOWED.sub(" ", text)
        found = {text[max(0, m.start() - 12):m.end() + 12] for m in OLD_RE.finditer(text)}
        if found:
            left[path] = sorted(found)[:8]
        for ld in re.findall(r'(?s)<script type="application/ld\+json"[^>]*>(.*?)</script>', page):
            json.loads(ld)
    assert not left, left


def test_uz_links_unchanged_and_alive(client):
    """O'girish href'larga tegmaydi: sahifalardagi barcha ichki havolalar ochiladi."""
    links = set()
    for path in _uz_paths(client)[:-1]:
        links |= set(re.findall(r'href="(/uz/[^"#?]*)', client.get(path).text))
    assert links and all(link.isascii() for link in links)
    bad = {link: r.status_code for link in links if (r := client.get(link)).status_code != 200}
    assert not bad, bad


def test_api_content_and_posts(client):
    uz = client.get("/api/content?lang=uz").json()
    assert "Ş" in json.dumps(uz, ensure_ascii=False) or "ş" in json.dumps(uz, ensure_ascii=False)
    assert all(c["slug"].isascii() for c in uz["cases"])
    ru = client.get("/api/content?lang=ru").text
    assert not re.search("[şŞçÇğĞ]", ru)
    for post in client.get("/api/posts").json():
        assert post["slug"].isascii()
        assert client.get(f"/{post['lang']}/blog/{post['slug']}/").status_code == 200


def test_switch_off(client, monkeypatch):
    from app import alphabet
    monkeypatch.setattr(alphabet.settings, "NEW_UZ_ALPHABET", False)
    assert "Yechimlar" in client.get("/uz/yechimlar/").text


def test_contact_form_messages_are_not_html_escaped(client):
    page = client.get("/uz/aloqa/").text
    script = page[page.index("getElementById('cform')"):]
    assert "&#39;" not in script[:script.index("</script>")]


def test_dash_entities_survive():
    from app.alphabet import convert_html

    assert convert_html("<p>2023&ndash;2026 &mdash; ish</p>") == "<p>2023&ndash;2026 &mdash; iş</p>"
