"""Opportunities that need no key:

- official_opportunities.json: programmes we checked by hand on the organiser's own page.
- Codeforces: its public list of coming contests.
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
