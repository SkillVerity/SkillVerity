import io
import uuid
import zipfile

import pytest
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app.cv_files import MAX_BYTES, clean_filename

PDF = b"%PDF-1.7 sample"


def docx(member="word/document.xml"):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(member, "<w:document/>")
    return buffer.getvalue()


def upload(client, user, data=PDF, name="cv.pdf"):
    return client.put("/me/cv", files={"file": (name, data)}, headers=user.headers)


def test_profile_is_complete_with_github_and_cv_then_leetcode_unlocks_evaluation(
    client, person, storage
):
    user = person("student", github="ayesha-khan")
    before = client.get("/me", headers=user.headers).json()["student"]
    assert before["github_username"] == "ayesha-khan"
    assert not before["profile_complete"]

    after = upload(client, user).json()["student"]
    assert after["profile_complete"] and not after["ready_for_evaluation"]

    ready = client.patch(
        "/me/student", json={"leetcode_username": "ayesha_k"}, headers=user.headers
    ).json()["student"]
    assert ready["ready_for_evaluation"]


def test_cv_without_github_is_not_complete(client, person, storage):
    user = person("student")
    client.patch("/me/student", json={"leetcode_username": "ayesha_k"}, headers=user.headers)
    student = upload(client, user).json()["student"]
    assert not student["profile_complete"] and not student["ready_for_evaluation"]


def test_upload_uses_the_persons_own_token_and_folder(client, person, storage):
    user = person("student")
    assert (
        upload(client, user, docx(), "My CV.docx").json()["student"]["cv"]["filename"]
        == "My CV.docx"
    )
    request = storage.requests[0]
    assert request.headers["authorization"] == user.headers["Authorization"]
    assert request.url.path.startswith(f"/storage/v1/object/cvs/{user.id}/")
    assert request.url.path.endswith(".docx")


def test_replacing_and_removing_leave_no_old_files(client, person, storage):
    user = person("student")
    upload(client, user)
    upload(client, user, PDF + b" v2", "new.pdf")
    assert list(storage.files.values()) == [PDF + b" v2"]
    assert client.delete("/me/cv", headers=user.headers).json()["student"]["cv"] is None
    assert storage.files == {}
    assert client.delete("/me/cv", headers=user.headers).status_code == 200


@pytest.mark.parametrize(
    ("data", "status"),
    [
        (b"", 415),
        (b"MZ program", 415),
        (b"<script>%PDF-</script>", 415),
        (b"PK broken zip", 415),
        (docx("xl/workbook.xml"), 415),
        (b"%PDF-" + b"0" * MAX_BYTES, 413),
    ],
    ids=["empty", "program", "html", "broken-zip", "spreadsheet", "too-big"],
)
def test_other_files_are_refused(client, person, storage, data, status):
    assert upload(client, person("student"), data).status_code == status
    assert storage.requests == []


def test_storage_failure_keeps_the_old_cv(client, person, storage):
    user = person("student")
    upload(client, user, name="old.pdf")
    storage.fail = True
    assert upload(client, user, name="new.pdf").status_code == 502
    assert client.delete("/me/cv", headers=user.headers).status_code == 502
    me = client.get("/me", headers=user.headers).json()
    assert me["student"]["cv"]["filename"] == "old.pdf"


def test_file_names_are_cleaned():
    assert clean_filename("C:\\Users\\me\\cv\n.pdf") == "cv.pdf"
    assert clean_filename("../../etc/passwd") == "passwd"
    assert clean_filename(None) == "CV"


def as_user(db, user_id, role="authenticated"):
    db.execute(text("select set_config('request.jwt.claim.sub', :id, true)"), {"id": str(user_id)})
    db.execute(text(f"set local role {role}"))


def test_storage_rules_keep_each_cv_private(engine):
    owner, other = uuid.uuid4(), uuid.uuid4()
    add = text("insert into storage.objects (bucket_id, name) values ('cvs', :name)")
    count = text("select count(*) from storage.objects")
    with engine.begin() as db:
        as_user(db, owner)
        db.execute(add, {"name": f"{owner}/a.pdf"})
        assert db.scalar(count) == 1
    with engine.begin() as db:
        as_user(db, other)
        assert db.scalar(count) == 0
        assert db.execute(text("delete from storage.objects")).rowcount == 0
    with engine.begin() as db:
        as_user(db, "", role="anon")
        assert db.scalar(count) == 0
    with pytest.raises(ProgrammingError, match="row-level security"), engine.begin() as db:
        as_user(db, other)
        db.execute(add, {"name": f"{owner}/b.pdf"})


@pytest.mark.parametrize("role", ["anon", "authenticated"])
def test_website_keys_cannot_read_the_tables(engine, role):
    with pytest.raises(ProgrammingError, match="permission denied"), engine.begin() as db:
        as_user(db, uuid.uuid4(), role)
        db.execute(text("select * from app.profiles"))
