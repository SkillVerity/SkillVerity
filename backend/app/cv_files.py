"""Checks CV files and keeps them in a private Supabase Storage bucket."""

import io
import re
import uuid
import zipfile
from functools import lru_cache

import httpx
from fastapi import HTTPException, status

from app.auth import Account
from app.config import get_settings

BUCKET = "cvs"
MAX_BYTES = 5 * 1024 * 1024
PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
EXTENSIONS = {PDF: "pdf", DOCX: "docx"}


def detect_type(data: bytes) -> str | None:
    """Look at the content, because a file name or browser label can say anything."""
    if data.startswith(b"%PDF-"):
        return PDF
    if data.startswith(b"PK"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                if "word/document.xml" in archive.namelist():
                    return DOCX
        except zipfile.BadZipFile:
            return None
    return None


def clean_filename(name: str | None) -> str:
    base = re.split(r"[\\/]", name or "")[-1]
    printable = "".join(c for c in base if c.isprintable()).strip()
    return printable[-120:] or "CV"


@lru_cache
def get_http() -> httpx.Client:
    return httpx.Client(timeout=30)


def _request(method: str, path: str, account: Account, **kwargs) -> httpx.Response:
    # The person's own token is used, so storage rules limit it to their own folder.
    settings = get_settings()
    headers = {
        "apikey": settings.supabase_publishable_key,
        "Authorization": f"Bearer {account.token}",
        **kwargs.pop("headers", {}),
    }
    kind = "object/authenticated" if method == "GET" else "object"
    url = f"{settings.supabase_url}/storage/v1/{kind}/{BUCKET}/{path}"
    return get_http().request(method, url, headers=headers, **kwargs)


def save(account: Account, data: bytes, content_type: str) -> str:
    path = f"{account.id}/{uuid.uuid4()}.{EXTENSIONS[content_type]}"
    unavailable = HTTPException(
        status.HTTP_502_BAD_GATEWAY, "Your CV could not be saved. Try again in a moment."
    )
    try:
        response = _request(
            "POST", path, account, content=data, headers={"Content-Type": content_type}
        )
    except httpx.HTTPError as error:
        raise unavailable from error
    if response.is_error:
        raise unavailable
    return path


def load(account: Account, path: str) -> bytes | None:
    try:
        response = _request("GET", path, account)
    except httpx.HTTPError:
        return None
    return response.content if response.is_success else None


def delete(account: Account, path: str) -> bool:
    try:
        response = _request("DELETE", path, account)
    except httpx.HTTPError:
        return False
    return response.is_success or response.status_code == status.HTTP_404_NOT_FOUND
