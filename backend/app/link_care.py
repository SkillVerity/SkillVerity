"""Keeps the links in the roadmaps good. Each task here runs beside the API, at its own pace.

- check_links: once a week, opens every page. One that is gone is hidden from students.
- repair_links: looks for a page that can replace one that is gone.
- add_missing_links: for a roadmap of AI, when the first search did not find enough.
- add_paid_courses: paid courses on Udemy and Coursera for each skill.
- refresh_videos and add_videos: views, likes and new videos. Only with a key for YouTube.
"""

import logging
import random
import time
from collections.abc import Callable
from datetime import timedelta

import httpx
from sqlalchemy import func, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import ai
from app.config import get_settings
from app.db import get_engine
from app.events import OFFICIAL
from app.job_sources import LINKS, claim, finish
from app.link_finder import (
    CHOOSE_AT_ONCE,
    ENOUGH_VIEWS,
    Want,
    best_videos,
    find_links,
    find_paid_courses,
    open_browser,
    read_videos,
    video_id,
    video_url,
)
from app.models import FoundLink, LinkFact
from app.roadmap_extras import Extras, paid_step, read_extras
from app.roadmaps import Link, Topic, address_to_check, all_links, topics_of
from app.source_tools import open_client

log = logging.getLogger(__name__)

# YouTube allows 100 searches a day. The others are for new roadmaps.
NEW_VIDEOS_A_DAY = 40
VIDEOS_AT_ONCE = 8
# Two skills fit in one request to the AI service.
PAID_AT_ONCE = 2


def _skill_of(extras: Extras) -> dict[str, str]:
    """The skill that each topic belongs to."""
    return {
        topic.id: skill
        for skill, road in extras.roads().items()
        for topics in road.levels.values()
        for topic in topics
    }


def _save_facts(db: Session, facts: list[dict]) -> None:
    if not facts:
        return
    row = insert(LinkFact).values(facts)
    changes = {name: row.excluded[name] for name in facts[0] if name != "url"}
    changes["checked_at"] = func.now()
    db.execute(row.on_conflict_do_update(index_elements=["url"], set_=changes))


def _save_link(db: Session, step: str, link: Link, instead_of: str | None = None) -> None:
    db.execute(
        insert(FoundLink)
        .values(
            step=step,
            kind=link.kind,
            title=link.title,
            source=link.source,
            url=link.url,
            instead_of=instead_of,
        )
        .on_conflict_do_nothing()
    )


def check_links() -> None:
    """Once a week, see if the pages in our roadmaps and official programmes are still there."""
    with Session(get_engine()) as db:
        if not claim(db, LINKS, timedelta(days=7)):
            return
        extras = read_extras(db)
    links = all_links(topics_of(extras.roads()).values())
    links += [row["url"] for row in extras.found]
    links += [item["url"] for item in OFFICIAL["opportunities"]]
    gone = []
    with open_client() as client:
        for number, link in enumerate(links):
            if number:
                time.sleep(1)
            try:
                if client.get(address_to_check(link)).status_code in (404, 410):
                    gone.append(link)
            except httpx.HTTPError:
                log.info("A learning page did not answer: %s", link)
    with Session(get_engine()) as db:
        # A page that works again is shown again.
        db.execute(update(LinkFact).where(LinkFact.url.not_in(gone)).values(gone=False))
        _save_facts(db, [{"url": link, "gone": True} for link in dict.fromkeys(gone)])
        db.commit()
    finish(
        LINKS,
        len(links) - len(gone),
        f"These pages are gone: {', '.join(gone)}." if gone else None,
        keep_found=True,
    )


def _work(name: str, every: timedelta, ready: bool, work: Callable[[Session, Extras], None]):
    """Runs a task when its time has come. When a service is busy, it tries again next time."""
    if not ready:
        return
    with Session(get_engine()) as db:
        if not claim(db, name, every):
            return
        problem = None
        try:
            work(db, read_extras(db))
            db.commit()
        except ai.AiUnavailable as error:
            problem = str(error)
        except httpx.HTTPError as error:
            # The name is enough: the text of the error can hold our key.
            problem = f"YouTube did not answer ({type(error).__name__})."
    finish(name, 0, problem)


def _can_search() -> bool:
    return ai.is_ready() and bool(get_settings().ai_search_model)


def repair_links() -> None:
    _work("repairs", timedelta(hours=3), _can_search(), _repair_one)


def _repair_one(db: Session, extras: Extras) -> None:
    replaced = {row["instead_of"] for row in extras.found}
    skills = _skill_of(extras)
    for step, topic in topics_of(extras.roads()).items():
        for link in topic.links:
            if extras.is_gone(link.url) and link.url not in replaced:
                new = _replacement(skills[step], topic, link)
                if new:
                    _save_link(db, step, new, instead_of=link.url)
                return


def _replacement(skill: str, topic: Topic, old: Link) -> Link | None:
    have = {link.url for link in topic.links}
    found = find_links([Want(skill, topic.title, topic.subtopics)])[0]
    new = [link for link in found if link.url not in have]
    # The same kind of page when there is one.
    return next((link for link in new if link.kind == old.kind), new[0] if new else None)


def add_missing_links() -> None:
    _work("missing links", timedelta(minutes=30), _can_search(), _links_for_some)


def _links_for_some(db: Session, extras: Extras) -> None:
    """Links for a few topics of AI that have only the search on YouTube."""
    for row in extras.made:
        if row["status"] != "ready":
            continue
        road = extras.roads()[row["skill"]]
        left = [
            topic
            for topic in topics_of({row["skill"]: road}).values()
            if not topic.is_project and len(extras.links_of(topic, made_by_ai=True)) < 2
        ][:CHOOSE_AT_ONCE]
        if left:
            wants = [Want(row["skill"], topic.title, topic.subtopics) for topic in left]
            for topic, links in zip(left, find_links(wants), strict=True):
                for link in links:
                    _save_link(db, topic.id, link)
            return


def add_paid_courses() -> None:
    _work("paid courses", timedelta(hours=1), _can_search(), _paid_for_some)


def _paid_for_some(db: Session, extras: Extras) -> None:
    have = {row["step"] for row in extras.found}
    left = [skill for skill in extras.roads() if paid_step(skill) not in have][:PAID_AT_ONCE]
    for skill, links in zip(left, find_paid_courses(left) if left else [], strict=False):
        for link in links:
            _save_link(db, paid_step(skill), link)


def _has_youtube() -> bool:
    return bool(get_settings().youtube_api_key)


def refresh_videos() -> None:
    _work("video figures", timedelta(days=7), _has_youtube(), _read_all_figures)


def _read_all_figures(db: Session, extras: Extras) -> None:
    links = all_links(topics_of(extras.roads()).values()) + [row["url"] for row in extras.found]
    ids = [video for video in dict.fromkeys(map(video_id, links)) if video]
    with open_browser() as client:
        videos = read_videos(client, ids)
    _save_facts(
        db,
        [
            {
                "url": video_url(video),
                "gone": video not in videos,
                "views": videos[video].views if video in videos else None,
                "likes": videos[video].likes if video in videos else None,
            }
            for video in ids
        ],
    )
    for video in videos.values():
        # YouTube wants its titles to be fresh too.
        db.execute(update(FoundLink).where(FoundLink.url == video.url).values(title=video.title))


def add_videos() -> None:
    _work("new videos", timedelta(days=1), _has_youtube(), _find_new_videos)


def _find_new_videos(db: Session, extras: Extras) -> None:
    """A well liked video for each topic that has none."""
    skills = _skill_of(extras)
    have = {row["step"] for row in extras.found if row["kind"] == "watch"}
    left = [
        topic
        for step, topic in topics_of(extras.roads()).items()
        if not topic.is_project
        and step not in have
        and not any(
            (extras.figures(link.url)["views"] or 0) >= ENOUGH_VIEWS for link in topic.links
        )
    ]
    # In any order, so a topic without a good video does not keep the others waiting.
    left = random.sample(left, min(len(left), NEW_VIDEOS_A_DAY))
    with open_browser() as client:
        for start in range(0, len(left), VIDEOS_AT_ONCE):
            group = left[start : start + VIDEOS_AT_ONCE]
            wants = [Want(skills[topic.id], topic.title, topic.subtopics) for topic in group]
            for topic, video in zip(group, best_videos(client, wants), strict=True):
                if video:
                    _save_link(db, topic.id, Link("watch", video.title, video.channel, video.url))
                    facts = {"gone": False, "views": video.views, "likes": video.likes}
                    _save_facts(db, [{"url": video.url, **facts}])
            db.commit()


TASKS = (repair_links, add_missing_links, add_paid_courses, refresh_videos, add_videos)
