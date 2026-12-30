"""Jobs from Adzuna, for a page that anyone can open.

Its terms allow listings without a licence only on a public page, free of charge, with "Adzuna"
as a link on every advert. So these jobs are never saved, never matched with a student, and never
counted. Showing them behind a sign-in needs a commercial licence.
"""

import logging
import time
from typing import Literal

import httpx

from app.config import get_settings
from app.job_ads import plain_text
from app.schemas import AdzunaJob, AdzunaOut
from app.source_tools import open_client, web_link

log = logging.getLogger(__name__)

Country = Literal["gb", "us", "ca", "au", "de", "sg"]
Field = Literal["software", "web", "mobile", "data", "internship"]
SEARCHES: dict[Field, str] = {
    "software": "software developer",
    "web": "web developer",
    "mobile": "mobile developer",
    "data": "data analyst",
    "internship": "software intern",
}
# Only a visitor's click asks Adzuna, and at most 60 different pages a day.
# shortcut: kept in memory, share it when the API runs on more than one server.
KEEP_FOR = 24 * 60 * 60
_kept: dict[tuple[str, str, bool], tuple[float, list[AdzunaJob]]] = {}


def find_jobs(country: Country, field: Field, remote: bool) -> AdzunaOut:
    settings = get_settings()
    if not (settings.adzuna_live and settings.adzuna_app_id and settings.adzuna_app_key):
        return AdzunaOut(ready=False, jobs=[])
    page = (country, field, remote)
    read_at, jobs = _kept.get(page, (0.0, []))
    if time.time() - read_at < KEEP_FOR:
        return AdzunaOut(ready=True, jobs=jobs)
    params = {
        "app_id": settings.adzuna_app_id,
        "app_key": settings.adzuna_app_key,
        "what": f"remote {SEARCHES[field]}" if remote else SEARCHES[field],
        "results_per_page": 50,
        "max_days_old": 30,
        "sort_by": "date",
    }
    try:
        with open_client() as client:
            answer = client.get(
                f"https://api.adzuna.com/v1/api/jobs/{country}/search/1",
                params=params,
                headers={"Accept": "application/json"},
            )
        answer.raise_for_status()
        jobs = [
            AdzunaJob(
                id=str(item["id"]),
                title=plain_text(item["title"]),
                company=(item.get("company") or {}).get("display_name") or "",
                place=(item.get("location") or {}).get("display_name") or "",
                summary=plain_text(item.get("description") or ""),
                url=item["redirect_url"],
                posted_at=item["created"],
            )
            for item in answer.json()["results"]
            if web_link(item.get("redirect_url"))
        ]
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
        # The address holds the key, so only the kind of error is written down.
        log.warning("Adzuna could not be read: %s", type(error).__name__)
        return AdzunaOut(ready=True, jobs=[], problem=True)
    _kept[page] = (time.time(), jobs)
    return AdzunaOut(ready=True, jobs=jobs)
