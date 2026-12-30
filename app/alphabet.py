"""O'zbek lotin alifbosining yangi shakli: O' -> Ö, G' -> Ğ, Sh -> Ş, Ch -> Ç.

Qonun 2026-10-21 da imzolangan, 2027-yil aprelda kuchga kiradi.

Matn manbada (DB, app/content/*) ESKI imloda qoladi va faqat foydalanuvchiga
chiqishda o'giriladi. Sabablari:
  - blog slug'i sarlavhadan hosil qilinadi (pages._slugify): sarlavhaning o'zi
    o'zgarsa, indekslangan URL'lar ham o'zgarib ketardi;
  - admin panelda eski imloda yozilgan yangi matn ham avtomatik o'giriladi;
  - NEW_UZ_ALPHABET=false bilan darhol eski holatga qaytish mumkin.

static/index.html bundan mustasno: u yerda matn JS ichida ham bor, shuning uchun
fayl manbaning o'zida yangi alifboda yozilgan.

Tutuq belgisi (ma'lumot, e'lon) yangi alifboda ham saqlanadi.
"""
import json
import re
from functools import lru_cache

from .config import settings

# Barcha uchraydigan apostrof shakllari, jumladan Jinja autoescape qilgani
_APOS = r"(?:&#39;|&#x27;|&rsquo;|&lsquo;|['ʻ‘’ʼ`´])"

# Shu o'zak bilan boshlangan so'zda o'zak o'zgarmaydi, qo'shimchasi o'giriladi:
# "dashboardlarning", "promtchi'ga". "portfolio'dan" kabilarda apostrof Ö emas,
# chet so'zni o'zbekcha qo'shimchadan ajratuvchi belgi.
_KEEP_PREFIX = (
    "promtchi", "chatbot", "chatgpt", "dashboard", "relationship", "elasticsearch",
    "sharepoint", "shopify", "showroom", "workshop", "benchmark", "blockchain",
    "architecture", "machine", "launch", "github", "powershell", "touchscreen",
    "portfolio", "video", "audio", "studio", "demo", "logo", "seo", "ceo", "cto",
    "blog", "marketing", "hosting", "landing", "django", "mongo", "trello", "radio",
)
# Bu so'zlar o'zbekcha o'zakka o'xshab ketishi mumkin, shuning uchun faqat o'zi
# yoki odatiy qo'shimcha bilan kelganda saqlanadi ("chat" - ha, "chatoq" - yo'q).
_KEEP_WORD = (
    "chat", "push", "search", "research", "sheets", "shop", "tech", "cache", "batch",
    "branch", "touch", "switch", "patch", "fetch", "pitch", "hash", "flash", "refresh",
    "dash", "crash", "publish", "share", "shell", "ssh", "repo", "go",
)
_SUFFIX = r"(?:lar)?(?:i|im|ingiz|imiz)?(?:ni|ning|ga|da|dan|dagi|gacha|li|siz)?"

_KEEP_RE = re.compile(
    rf"(?:(?:{'|'.join(_KEEP_PREFIX)})|(?:{'|'.join(_KEEP_WORD)})(?={_APOS}?{_SUFFIX}(?![A-Za-z'ʻ‘’ʼ])))",
    re.IGNORECASE,
)

# O'girilmaydigan bo'laklar: URL, email, @username, yo'l, domen va atoqli nomlar
_SKIP = (
    r"https?://[^\s<>\"]+"
    r"|[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
    r"|(?<![\w])@\w+"
    r"|(?<![\w<])/[\w-]+(?:/[\w.%-]*)+"
    r"|\b[\w-]+(?:\.[\w-]+)*\.(?:uz|com|ru|org|net|io|me|ai|dev|app|png|jpe?g|webp|svg|js|css|html)\b"
    r"|\bChindan Group\b"
    r"|&[mn]dash;"  # HTML belgisi: "sh" harfiy birikma emas
)
_TOKEN_RE = re.compile(rf"(?P<skip>{_SKIP})|(?P<word>(?:[A-Za-z]|(?<=[A-Za-z]){_APOS})+)")

_DIGRAPHS = (
    (re.compile(rf"O{_APOS}"), "Ö"), (re.compile(rf"o{_APOS}"), "ö"),
    (re.compile(rf"G{_APOS}"), "Ğ"), (re.compile(rf"g{_APOS}"), "ğ"),
    (re.compile(r"S[hH]"), "Ş"), (re.compile(r"sh"), "ş"),
    (re.compile(r"C[hH]"), "Ç"), (re.compile(r"ch"), "ç"),
)


def _letters(s: str) -> str:
    for rx, new in _DIGRAPHS:
        s = rx.sub(new, s)
    return s


@lru_cache(maxsize=8192)
def _word(w: str) -> str:
    m = _KEEP_RE.match(w)
    return m.group(0) + _letters(w[m.end():]) if m else _letters(w)


def to_new(text: str) -> str:
    """Oddiy matnni yangi alifboga o'giradi. Takror qo'llash xavfsiz."""
    return _TOKEN_RE.sub(lambda m: m.group(0) if m.group("skip") else _word(m.group("word")), text)


# Qiymati matn emas, identifikator bo'lgan kalitlar
_RAW_KEYS = frozenset({
    "slug", "slugs", "key", "url", "href", "image", "photo", "video", "icon", "lang",
    "email", "tags", "inLanguage", "id", "role_type", "created_at", "updated_at",
})


def convert_data(value, key: str = ""):
    """JSON'ga o'xshash tuzilmadagi barcha matnlarni o'giradi (asl obyekt o'zgarmaydi)."""
    if key in _RAW_KEYS or key.startswith("@"):
        return value
    if isinstance(value, str):
        return to_new(value)
    if isinstance(value, dict):
        return {k: convert_data(v, k) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(convert_data(v, key) for v in value)
    return value


_HTML_RE = re.compile(
    r"(?P<ld><script type=\"application/ld\+json\"[^>]*>)(?P<ldbody>.*?)</script>"
    r"|(?P<raw><(?P<rt>script|style|code|pre)\b.*?</(?P=rt)>)"
    r"|(?P<comment><!--.*?-->)"
    r"|(?P<tag><[^>]*>)"
    r"|(?P<text>[^<]+)",
    re.DOTALL | re.IGNORECASE,
)
_ATTR_RE = re.compile(
    r"(?<=\s)(?P<n>alt|title|placeholder|aria-label|content)=\"(?P<v>[^\"]*)\"", re.IGNORECASE
)


def _convert_ld(m: re.Match) -> str:
    try:
        data = json.loads(m.group("ldbody"))
    except ValueError:
        return m.group(0)
    body = json.dumps(convert_data(data), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f"{m.group('ld')}{body}</script>"


def _convert_node(m: re.Match) -> str:
    if m.group("ld"):
        return _convert_ld(m)
    if m.group("text"):
        return to_new(m.group("text"))
    if m.group("tag"):
        return _ATTR_RE.sub(lambda a: f'{a.group("n")}="{to_new(a.group("v"))}"', m.group("tag"))
    return m.group(0)


def convert_html(page: str) -> str:
    """HTML sahifaning ko'rinadigan matni, matnli atributlari va JSON-LD'sini o'giradi.
    href, class, skript va stillarga tegmaydi."""
    return _HTML_RE.sub(_convert_node, page)


def enabled(lang: str) -> bool:
    return lang == "uz" and settings.NEW_UZ_ALPHABET

