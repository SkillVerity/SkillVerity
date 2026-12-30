"""Give an existing account the admin role.

Admins cannot sign up on the website, so run this on the server:
    python -m app.make_admin person@example.com
"""

import sys
import uuid

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db import get_engine
from app.models import Profile, log_action


def make_admin(db: Session, email: str, by: uuid.UUID | None = None) -> bool:
    """`by` is the admin who asked for it. It is empty when this runs on the server."""
    account_id = db.scalar(
        text(
            "select id from auth.users"
            " where lower(email) = lower(:email) and email_confirmed_at is not null"
        ),
        {"email": email},
    )
    if account_id is None:
        return False
    db.execute(
        insert(Profile)
        .values(id=account_id, role="admin", full_name="Admin")
        .on_conflict_do_update(index_elements=[Profile.id], set_={"role": "admin"})
    )
    log_action(db, by, "admin.granted", account_id)
    db.commit()
    return True


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with Session(get_engine()) as session:
        if not make_admin(session, sys.argv[1]):
            sys.exit("No confirmed account uses that email. Sign up on the website first.")
    print("Done. This account is now an admin.")
