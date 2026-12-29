"""Finds skills in a CV. The text is only searched for names, so nothing written in it
can change a rule or a score."""

import io
import re
import zipfile
from xml.etree import ElementTree

from pypdf import PdfReader

from app.cv_files import PDF, detect_type
from app.scoring import RULES, Evidence
from app.skills import find_skills

MAX_PAGES = 10
MAX_XML_BYTES = 10 * 1024 * 1024
MAX_CHARACTERS = 60_000
_WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

# A line that says what the person did, not only that they know a name.
_ACTION = re.compile(
    r"\b(?:automated|built|coded|created|deployed|designed|developed|implemented|improved|"
    r"integrated|launched|led|made|maintained|migrated|optimi[sz]ed|programmed|refactored|"
    r"shipped|tested|trained|wrote)\b",
    re.IGNORECASE,
)
_BULLET = re.compile(r"^[\s•●▪◦‣·*–—-]+")
_MIN_WORDS = 5


class UnreadableCv(Exception):
    pass


def _pdf_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages[:MAX_PAGES])


def _docx_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive, archive.open("word/document.xml") as file:
        xml = file.read(MAX_XML_BYTES + 1)
    # Word never writes a document type, and refusing it blocks files built to use up memory.
    if len(xml) > MAX_XML_BYTES or b"<!DOCTYPE" in xml or b"<!ENTITY" in xml:
        raise UnreadableCv
    root = ElementTree.fromstring(xml)  # noqa: S314
    return "\n".join(
        "".join(node.text or "" for node in paragraph.iter(f"{_WORD}t"))
        for paragraph in root.iter(f"{_WORD}p")
    )


def read_text(data: bytes) -> str:
    try:
        text = _pdf_text(data) if detect_type(data) == PDF else _docx_text(data)
    except Exception as error:  # A damaged file can fail in many ways inside the readers.
        raise UnreadableCv from error
    text = text.replace("\x00", "")[:MAX_CHARACTERS]
    if len(text.split()) < 20:
        raise UnreadableCv  # Usually a scanned picture with no text in it.
    return text


def _lines(text: str) -> list[str]:
    """Put sentences back together that the page layout split over several lines."""
    lines: list[str] = []
    for raw in text.splitlines():
        line = " ".join(raw.split())
        if not line:
            lines.append("")
        elif lines and lines[-1] and line[0].islower() and not _BULLET.match(raw):
            lines[-1] += " " + line
        else:
            lines.append(line)
    return [_BULLET.sub("", line) for line in lines if line]


def cv_evidence(text: str) -> list[Evidence]:
    depth = RULES["cv_depth"]
    described: list[Evidence] = []
    named: dict[str, Evidence] = {}
    seen: set[str] = set()
    for line in _lines(text):
        if line.lower() in seen:
            continue  # Repeating a line does not earn more.
        seen.add(line.lower())
        did_it = len(line.split()) >= _MIN_WORDS and _ACTION.search(line)
        quote = line if len(line) <= 160 else line[:157].rstrip() + "..."
        for skill in sorted(find_skills(line)):
            if did_it:
                described.append(
                    Evidence(skill, "cv", f"“{quote}”", "Described in your CV", depth["described"])
                )
            else:
                named.setdefault(
                    skill, Evidence(skill, "cv", f"“{quote}”", "Named in your CV", depth["named"])
                )
    shown = {item.skill for item in described}
    # A bare name only counts when no line says what was done with the skill.
    return described + [item for skill, item in named.items() if skill not in shown]
