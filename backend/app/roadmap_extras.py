"""What AI and the link check added to the roadmaps, read from the database in one question."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models import TopicNote
from app.roadmaps import ROADS, Link, Road, Topic, read_road
from app.skills import file_name

# YouTube does not allow us to show older figures.
FIGURES_UNTIL = timedelta(days=30)

_READ = text("""
    select
        (select coalesce(jsonb_agg(to_jsonb(r) order by r.id), '[]') from app.ai_roadmaps r),
        (select coalesce(jsonb_agg(to_jsonb(f)), '[]') from app.link_facts f
            where f.gone or f.views is not null),
        (select coalesce(jsonb_agg(to_jsonb(l) order by l.id), '[]') from app.found_links l)
""")


@dataclass
class Extras:
    # Every roadmap that AI made or is making, as it is in the table.
    made: list[dict]
    facts: dict[str, dict]
    found: list[dict]

    def roads(self) -> dict[str, Road]:
        """Our own roadmaps and those of AI."""
        ours = dict(ROADS)
        for row in self.made:
            if row["status"] in ("linking", "ready"):
                ours.setdefault(row["skill"], read_road(row["skill"], row["content"]))
        return ours

    def row_of(self, skill: str) -> dict | None:
        """The row of a roadmap that AI made, or None for one of our own."""
        if skill in ROADS:
            return None
        return next((row for row in self.made if row["skill"] == skill), None)

    def is_gone(self, url: str) -> bool:
        return self.facts.get(url, {}).get("gone", False)

    def figures(self, url: str) -> dict[str, int | None]:
        """The views and likes of a video."""
        fact = self.facts.get(url)
        if not fact or datetime.fromisoformat(fact["checked_at"]) < _now() - FIGURES_UNTIL:
            return {"views": None, "likes": None}
        return {"views": fact["views"], "likes": fact["likes"]}

    def links_of(self, topic: Topic, made_by_ai: bool) -> list[tuple[Link, bool]]:
        """The links that work, and for each one if AI found it. The search comes last."""
        rows = [row for row in self.found if row["step"] == topic.id]
        instead = {row["instead_of"]: row for row in rows if row["instead_of"]}
        links = []
        for link in topic.links:
            if not self.is_gone(link.url):
                links.append((link, made_by_ai and "/results?" not in link.url))
            elif link.url in instead:
                links.append((_link(instead[link.url]), True))
        more = [(_link(row), True) for row in rows if not row["instead_of"]]
        return [pair for pair in (*links[:-1], *more, *links[-1:]) if not self.is_gone(pair[0].url)]

    def paid(self, skill: str) -> list[Link]:
        return [_link(row) for row in self.found if row["step"] == paid_step(skill)]


def _now() -> datetime:
    return datetime.now(UTC)


def _link(row: dict) -> Link:
    return Link(row["kind"], row["title"], row["source"], row["url"])


def paid_step(skill: str) -> str:
    """Paid courses are for a whole skill, not for one topic."""
    return f"{file_name(skill)[:-4]}/paid"


def read_extras(db: Session) -> Extras:
    made, facts, found = db.execute(_READ).one()
    return Extras(made, {fact["url"]: fact for fact in facts}, found)


# The explanations stay in memory, because they are long and almost never change. None means that
# the topic has none yet.
_notes: dict[str, dict | None] = {}


def notes_for(db: Session, steps: list[str]) -> dict[str, dict]:
    unknown = [step for step in steps if step not in _notes]
    if unknown:
        rows = db.execute(select(TopicNote.step, TopicNote.body).where(TopicNote.step.in_(unknown)))
        _notes.update(dict.fromkeys(unknown) | dict(rows.tuples().all()))
    return {step: body for step in steps if (body := _notes.get(step))}


def remember_note(step: str, body: dict | None) -> None:
    _notes[step] = body


def forget_notes() -> None:
    _notes.clear()
