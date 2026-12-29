import time
import uuid

import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.make_admin import make_admin
from tests.conftest import make_token


def test_health_needs_no_account(client):
    assert client.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize(
    "token",
    [
        None,
        "not-a-token",
        make_token(uuid.uuid4(), "a@example.com", key=ec.generate_private_key(ec.SECP256R1())),
        make_token(uuid.uuid4(), "a@example.com", key="x" * 32, algorithm="HS256"),
        make_token(uuid.uuid4(), "a@example.com", exp=int(time.time()) - 5),
        make_token(uuid.uuid4(), "a@example.com", aud="anon"),
        make_token(uuid.uuid4(), "a@example.com", iss="https://elsewhere.test/auth/v1"),
        make_token(uuid.uuid4(), ""),
        make_token(uuid.uuid4(), "a@example.com", is_anonymous=True),
        make_token("not-an-id", "a@example.com"),
    ],
    ids=[
        "missing",
        "malformed",
        "wrong-key",
        "wrong-algorithm",
        "expired",
        "wrong-audience",
        "wrong-issuer",
        "no-email",
        "anonymous",
        "bad-id",
    ],
)
def test_bad_tokens_are_refused(client, token):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    assert client.get("/me", headers=headers).status_code == 401


def test_new_account_has_no_role_until_it_chooses(client, person):
    user = person()
    assert client.get("/me", headers=user.headers).json()["role"] is None
    for method, path in (("patch", "/me/student"), ("put", "/me/company")):
        assert client.request(method, path, headers=user.headers, json={}).status_code == 403


def test_creating_a_profile_can_be_repeated_but_not_switched(client, person, engine):
    user = person("student")
    again = client.post("/me", json={"role": "student", "full_name": "X"}, headers=user.headers)
    assert again.status_code == 200
    assert again.json()["full_name"] == "Ayesha Khan"
    switched = client.post("/me", json={"role": "employer", "full_name": "X"}, headers=user.headers)
    assert switched.status_code == 409
    with engine.connect() as db:
        assert db.scalar(text("select count(*) from app.audit_log")) == 1


def test_nobody_can_sign_up_as_admin(client, person):
    user = person()
    response = client.post("/me", json={"role": "admin", "full_name": "X"}, headers=user.headers)
    assert response.status_code == 422


def test_roles_cannot_use_each_others_pages(client, person):
    student, employer = person("student"), person("employer")
    assert client.put("/me/company", json={}, headers=student.headers).status_code == 403
    assert client.patch("/me/student", json={}, headers=employer.headers).status_code == 403
    for user in (student, employer):
        assert client.get("/admin/companies", headers=user.headers).status_code == 403


def test_student_details_change_only_what_is_sent(client, person):
    user = person("student")

    def update(**body):
        return client.patch("/me/student", json=body, headers=user.headers)

    assert update(goal="Data engineer", leetcode_username=" ayesha_k ").status_code == 200
    student = update(visible_to_companies=True).json()["student"]
    assert student["goal"] == "Data engineer"
    assert student["leetcode_username"] == "ayesha_k"
    assert student["visible_to_companies"] is True
    assert update(leetcode_username=None).json()["student"]["leetcode_username"] is None
    assert update(leetcode_username="../admin").status_code == 422
    assert update(goal="Astronaut").status_code == 422
    assert update(visible_to_companies=None).status_code == 422


def test_deleting_the_account_deletes_its_data(client, person, engine):
    user = person("student")
    with engine.begin() as db:
        db.execute(text("delete from auth.users where id = :id"), {"id": user.id})
        assert db.scalar(text("select count(*) from app.profiles")) == 0
        assert db.scalar(text("select count(*) from app.audit_log")) == 1


def test_people_can_change_their_name(client, person):
    user = person("employer")
    me = client.patch("/me", json={"full_name": " Sana M. "}, headers=user.headers).json()
    assert me["full_name"] == "Sana M."
    assert client.patch("/me", json={"full_name": " "}, headers=user.headers).status_code == 422


def test_people_can_delete_their_account(client, person, storage, engine):
    user, other = person("student"), person("student")
    client.put("/me/cv", files={"file": ("cv.pdf", b"%PDF-1")}, headers=user.headers)
    storage.fail = True
    assert client.delete("/me", headers=user.headers).status_code == 502
    storage.fail = False
    assert client.delete("/me", headers=user.headers).status_code == 204
    assert storage.files == {}
    assert client.get("/me", headers=user.headers).json()["role"] is None
    again = client.post("/me", json={"role": "employer", "full_name": "X"}, headers=user.headers)
    assert again.status_code == 401
    assert client.get("/me", headers=other.headers).json()["role"] == "student"
    assert client.delete("/me", headers=person("admin").headers).status_code == 403
    with engine.connect() as db:
        assert db.scalar(text("select count(*) from auth.users")) == 2


def test_make_admin(client, person, engine):
    user = person("employer", email="Boss@Example.com")
    with Session(engine) as db:
        assert make_admin(db, "nobody@example.com") is False
        assert make_admin(db, "boss@example.com") is True
    assert client.get("/admin/companies", headers=user.headers).status_code == 200
