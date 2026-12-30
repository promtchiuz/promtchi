"""Brend nomi saytda doim kichik harflarda ko'rinadi: promtchi.

Sarlavha, FAQ savoli, footer va boshqa joylarda CSS `text-transform:uppercase`
ishlatilgan — ular ichida nom PROMTCHI bo'lib chiqib, o'qish qiyinlashardi.
Shu sabab SSR sahifalardagi har bir nom `.bn` (text-transform:lowercase) ichiga
olinadi. Matnning o'zi, URL, atribut, <title>, JSON-LD va kodga tegilmaydi.

Nega <bdi>, <span> emas: site.css'dagi `.tag-row span` kabi qoidalar ichki
span'ga ham ta'sir qilardi.
"""
import re

# promtchi, promtchi'ning qo'shimchali shakllari, @promtchiadmin, hello@promtchi.uz
_NAME_RE = re.compile(r"(?:[\w.+-]*@)?promtchi\w*(?:\.uz\b)?", re.IGNORECASE)
_NODE_RE = re.compile(
    r"<(?P<rt>script|style|code|pre|textarea|option|title|svg)\b.*?</(?P=rt)>"
    r"|<!--.*?-->|<[^>]*>|(?P<text>[^<]+)",
    re.DOTALL | re.IGNORECASE,
)


def lowercase_name(page: str) -> str:
    """<body> ichidagi ko'rinadigan matnda brend nomini `.bn` bilan o'raydi."""
    start = page.find("<body")
    if start < 0:
        return page

    def node(m: re.Match) -> str:
        text = m.group("text")
        return _NAME_RE.sub(r'<bdi class="bn">\g<0></bdi>', text) if text else m.group(0)

    return page[:start] + _NODE_RE.sub(node, page[start:])
