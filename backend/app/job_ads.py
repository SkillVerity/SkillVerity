"""Reads what a job asks for. The text is only searched, so nothing in it can change a rule."""

import hashlib
import re
from dataclasses import dataclass
from html.parser import HTMLParser

from app.skills import skills_in_order

_PREFERRED = re.compile(
    r"\b(?:nice[- ]to[- ]haves?|preferred|(?:is|are|as|would be) an? (?:\w+ )?(?:plus|bonus)"
    r"|a (?:big )?plus|bonus(?: points)?|good to have|desirable|optional|advantage(?:ous)?)\b",
    re.IGNORECASE,
)
_YEARS = re.compile(
    r"\b(\d{1,2})\s*(?:\+|(?:-|–|to)\s*\d{1,2}\+?)?\s*(?:years?|yrs?)\b(?=[^.\n]{0,60}\bexperience\b)"
    r"|\bexperience\b[^.\n]{0,30}?\b(\d{1,2})\s*(?:\+|(?:-|–|to)\s*\d{1,2}\+?)?\s*(?:years?|yrs?)\b",
    re.IGNORECASE,
)
_DEGREE = re.compile(
    r"\b(?:bachelor(?:['’]?s)?|bscs|bsse|bs degree|degree in|university degree|"
    r"bs(?:c)? (?:in|computer|software|information|data)|computer science degree)\b",
    re.IGNORECASE,
)
_NO_DEGREE = re.compile(r"\b(?:no degree|or equivalent|degree (?:is )?not)\b", re.IGNORECASE)
_BLOCKS = {"p", "br", "li", "ul", "ol", "div", "tr", "h1", "h2", "h3", "h4", "h5", "h6"}


@dataclass(frozen=True)
class Asks:
    required: list[str]
    preferred: list[str]
    min_years: int | None
    needs_degree: bool


def mentions_degree(text: str) -> bool:
    return bool(_DEGREE.search(text))


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
        elif tag in _BLOCKS:
            self.parts.append("\n- " if tag == "li" else "\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)
        elif tag in _BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(re.sub(r"\s+", " ", data))


def plain_text(html: str) -> str:
    """The words of a job ad without any of its HTML."""
    parser = _Text()
    parser.feed(html)
    parser.close()
    text = "".join(parser.parts)
    text = re.sub(r"[ \t]*\n[ \t]*", "\n", text)
    text = re.sub(r"\n-\s*\n+", "\n- ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _is_heading(line: str) -> bool:
    words = line.split()
    return len(words) <= 6 and not line.startswith("- ") and not line.endswith((".", ","))


def read_asks(text: str) -> Asks:
    required: dict[str, None] = {}
    preferred: dict[str, None] = {}
    under_preferred = False
    for line in (raw.strip() for raw in text.splitlines()):
        if not line:
            continue
        if _is_heading(line):
            under_preferred = bool(_PREFERRED.search(line))
        # Sentences, because "We use Python. Docker is a plus." holds both kinds.
        for sentence in re.split(r"(?<=[.;!?])\s+", line):
            wanted = under_preferred or _PREFERRED.search(sentence)
            for skill in skills_in_order(sentence):
                (preferred if wanted else required).setdefault(skill)
    years = [int(a or b) for a, b in _YEARS.findall(text)]
    return Asks(
        required=list(required),
        preferred=[skill for skill in preferred if skill not in required],
        # The lowest number is what someone needs at the least.
        min_years=min((year for year in years if year <= 20), default=None),
        needs_degree=bool(_DEGREE.search(text)) and not _NO_DEGREE.search(text),
    )


def fingerprint(title: str, company: str) -> str:
    words = re.findall(r"\w+", f"{title} | {company}".lower())
    noise = {"remote", "inc", "ltd", "llc", "pvt", "private", "limited", "gmbh"}
    kept = " ".join(word for word in words if word not in noise)
    return hashlib.sha256(kept.encode()).hexdigest()[:32]
