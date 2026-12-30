import uuid
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings
from app.db import DbSession
from app.models import Profile

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Account:
    """A signed-in Supabase account. It may not have a SkillVerity profile yet."""

    id: uuid.UUID
    email: str
    token: str


@lru_cache
def get_jwks_client() -> jwt.PyJWKClient:
    url = f"{get_settings().auth_issuer}/.well-known/jwks.json"
    return jwt.PyJWKClient(url, cache_jwk_set=True, lifespan=300, timeout=10)


def get_account(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> Account:
    unauthorized = HTTPException(
        status.HTTP_401_UNAUTHORIZED, "Sign in to continue.", {"WWW-Authenticate": "Bearer"}
    )
    if credentials is None:
        raise unauthorized
    token = credentials.credentials
    try:
        key = get_jwks_client().get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            key,
            algorithms=["ES256", "RS256"],
            audience="authenticated",
            issuer=get_settings().auth_issuer,
            options={"require": ["exp", "sub"]},
        )
        if claims.get("is_anonymous") or not claims.get("email"):
            raise unauthorized
        return Account(uuid.UUID(claims["sub"]), claims["email"].lower(), token)
    except jwt.PyJWKClientConnectionError as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Sign-in cannot be checked right now."
        ) from error
    except (jwt.PyJWTError, ValueError) as error:
        raise unauthorized from error


CurrentAccount = Annotated[Account, Depends(get_account)]


def get_profile(account: CurrentAccount, db: DbSession) -> Profile:
    profile = db.get(Profile, account.id)
    if profile is None:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Finish creating your account first.")
    if profile.paused_at:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This account is paused.")
    return profile


def require_role(role: str):
    def check(profile: Annotated[Profile, Depends(get_profile)]) -> Profile:
        # Read from the database each time, never from the token, so a change applies at once.
        if profile.role != role:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Your account cannot do this.")
        return profile

    return check


CurrentProfile = Annotated[Profile, Depends(get_profile)]
Student = Annotated[Profile, Depends(require_role("student"))]
Employer = Annotated[Profile, Depends(require_role("employer"))]
Admin = Annotated[Profile, Depends(require_role("admin"))]
