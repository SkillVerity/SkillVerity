from sqlalchemy import text

from tests.conftest import give_scores

ALL = {
    "show_city": True,
    "show_unproven": True,
    "show_other_skills": True,
    "show_links": True,
    "days": 30,
}


def make_student(client, engine, person):
    student = person("student", name="Ayesha Khan")
    body = {"city": "Lahore", "goal": "Backend developer", "phone": "0300 1234567"}
    client.patch("/me/student", headers=student.headers, json=body)
    give_scores(engine, student, Python=78, Docker=6, React=60)
    return student


def share(client, student, **changes):
    return client.put("/me/share", headers=student.headers, json=ALL | changes).json()


def test_a_shared_page_shows_only_what_was_chosen(client, engine, person):
    student = make_student(client, engine, person)
    before = client.get("/me/share", headers=student.headers).json()
    assert (before["token"], before["chosen"]) == (None, None)
    token = share(client, student)["token"]
    sheet = client.get(f"/shared/{token}").json()
    assert (sheet["name"], sheet["city"]) == ("Ayesha Khan", "Lahore")
    skills = {item["skill"]: item for item in sheet["skills"]}
    assert {"Python", "Docker", "React"} <= set(skills)
    assert (skills["Python"]["repositories"], skills["Python"]["cv_lines"]) == (1, 1)
    assert sheet["links"] == ["https://github.com/x/secret-repo"]
    # Contact details and the words of the CV are never part of it.
    assert "0300" not in str(sheet) and "I am Ayesha" not in str(sheet)

    changes = {name: False for name in ALL if name != "days"}
    assert share(client, student, **changes)["token"] == token
    small = client.get(f"/shared/{token}").json()
    assert [item["skill"] for item in small["skills"]] == ["Python"]
    assert (small["city"], small["links"]) == (None, [])
    assert small["overall"] == sheet["overall"]


def test_a_link_ends_and_never_comes_back(client, engine, person):
    student = make_student(client, engine, person)
    first = share(client, student, days=7)
    assert first["expires_at"]
    with engine.begin() as db:
        db.execute(text("update app.shared_pages set expires_at = now() - interval '1 minute'"))
    assert client.get(f"/shared/{first['token']}").status_code == 404
    assert client.get("/me/share", headers=student.headers).json()["token"] is None

    second = share(client, student, days=None)
    assert second["token"] != first["token"]
    assert second["expires_at"] is None
    assert client.get(f"/shared/{first['token']}").status_code == 404
    assert client.get(f"/shared/{second['token']}").status_code == 200

    assert client.delete("/me/share", headers=student.headers).status_code == 204
    assert client.get(f"/shared/{second['token']}").status_code == 404


def test_sharing_needs_scores_and_a_student(client, person):
    student, employer = person("student"), person("employer")
    assert client.get("/me/share", headers=student.headers).json()["sheet"] is None
    assert client.put("/me/share", headers=student.headers, json=ALL).status_code == 409
    assert client.put("/me/share", headers=employer.headers, json=ALL).status_code == 403
    assert client.get("/me/share").status_code == 401
    assert client.get("/shared/guess").status_code == 404
