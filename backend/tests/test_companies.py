import pytest
from sqlalchemy import text

DETAILS = {
    "name": "Northline Systems",
    "website": "https://www.northline.example/about",
    "secp_number": "0000000",
    "city": "Lahore",
}


def send(client, user, **changes):
    return client.put("/me/company", json=DETAILS | changes, headers=user.headers)


def decide(client, admin, company_id, **body):
    return client.post(f"/admin/companies/{company_id}/decision", json=body, headers=admin.headers)


def test_matching_website_goes_to_a_person_to_check(client, person, engine):
    employer, admin = person("employer", email="sana@northline.example"), person("admin")
    company = send(client, employer).json()
    assert (company["status"], company["website"]) == ("pending", "northline.example")
    assert send(client, employer).status_code == 409

    waiting = client.get("/admin/companies", headers=admin.headers).json()
    assert [row["id"] for row in waiting] == [company["id"]]
    assert decide(client, admin, company["id"], decision="approved").json()["status"] == "approved"
    assert decide(client, admin, company["id"], decision="approved").status_code == 409
    assert client.get("/admin/companies?status=pending", headers=admin.headers).json() == []

    me = client.get("/me", headers=employer.headers).json()
    assert me["company"]["status"] == "approved"
    with engine.connect() as db:
        actor = db.scalar(
            text("select actor_id from app.audit_log where action = 'company.approved'")
        )
        assert actor == admin.id


def test_different_website_needs_a_correction_or_an_explanation(client, person):
    employer = person("employer", email="sana@northline.example")
    first = send(client, employer, website="northline-systems.example").json()
    assert first["status"] == "needs_correction" and first["review_note"]
    second = send(
        client, employer, website="northline-systems.example", different_domain=True
    ).json()
    assert second["status"] == "pending" and second["review_note"] is None


def test_lookalike_websites_do_not_match(client, person):
    employer = person("employer", email="sana@northline.example")
    assert send(client, employer, website="evilnorthline.example").json()["status"] == (
        "needs_correction"
    )
    assert send(client, employer, website="careers.northline.example").json()["status"] == "pending"


def test_admin_must_explain_a_refusal(client, person):
    employer, admin = person("employer", email="sana@northline.example"), person("admin")
    company = send(client, employer).json()
    assert decide(client, admin, company["id"], decision="needs_correction").status_code == 422
    asked = decide(
        client, admin, company["id"], decision="needs_correction", note="Check the SECP number."
    )
    assert asked.json()["review_note"] == "Check the SECP number."
    assert send(client, employer, secp_number="1234567").json()["status"] == "pending"


@pytest.mark.parametrize(
    "website", ["", "localhost", "127.0.0.1", "javascript:alert(1)", "a b.com"]
)
def test_bad_websites_are_refused(client, person, website):
    assert send(client, person("employer"), website=website).status_code == 422
