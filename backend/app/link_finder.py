"""Finds learning pages and videos on the web, and checks that they open.

AI never writes an address. It searches, we make a numbered list of what was found, and it only
chooses numbers from that list. Views and likes come from YouTube itself.
"""

import logging
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

import httpx
from pydantic import BaseModel

from app import ai
from app.config import get_settings
from app.roadmaps import Kind, Link, address_to_check, source_of

log = logging.getLogger(__name__)

# One request to the AI service holds this many searches, or the choice for this many topics.
SEARCHES_AT_ONCE = 6
CHOOSE_AT_ONCE = 4
# A video needs this many views before we suggest it.
ENOUGH_VIEWS = 10_000
# roadmap.sh does not allow deep links. The others ask for money or an account.
NOT_THESE = ("roadmap.sh", "udemy.com", "coursera.org", "medium.com", "scribd.com", "quora.com")
# The start of a page about one course, in the order that we search.
PAID = (
    ("https://www.udemy.com/course/", "Udemy"),
    ("https://www.coursera.org/learn/", "Coursera"),
)
BROWSER = {"User-Agent": "Mozilla/5.0 (compatible; SkillVerity)", "Accept-Language": "en"}

CHOOSE = """You choose free learning resources for students who look for a first job in software.
You get topics, and for each topic a numbered list of pages that a web search found.
For each topic give the numbers of the best ones:
"documentation": one or two pages of the official documentation that teach exactly this topic.
"articles": up to two clear articles or tutorials by others, good for a beginner.
"videos": up to two videos that teach exactly this topic in English. Prefer many views and likes
when they are given.
"practice": at most one page with exercises that fit this topic.
Leave a list empty when nothing fits. Never choose a page about another topic, a paid course, a
list of links, a page for an old version or an advertisement.
Use only the numbers of that topic or of PRACTICE."""


CHOOSE_VIDEO = """You choose videos for a learning roadmap. You get topics with their subtopics, and
for each topic a numbered list of popular videos. For each topic give "video": the number of the
one video that really teaches this topic, or -1 when none does. The title must be about the topic
itself. A general course, a video about another topic, news and opinions do not fit. English is
best. Urdu and Hindi are good too."""


@dataclass
class Want:
    """One topic that needs links."""

    skill: str
    title: str
    subtopics: list[str]


@dataclass
class Found:
    title: str
    url: str
    channel: str = "YouTube"
    views: int | None = None
    likes: int | None = None


class _Choice(BaseModel):
    topic: int
    documentation: list[int]
    articles: list[int]
    videos: list[int]
    practice: list[int]


class _Choices(BaseModel):
    topics: list[_Choice]


class _VideoChoice(BaseModel):
    topic: int
    video: int


class _VideoChoices(BaseModel):
    topics: list[_VideoChoice]


def open_browser() -> httpx.Client:
    return httpx.Client(headers=BROWSER, timeout=20, follow_redirects=True)


def video_id(url: str) -> str | None:
    parts = urlsplit(url)
    if parts.netloc in ("www.youtube.com", "youtube.com", "m.youtube.com"):
        return parse_qs(parts.query).get("v", [None])[0]
    return parts.path.strip("/") if parts.netloc == "youtu.be" else None


def video_url(video: str) -> str:
    return f"https://www.youtube.com/watch?v={video}"


def _usable(url: str) -> bool:
    """A normal page on the public web that we may link to."""
    parts = urlsplit(url)
    host = parts.hostname or ""
    return (
        parts.scheme == "https"
        and parts.netloc == host
        and "." in host
        and not host.replace(".", "").isdigit()
        and not any(host == site or host.endswith(f".{site}") for site in NOT_THESE)
        and not any(letter.isspace() for letter in url)
    )


# --- YouTube ---


def _ask_youtube(client: httpx.Client, what: str, **params) -> list[dict]:
    # In a header, so the key is never part of an address that ends up in a log.
    headers = {"X-Goog-Api-Key": get_settings().youtube_api_key}
    answer = client.get(
        f"https://www.googleapis.com/youtube/v3/{what}", params=params, headers=headers
    )
    answer.raise_for_status()
    return answer.json().get("items", [])


def read_videos(client: httpx.Client, ids: list[str]) -> dict[str, Found]:
    """The title, views and likes of each video. One that is gone is left out."""
    found = {}
    for start in range(0, len(ids), 50):
        some = ",".join(ids[start : start + 50])
        for item in _ask_youtube(client, "videos", part="snippet,statistics", id=some):
            numbers = item["statistics"]
            found[item["id"]] = Found(
                title=item["snippet"]["title"],
                url=video_url(item["id"]),
                channel=item["snippet"]["channelTitle"],
                views=int(numbers["viewCount"]) if "viewCount" in numbers else None,
                # The owner of a video can hide its likes.
                likes=int(numbers["likeCount"]) if "likeCount" in numbers else None,
            )
    return found


def find_videos(client: httpx.Client, words: str) -> list[Found]:
    """The videos that fit these words and were watched often. The most liked come first."""
    items = _ask_youtube(
        client, "search", part="id", q=words, type="video", maxResults=15,
        relevanceLanguage="en", safeSearch="strict",
    )  # fmt: skip
    videos = read_videos(client, [item["id"]["videoId"] for item in items])
    good = [video for video in videos.values() if (video.views or 0) >= ENOUGH_VIEWS]
    return sorted(good, key=lambda video: video.likes or 0, reverse=True)[:5]


def best_videos(client: httpx.Client, wants: list[Want]) -> list[Found | None]:
    """One popular video for each topic. YouTube finds them, and AI chooses by topic."""
    pages: list[Found] = []
    parts = []
    for number, want in enumerate(wants):
        lines = [f"TOPIC {number}: {want.skill}, {want.title}", ", ".join(want.subtopics)]
        for item in find_videos(client, f"{want.skill} {want.title} tutorial"):
            lines.append(_describe(len(pages), item))
            pages.append(item)
        parts.append("\n".join(lines))
    answer = ai.ask(CHOOSE_VIDEO, "\n\n".join(parts), _VideoChoices, patient=True)
    chosen = {choice.topic: choice.video for choice in answer.topics}
    numbers = [chosen.get(number, -1) for number in range(len(wants))]
    return [pages[number] if 0 <= number < len(pages) else None for number in numbers]


# --- Search, choose and check ---


def _try_search(lines: list[str]) -> list[list[tuple[str, str]]]:
    """One search that fails must not cost the topics that were found already."""
    try:
        return ai.search_web(lines)
    except ai.AiUnavailable as error:
        log.warning("A search for links was skipped: %s", error)
        return []


def _search(client: httpx.Client, wants: list[Want]) -> list[list[Found]]:
    """What the web has for each topic."""
    with_youtube = bool(get_settings().youtube_api_key)
    found: list[list[Found]] = []
    at_once = SEARCHES_AT_ONCE // (2 if with_youtube else 3)
    for start in range(0, len(wants), at_once):
        group = wants[start : start + at_once]
        lines = []
        for want in group:
            about = f"{want.skill} {want.title}"
            lines += [f"{about} official documentation", f"{about} free tutorial article"]
            if not with_youtube:
                lines.append(f"youtube {about} video")
        results = _try_search(lines)
        each = len(lines) // len(group)
        for number, want in enumerate(group):
            pages = [page for some in results[number * each : (number + 1) * each] for page in some]
            links = {url: Found(title, url) for title, url in pages if _usable(url)}
            found.append(list(links.values()))
            if with_youtube:
                found[-1] += _videos_for(client, want)
    return found


def _videos_for(client: httpx.Client, want: Want) -> list[Found]:
    about = f"{want.skill} {want.title}"
    try:
        return find_videos(client, f"{about} tutorial")
    except httpx.HTTPError:
        # The searches of today are used up. The web search finds videos too, without figures.
        pages = [page for some in _try_search([f"youtube {about} video"]) for page in some]
        return [Found(title, url) for title, url in pages if video_id(url)]


def _describe(number: int, item: Found) -> str:
    views = f", {item.views} views, {item.likes or 0} likes" if item.views else ""
    return f"{number}. {item.title[:90]} ({urlsplit(item.url).netloc}{views})"


def _check(client: httpx.Client, kind: Kind, item: Found) -> Link | None:
    """Opens the page. Returns nothing when it does not work."""
    try:
        answer = client.get(address_to_check(item.url))
        if answer.status_code != 200:
            return None
        title, source = item.title, source_of(item.url)
        if kind == "watch":
            # YouTube tells us the real title and channel.
            title, source = answer.json()["title"], answer.json()["author_name"]
    except (httpx.HTTPError, ValueError, KeyError):
        return None
    # " | " separates the parts of a line in a roadmap.
    clean = [" ".join(text.replace("|", "-").split())[:120] for text in (title, source)]
    return Link(kind, *clean, item.url)


def find_links(wants: list[Want]) -> list[list[Link]]:
    """Good links for each topic, in the order of the topics."""
    links: list[list[Link]] = []
    with open_browser() as client:
        found = _search(client, wants)
        results = _try_search([f"{wants[0].skill} free online exercises to practise"])
        practice = [Found(*page) for page in (results[0] if results else []) if _usable(page[1])]
        for start in range(0, len(wants), CHOOSE_AT_ONCE):
            group = range(start, min(start + CHOOSE_AT_ONCE, len(wants)))
            # The number that AI sees for each page.
            pages: list[Found] = []
            parts = []
            for number in group:
                want = wants[number]
                lines = [f"TOPIC {number}: {want.skill}, {want.title}", ", ".join(want.subtopics)]
                for item in found[number]:
                    lines.append(_describe(len(pages), item))
                    pages.append(item)
                parts.append("\n".join(lines))
            lines = ["PRACTICE"]
            for item in practice:
                lines.append(_describe(len(pages), item))
                pages.append(item)
            parts.append("\n".join(lines))
            try:
                answer = ai.ask(CHOOSE, "\n\n".join(parts), _Choices, patient=True)
                chosen = {choice.topic: choice for choice in answer.topics}
            except ai.AiUnavailable as error:
                log.warning("No links were chosen for some topics: %s", error)
                chosen = {}
            for number in group:
                links.append(_open_chosen(client, chosen.get(number), pages))
    return links


def find_paid_courses(skills: list[str]) -> list[list[Link]]:
    """Courses on Udemy and Coursera for each skill. They cost money, and we show no price:
    it changes all the time, and the course page has the right one."""
    lines = [
        line for skill in skills for line in (f"udemy {skill} course", f"coursera {skill} course")
    ]
    results = ai.search_web(lines)
    courses = []
    for number in range(len(skills)):
        links: dict[str, Link] = {}
        for pages, (start, site) in zip(results[number * 2 : number * 2 + 2], PAID, strict=False):
            good = [(title, url) for title, url in pages if url.startswith(start)]
            for title, url in good[:3]:
                name = title.removesuffix("| Coursera").replace("|", "-").strip()
                links[url] = Link("read", name[:120], site, url)
        courses.append(list(links.values()))
    return courses


def _open_chosen(client: httpx.Client, choice: _Choice | None, pages: list[Found]) -> list[Link]:
    if choice is None:
        return []
    kinds: list[tuple[Kind, list[int]]] = [
        ("doc", choice.documentation[:2]),
        ("read", choice.articles[:2]),
        ("do", choice.practice[:1]),
        ("watch", choice.videos[:2]),
    ]
    links: dict[str, Link] = {}
    for kind, numbers in kinds:
        for number in numbers:
            if not 0 <= number < len(pages):
                continue
            item = pages[number]
            video = video_id(item.url)
            # A video is only good as a video, and the other way round.
            if bool(video) != (kind == "watch"):
                continue
            if video:
                item = Found(item.title, video_url(video))
            link = _check(client, kind, item) if item.url not in links else None
            if link:
                links[link.url] = link
    return list(links.values())
