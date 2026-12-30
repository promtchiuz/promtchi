"""Brend nomi saytda PROMTCHI emas, promtchi ko'rinishida chiqishi kerak."""
import re
from pathlib import Path

import pytest

from app.brand import lowercase_name

ROOT = Path(__file__).resolve().parent.parent


def test_wraps_only_visible_body_text():
    page = (
        '<head><title>Promtchi</title></head><body><h2>Promtchi haqida</h2>'
        '<a href="https://promtchi.uz/" title="promtchi">hello@promtchi.uz</a>'
        '<script>var a="promtchi";</script><code>promtchi</code></body>'
    )
    out = lowercase_name(page)
    assert '<h2><bdi class="bn">Promtchi</bdi> haqida</h2>' in out
    assert '<a href="https://promtchi.uz/" title="promtchi"><bdi class="bn">hello@promtchi.uz</bdi></a>' in out
    assert "<title>Promtchi</title>" in out
    assert '<script>var a="promtchi";</script><code>promtchi</code>' in out


@pytest.mark.parametrize("name", ["index.html", "index.ru.html", "index.en.html", "winter.js", "site.css", "admin.html"])
def test_no_uppercase_name_in_static(name):
    assert "PROMTCHI" not in (ROOT / "static" / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("path", ["/uz/faq/", "/ru/biz-haqimizda/", "/en/faq/"])
def test_ssr_pages_wrap_name(client, path):
    body = client.get(path).text.split("<body", 1)[1]
    body = re.sub(r"<(script|style|svg)\b.*?</\1>", "", body, flags=re.S)
    assert '<bdi class="bn">' in body
    assert '<div class="ft-word" aria-hidden="true"><span>p</span>' in body
    body = re.sub(r'<div class="ft-word".*?</div>', "", body)  # harflarga bo'lingan so'z, uppercase'siz
    text = re.sub(r'<bdi class="bn">.*?</bdi>', "", body)
    assert "promtchi" not in re.sub(r"<[^>]*>", "", text).lower()
