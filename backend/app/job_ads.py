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


# How a line of a list can start in an ad that was pasted as plain text.
_LIST_MARKS = ("-", "–", "•", "*", "·", "▪", "●", "◦")


def _is_heading(line: str) -> bool:
    """A short line that starts a new part, such as "Requirements" or "Nice to have:"."""
    if len(line.split()) > 6 or line.startswith(_LIST_MARKS) or line.endswith((".", ",")):
        return False
    # "Docker, React" is short too, but it is an item of a list that has no marks.
    names_skill = bool(skills_in_order(line))
    return not names_skill or line.endswith(":") or bool(_PREFERRED.match(line))


def read_asks(text: str) -> Asks:
    """Finds the skills, years and degree that a job ad asks for."""
    required: list[str] = []
    preferred: list[str] = []
    under_preferred = False
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        # Everything under a heading such as "Nice to have" is preferred, until the next heading.
        if _is_heading(line):
            under_preferred = bool(_PREFERRED.search(line))
        # Look at each sentence, because "We use Python. Docker is a plus." holds both kinds.
        for sentence in re.split(r"(?<=[.;!?])\s+", line):
            is_preferred = under_preferred or _PREFERRED.search(sentence)
            skills = preferred if is_preferred else required
            for skill in skills_in_order(sentence):
                if skill not in skills:
                    skills.append(skill)

    # The pattern finds "3 years of experience" and "experience of 3 years".
    years = []
    for before, after in _YEARS.findall(text):
        number = int(before or after)
        if number <= 20:
            years.append(number)

    return Asks(
        required=required,
        preferred=[skill for skill in preferred if skill not in required],
        # The lowest number is what someone needs at the least.
        min_years=min(years) if years else None,
        needs_degree=bool(_DEGREE.search(text)) and not _NO_DEGREE.search(text),
    )


def fingerprint(title: str, company: str) -> str:
    words = re.findall(r"\w+", f"{title} | {company}".lower())
    noise = {"remote", "inc", "ltd", "llc", "pvt", "private", "limited", "gmbh"}
    kept = " ".join(word for word in words if word not in noise)
    return hashlib.sha256(kept.encode()).hexdigest()[:32]
