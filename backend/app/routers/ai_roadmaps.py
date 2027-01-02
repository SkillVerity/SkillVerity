"""The admin screen for what AI made in the roadmaps. Students see it before an admin does, so an
admin can change or remove everything here."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app import ai
from app.auth import Admin
from app.config import get_settings
from app.db import DbSession
from app.models import AiRoadmap, FoundLink, TopicNote, log_action
from app.roadmap_extras import forget_notes, read_extras
from app.roadmap_writer import why_not_right
from app.roadmaps import topics_of
from app.schemas import AiRoadmapRow, AiRoadmapsPage, ReplacedLink, RoadmapText

router = APIRouter(prefix="/admin/roadmaps", tags=["admin"])


@router.get("")
def read_page(_: Admin, db: DbSession) -> AiRoadmapsPage:
    extras = read_extras(db)
    topics = topics_of(extras.roads())
    replaced = [
        ReplacedLink(
            id=row["id"],
            topic=topics[row["step"]].title if row["step"] in topics else row["step"],
            old=row["instead_of"],
            title=row["title"],
            url=row["url"],
        )
        for row in extras.found
        if row["instead_of"] and extras.is_gone(row["instead_of"])
    ]
    have = {link.old for link in replaced}
    return AiRoadmapsPage(
        ai=ai.is_ready(),
        youtube=bool(get_settings().youtube_api_key),
        # The ones that nobody checked come first, and the newest of those at the top.
        roadmaps=sorted(
            (AiRoadmapRow(**row, name=row["skill"] or row["asked"]) for row in extras.made),
            key=lambda row: (row.accepted, -row.id),
        ),
        replaced=replaced,
        gone=[url for url in extras.facts if extras.is_gone(url) and url not in have],
        explained=db.scalar(select(func.count()).select_from(TopicNote)),
        topics=sum(not topic.is_project for topic in topics.values()),
    )


def _find(db: Session, number: int) -> AiRoadmap:
    row = db.get(AiRoadmap, number)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This roadmap was not found.")
    return row


@router.put("/{number}", status_code=status.HTTP_204_NO_CONTENT)
def save_roadmap(number: int, body: RoadmapText, admin: Admin, db: DbSession) -> None:
    """Saves the text, changed or not. After this, students see that a person checked it."""
    row = _find(db, number)
    if not row.skill:
        raise HTTPException(status.HTTP_409_CONFLICT, "AI did not finish this roadmap.")
    if problem := why_not_right(row.skill, body.content):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, problem)
    row.content = body.content
    row.accepted = True
    log_action(db, admin.id, "roadmap.checked", skill=row.skill)
    db.commit()


@router.delete("/{number}", status_code=status.HTTP_204_NO_CONTENT)
def remove_roadmap(number: int, admin: Admin, db: DbSession) -> None:
    """Nobody sees it any more. When someone asks for the skill again, AI makes a new one."""
    row = _find(db, number)
    log_action(db, admin.id, "roadmap.removed", skill=row.skill or row.asked)
    if row.skill:
        steps = list(topics_of({row.skill: read_extras(db).roads()[row.skill]}))
        db.execute(delete(TopicNote).where(TopicNote.step.in_(steps)))
    db.delete(row)
    db.commit()
    forget_notes()


@router.delete("/links/{number}", status_code=status.HTTP_204_NO_CONTENT)
def remove_link(number: int, admin: Admin, db: DbSession) -> None:
    """Removes a page that AI found."""
    link = db.get(FoundLink, number)
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This link was not found.")
    log_action(db, admin.id, "roadmap.link_removed", note=link.url)
    db.delete(link)
    db.commit()
