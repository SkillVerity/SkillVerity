"""Opportunities that need no key:

- official_opportunities.json: programmes we checked by hand on the organiser's own page.
- Codeforces: its public list of coming contests.
- Pakistan Hackathons: its public list, read once a day, with credit.
- developers.events: a community list of technology events, free to reuse (MIT) with credit.
"""

import json
import re
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

from app.source_tools import get, web_link

OFFICIAL = json.loads(
    (Path(__file__).parent / "official_opportunities.json").read_text(encoding="utf8")
)
EVENTS_AHEAD = timedelta(days=90)
# Hackathons that university students in general cannot join.
_NOT_FOR_ALL = re.compile(r"\b(?:teens?|teen-only|school students|jamaats?)\b", re.I)


def _moment(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def official(_: httpx.Client) -> Iterator[dict]:
    """Programmes without a closing date are only shown until someone has to check them again."""
    now = datetime.now(UTC)
    for item in OFFICIAL["opportunities"]:
        closes = _moment(item.get("closes_at"))
        if (closes or _moment(OFFICIAL["check_again"])) <= now:
            continue
        yield {
            "source": "official",
            "external_id": item["id"],
            "kind": item["kind"],
            "title": item["title"],
            "organiser": item["organiser"],
            "summary": item["summary"],
            "place": item["place"],
            "url": item["url"],
            "starts_at": _moment(item.get("opens_at")),
            "closes_at": closes,
        }


def codeforces(client: httpx.Client) -> Iterator[dict]:
    answer = get(client, "https://codeforces.com/api/contest.list", params={"gym": "false"})
    for item in answer.json()["result"]:
        if item["phase"] != "BEFORE" or "startTimeSeconds" not in item:
            continue
        starts = datetime.fromtimestamp(item["startTimeSeconds"], UTC)
        yield {
            "source": "codeforces",
            "external_id": str(item["id"]),
            "kind": "competition",
            "title": item["name"][:200],
            "organiser": "Codeforces",
            "summary": "An online programming contest. Register on Codeforces before it starts.",
            "place": "Online",
            "url": f"https://codeforces.com/contests/{item['id']}",
            "starts_at": starts,
            "closes_at": starts,
        }


def online_events(client: httpx.Client) -> Iterator[dict]:
    """Events in English that a student in Pakistan can join: online, or in the country."""
    now = datetime.now(UTC)
    for item in get(client, "https://developers.events/all-events.json").json():
        starts = datetime.fromtimestamp(item["date"][0] / 1000, UTC)
        place, link = item.get("location") or "", web_link(item.get("hyperlink"))
        here = "pakistan" in place.lower()
        english = {"key": "language", "value": "english"} in (item.get("tags") or [])
        if not (now < starts < now + EVENTS_AHEAD and link and item.get("status") == "open"):
            continue
        if not here and not (english and "online" in place.lower()):
            continue
        name = re.sub(r"\s+", " ", item["name"]).strip()[:200]
        yield {
            "source": "events",
            # The list has no ids. The same event has the same page and day.
            "external_id": f"{link} {starts:%Y-%m-%d}"[:600],
            "kind": "hackathon" if re.search(r"\bhackathon\b", name, re.I) else "event",
            "title": name,
            "organiser": "the event's own team",
            "summary": "A technology event. Check the price and how to join on its own page.",
            "place": place if here else "Online",
            "url": link,
            "starts_at": starts,
            "closes_at": starts,
        }


def _registration_closes(event: dict) -> datetime | None:
    """The end of the last day to register, when the list gives one."""
    for step in event.get("schedule") or []:
        if step.get("date") and "registration closes" in step["event"].lower():
            return datetime.fromisoformat(f"{step['date']}T23:59:00+05:00")
    return None


def pakistan_hackathons(client: httpx.Client) -> Iterator[dict]:
    now = datetime.now(UTC)
    for item in get(client, "https://pakistanhackathons.com/data.json").json()["events"]:
        link = web_link(item.get("registration_url")) or web_link(item.get("url"))
        if item.get("status") != "published" or not item.get("start_at") or not link:
            continue
        if _NOT_FOR_ALL.search(item.get("event_summary") or ""):
            continue
        starts = datetime.fromisoformat(item["start_at"])
        closes = _registration_closes(item) or starts
        if closes <= now:
            continue
        location = item.get("location") or {}
        yield {
            "source": "pakistan-hackathons",
            "external_id": item["id"],
            "kind": "hackathon",
            "title": item["title"][:200],
            "organiser": (item.get("organizer") or "the event's own team")[:160],
            "summary": "Check who can join, the closing date and the price on its own page.",
            "place": location.get("city") or "Online",
            "url": link,
            "starts_at": starts,
            "closes_at": closes,
        }
