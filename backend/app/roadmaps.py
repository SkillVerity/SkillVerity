"""The roadmaps: what to learn for each skill, in order, from basic to advanced.

Our own text, one file for each skill in the folder roadmap_files. To improve a roadmap, change
its file. Every student sees the change at the next visit. A file looks like this:

    @ docs https://docs.python.org/3/        a short name for an address that is used often
    needs JavaScript medium                  learn this much of another skill first
    ## basic                                 a level
    # Functions | 4                          a topic, and about how many hours it takes
    Put code in small parts                  one line that says what you can do after it
    - Arguments and return                   the subtopics, in order
    seen state, forms                        parts of a library that show this (library_use.py)
    skill Testing                            the topic is about this other skill
    doc Title | docs/tutorial/               the official documentation
    read Title | https://...                 an article or an easier lesson
    do Title | https://...                   something to practise with
    watch Title | channel | video            a video on YouTube
    ! Expense tracker | 6                    the project at the end of a level
    A small program                          what to build
    - Add and delete an expense              what it must be able to do

A roadmap that AI wrote has the same form, but it is kept in the database (roadmap_writer.py).

We only link to other pages and never copy them. roadmap.sh is not used here: its terms allow a
link to its homepage only, which the website has.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal
from urllib.parse import quote_plus, urlsplit

from app.skills import NAMES, file_name

Level = Literal["basic", "medium", "advanced"]
LEVELS: tuple[Level, ...] = ("basic", "medium", "advanced")
Kind = Literal["doc", "read", "do", "watch"]
FOLDER = Path(__file__).with_name("roadmap_files")

# The name that people know a website by. The others show their address.
_SITES = {
    "docs.python.org": "Python documentation",
    "developer.mozilla.org": "MDN",
    "javascript.info": "The Modern JavaScript Tutorial",
    "www.w3schools.com": "W3Schools",
    "www.programiz.com": "Programiz",
    "exercism.org": "Exercism",
    "fullstackopen.com": "Full Stack Open",
    "www.digitalocean.com": "DigitalOcean",
    "missing.csail.mit.edu": "MIT: The Missing Semester",
    "blog.miguelgrinberg.com": "Miguel Grinberg",
    "jakevdp.github.io": "Python Data Science Handbook",
    "learn.microsoft.com": "Microsoft Learn",
    "git-scm.com": "Pro Git",
    "docs.github.com": "GitHub Docs",
    "overreacted.io": "Dan Abramov",
    "kentcdodds.com": "Kent C. Dodds",
    "martinfowler.com": "Martin Fowler",
    "stackoverflow.blog": "Stack Overflow Blog",
    "stripe.com": "Stripe Blog",
    "aws.amazon.com": "Amazon Web Services",
    "www.learnpytorch.io": "Learn PyTorch",
    "jalammar.github.io": "Jay Alammar",
    "use-the-index-luke.com": "Use The Index, Luke",
    "gobyexample.com": "Go by Example",
    "tutorial.djangogirls.org": "Django Girls",
    "portswigger.net": "PortSwigger Web Security Academy",
    "overthewire.org": "OverTheWire",
    "testdriven.io": "TestDriven.io",
    "refactoring.guru": "Refactoring.Guru",
}


@dataclass(frozen=True)
class Link:
    kind: Kind
    title: str
    source: str
    url: str


@dataclass
class Topic:
    """One thing to learn, or the project at the end of a level."""

    id: str
    title: str
    hours: int
    is_project: bool = False
    goal: str = ""
    subtopics: list[str] = field(default_factory=list)
    links: list[Link] = field(default_factory=list)
    seen: list[str] = field(default_factory=list)
    skill: str = ""


@dataclass
class Road:
    # Such as [("JavaScript", "medium")].
    needs: list[tuple[str, Level]] = field(default_factory=list)
    levels: dict[Level, list[Topic]] = field(default_factory=dict)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def source_of(url: str) -> str:
    host = urlsplit(url).netloc
    return _SITES.get(host, host.removeprefix("www."))


def _link(kind: Kind, text: str, short: dict[str, str]) -> Link:
    parts = [part.strip() for part in text.split(" | ")]
    if kind == "watch":
        title, channel, video = parts
        return Link(kind, title, channel, f"https://www.youtube.com/watch?v={video}")
    title, url = parts
    # "docs/tutorial/" starts with the short name of an address.
    name, slash, rest = url.partition("/")
    if name in short:
        url = short[name] + rest
    return Link(kind, title, source_of(url), url)


def _more_videos(skill: str, topic: Topic) -> Link:
    words = quote_plus(f"{skill} {topic.title} tutorial")
    url = f"https://www.youtube.com/results?search_query={words}"
    return Link("watch", "Find more videos about this", "YouTube search", url)


def read_road(skill: str, text: str) -> Road:
    """Turns one file into a roadmap. The start of this module explains the lines."""
    road = Road()
    short: dict[str, str] = {}
    level: Level = "basic"
    topic = None
    for line in filter(None, map(str.strip, text.splitlines())):
        mark, _, rest = line.partition(" ")
        if mark == "@":
            name, address = rest.split()
            short[name] = address
        elif mark == "needs":
            needed, _, how_far = rest.rpartition(" ")
            road.needs.append((needed, how_far))
        elif mark == "##":
            level = rest
            road.levels[level] = []
        elif mark in ("#", "!"):
            title, hours = rest.rsplit(" | ", 1)
            topic_id = f"{_slug(file_name(skill)[:-4])}/{level}/{_slug(title)}"
            topic = Topic(topic_id, title, int(hours), is_project=mark == "!")
            road.levels[level].append(topic)
        elif mark == "-":
            topic.subtopics.append(rest)
        elif mark == "seen":
            topic.seen = [part.strip() for part in rest.split(",")]
        elif mark == "skill":
            topic.skill = rest
        elif mark in ("doc", "read", "do", "watch"):
            topic.links.append(_link(mark, rest, short))
        else:
            topic.goal = line.removeprefix("goal ")
    for topics in road.levels.values():
        for topic in topics:
            if not topic.is_project:
                topic.links.append(_more_videos(skill, topic))
    return road


ROADS = {
    skill: read_road(skill, (FOLDER / file_name(skill)).read_text(encoding="utf-8"))
    for skill in NAMES
}


def topics_of(roads: dict[str, Road]) -> dict[str, Topic]:
    return {
        topic.id: topic
        for road in roads.values()
        for topics in road.levels.values()
        for topic in topics
    }


TOPICS = topics_of(ROADS)


def all_links(topics: Iterable[Topic] = TOPICS.values()) -> list[str]:
    """Every page we send students to, each one once. The searches on YouTube always work."""
    links = [link.url for topic in topics for link in topic.links]
    return [url for url in dict.fromkeys(links) if "/results?" not in url]


def address_to_check(url: str) -> str:
    """YouTube answers "fine" even for a video that is gone, so ask its own lookup instead."""
    if url.startswith("https://www.youtube.com/watch"):
        return f"https://www.youtube.com/oembed?format=json&url={url}"
    return url
