import pytest

from app.job_ads import fingerprint, plain_text, read_asks

AD = """Join our product team in Lahore and look after the services behind our booking tools.

You will write Python every day, design clear REST APIs and keep our PostgreSQL database fast.

Docker and unit testing are a plus. Fresh graduates are welcome."""


def test_the_approved_sample_ad_is_read_as_designed():
    asks = read_asks(AD)
    assert asks.required == ["Python", "REST APIs", "PostgreSQL"]
    assert asks.preferred == ["Docker", "Testing"]
    assert asks.min_years is None and not asks.needs_degree


def test_a_nice_to_have_list_is_preferred_until_the_next_heading():
    asks = read_asks("Must have\n- Python\nNice to have:\n- Redis\n- Docker\nOur tools\n- Git")
    assert asks.required == ["Python", "Git"]
    assert asks.preferred == ["Redis", "Docker"]


def test_a_skill_named_in_both_places_is_required():
    asks = read_asks("You know Python.\nPython is a plus.")
    assert (asks.required, asks.preferred) == (["Python"], [])


@pytest.mark.parametrize(
    ("text", "years"),
    [
        ("3+ years of experience with Python", 3),
        ("2-4 years of professional experience", 2),
        ("Experience: at least 1 year", 1),
        ("5 years of experience, or 3 years of experience with a degree", 3),
        ("We have been in business for 20 years", None),
        ("Our 10 year anniversary", None),
    ],
)
def test_years_of_experience(text, years):
    assert read_asks(text).min_years == years


@pytest.mark.parametrize(
    ("text", "needed"),
    [
        ("Bachelor's degree in computer science", True),
        ("BSCS required", True),
        ("Bachelor's degree or equivalent experience", False),
        ("No degree needed", False),
        ("Fahrenheit degrees", False),
    ],
)
def test_degree(text, needed):
    assert read_asks(text).needs_degree is needed


def test_html_becomes_plain_text():
    html = (
        "<h3>About &amp; more</h3><p>Use <b>Python</b>.</p><ul><li>Git</li><li><p>Docker</p></li>"
        "</ul><script>alert('Redis')</script><style>x{}</style>"
    )
    text = plain_text(html)
    assert text == "About & more\n\nUse Python.\n\n- Git\n\n- Docker"
    assert "<" not in plain_text("&lt;img src=x onerror=alert(1)&gt;").replace("<img", "")


def test_the_same_job_on_two_sites_has_one_fingerprint():
    assert fingerprint("Python Developer (Remote)", "Acme Ltd.") == fingerprint(
        "python developer", "ACME"
    )
    assert fingerprint("Python Developer", "Acme") != fingerprint("Python Developer", "Other")


@pytest.mark.parametrize("item", ["Docker, React", "• Docker, React", "* Docker, React"])
def test_a_list_without_marks_stays_under_its_heading(item):
    asks = read_asks(f"Requirements\nPython\nNice to have\n{item}\nRedis\nWhat we offer\nGit")
    assert asks.required == ["Python", "Git"]
    assert set(asks.preferred) == {"Docker", "React", "Redis"}


def test_a_short_sentence_does_not_change_the_lines_after_it():
    asks = read_asks("Requirements:\nDocker is a plus\nPython")
    assert (asks.required, asks.preferred) == (["Python"], ["Docker"])


def test_a_heading_can_name_a_skill():
    asks = read_asks("Nice to have\nDocker\nPython requirements:\nDjango")
    assert asks.required == ["Python", "Django"] and asks.preferred == ["Docker"]
