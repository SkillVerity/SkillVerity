import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import ai, question_writer, quizzes
from app.code_runner import run_code
from app.load_quiz import WrongQuestion, load, read_questions
from app.models import Quiz, QuizQuestion
from tests.test_private_work import asked, ayesha, call, check  # noqa: F401

CHOICES = "\n".join(
    f"? Question {n}\n| print({n})\n+ right {n}\n- wrong a{n}\n- wrong b{n}\n- wrong c{n}"
    for n in range(10)
)
QUESTIONS = f"""{CHOICES}
T Why do tests help?
* secret point one
* secret point two
* secret point three
T Why do names help?
* secret point one
* secret point two
* secret point three
C python double
Write double(number, times). It returns the number times two, as often as asked.
= [2, 1] -> 4
~ [5, 2] -> 20
~ [987, 1] -> 1974
"""
SQL = """C sql
Show the names of adults, sorted.
& create table people (name text, age int);
& insert into people values ('Sana', 30), ('Ali', 12);
~ create table people (name text, age int);
~ insert into people values ('Zain', 18), ('Hina', 40);
> select name from people where age >= 18 order by name
"""
GOOD = "def double(number, times):\n    return number * 2 ** times"


@pytest.fixture
def bank(engine):
    with Session(engine) as db:
        db.add_all(read_questions("Python", QUESTIONS))
        db.commit()


@pytest.fixture
def marker(monkeypatch):
    """AI that finds the first two of three points in every answer."""
    seen = []

    def answer(instructions, body, form):
        seen.append(body)
        numbers = [line.split()[1] for line in body.splitlines() if line.startswith("ANSWER ")]
        return form(answers=[{"number": n, "covered": [1, 2, 99]} for n in numbers])

    monkeypatch.setattr(ai, "is_ready", lambda: True)
    monkeypatch.setattr(ai, "ask", answer)
    return seen


def right_answers(engine, quiz_id, choices=8):
    """What a perfect student would send, with only some of the choices right."""
    with Session(engine) as db:
        questions = db.get(Quiz, quiz_id).questions
    answers = {}
    for number, question in enumerate(questions):
        if question["kind"] == "choice":
            answers[str(number)] = question["right"] if number < choices else question["wrong"][0]
        else:
            answers[str(number)] = GOOD if question["kind"] == "code" else "Because they do."
    return answers


def start(client, user, skill="Python"):
    return call(client, user, "POST", "/me/quizzes", 201, skill=skill)


def finish(client, engine, user, quiz, choices=8):
    path = f"/me/quizzes/{quiz['id']}"
    call(
        client,
        user,
        "PUT",
        f"{path}/answers",
        204,
        answers=right_answers(engine, quiz["id"], choices),
    )
    return call(client, user, "POST", f"{path}/finish")


def test_the_right_answers_never_leave_the_server(client, engine, person, bank, marker):
    user = person("student")
    quiz = start(client, user)
    assert [q["kind"] for q in quiz["questions"]] == ["choice"] * 8 + ["theory"] * 2 + ["code"]
    assert 1790 < quiz["seconds_left"] <= 1800
    code = quiz["questions"][-1]
    assert code["start"].startswith("def double(number, times):")
    assert code["examples"] == [{"given": "double(2, 1)", "result": "4"}]
    done = finish(client, engine, user, quiz, choices=4)
    for page in (quiz, call(client, user, "GET", f"/me/quizzes/{quiz['id']}"), done):
        assert "987" not in str(page) and "1974" not in str(page) and "'right'" not in str(page)
    assert "secret point" not in str(quiz)
    # Another student cannot open it, and a company has no quizzes.
    call(client, person("student"), "GET", f"/me/quizzes/{quiz['id']}", 404)
    call(client, person("employer"), "GET", "/me/quizzes", 403)


def test_the_result_comes_from_what_was_answered_right(client, engine, person, bank, marker):
    user = person("student")
    done = finish(client, engine, user, start(client, user), choices=4)
    # Choice 4 of 8, theory 2 of 3 points, code 3 of 3 tests: 25 + 13.3 + 30.
    assert (done["status"], done["percent"]) == ("done", 68)
    notes = [mark["note"] for mark in done["marks"]]
    assert notes == ["Right"] * 4 + ["Not right"] * 4 + ["2 of 3 points"] * 2 + [
        "3 of 3 tests passed"
    ]
    assert done["marks"][8]["missed"] == ["secret point three"]
    # Handing it in again changes nothing.
    again = call(client, user, "POST", f"/me/quizzes/{done['id']}/finish")
    assert again["percent"] == 68 and len(marker) == 1


def test_an_empty_quiz_gives_nothing(client, person, bank, marker):
    user = person("student")
    quiz = start(client, user)
    done = call(client, user, "POST", f"/me/quizzes/{quiz['id']}/finish")
    assert done["percent"] == 0 and marker == []


def test_the_server_keeps_the_time(client, engine, person, bank, marker):
    user = person("student")
    quiz = start(client, user)
    path = f"/me/quizzes/{quiz['id']}"
    call(client, user, "PUT", f"{path}/answers", 204, answers=right_answers(engine, quiz["id"]))
    with engine.begin() as db:
        db.execute(text("update app.quizzes set ends_at = now() - interval '2 minutes'"))
    call(client, user, "PUT", f"{path}/answers", 409, answers={})
    call(client, user, "POST", f"{path}/run", 409, question=10, code=GOOD)
    assert call(client, user, "GET", path)["seconds_left"] == 0
    # What was saved in time still counts.
    assert call(client, user, "POST", f"{path}/finish")["percent"] == 93


def test_a_quiz_has_limits(client, engine, person, bank, marker):
    with Session(engine) as db:
        for skill in ("Docker", "Git", "React"):
            db.add_all(read_questions(skill, QUESTIONS))
        db.commit()
    user = person("student")
    quiz = start(client, user)
    call(client, user, "POST", "/me/quizzes", 409, skill="Docker")
    assert call(client, user, "GET", "/me/quizzes")["open_id"] == quiz["id"]
    finish(client, engine, user, quiz)
    message = client.post("/me/quizzes", json={"skill": "Python"}, headers=user.headers).json()
    assert "again on" in message["detail"]
    finish(client, engine, user, start(client, user, "Docker"))
    finish(client, engine, user, start(client, user, "Git"))
    call(client, user, "POST", "/me/quizzes", 409, skill="React")
    call(client, user, "POST", "/me/quizzes", 404, skill="Cooking")
    with engine.begin() as db:
        db.execute(
            text(
                "update app.quizzes set started_at = started_at - interval '4 days',"
                " finished_at = finished_at - interval '4 days'"
            )
        )
    row = next(
        r for r in call(client, user, "GET", "/me/quizzes")["skills"] if r["skill"] == "Python"
    )
    assert row["again_at"] is None and row["best"] == 93
    start(client, user)


def test_a_busy_ai_service_loses_no_answers(client, engine, person, bank, marker, monkeypatch):
    user = person("student")
    quiz = start(client, user)
    working = ai.ask

    def busy(*_):
        raise ai.AiUnavailable("The AI service is busy. Try again in a few minutes.")

    monkeypatch.setattr(ai, "ask", busy)
    waiting = finish(client, engine, user, quiz)
    assert (waiting["status"], waiting["percent"]) == ("marking", None)
    assert "busy" in waiting["problem"]
    assert call(client, user, "GET", "/me/quizzes")["open_id"] == quiz["id"]
    monkeypatch.setattr(ai, "ask", working)
    assert call(client, user, "POST", f"/me/quizzes/{quiz['id']}/finish")["percent"] == 93


def test_without_ai_only_the_other_parts_count(client, engine, person, bank, monkeypatch):
    user = person("student")
    done = finish(client, engine, user, start(client, user), choices=4)
    # Choice 25 of 50 and code 30 of 30, out of 80.
    assert done["percent"] == 69 and done["marks"][8]["mark"] is None


def test_the_best_quiz_goes_into_the_scores(client, engine, ayesha, bank, marker):  # noqa: F811
    def python():
        page = call(client, ayesha, "GET", "/me/evaluation")["scored"]
        return next(row for row in page["skills"] if row["skill"] == "Python")

    # A quiz before the first scores counts as soon as there are scores.
    finish(client, engine, ayesha, start(client, ayesha), choices=0)
    check(client, ayesha)
    before = python()
    assert before["quiz"] == round(40 * 0.43) and before["github"] == 6
    # A better one replaces it at once, and a worse one changes nothing.
    for choices, points in ((8, 37), (2, 37)):
        with engine.begin() as db:
            db.execute(text("update app.quizzes set finished_at = now() - interval '4 days'"))
        finish(client, engine, ayesha, start(client, ayesha), choices=choices)
        now = python()
        assert (now["quiz"], now["github"]) == (points, before["github"])
        assert now["total"] == points + before["github"] + now["cv"]
        assert [e["detail"] for e in now["evidence"] if e["source"] == "quiz"][0].startswith("93%")


def run(name, code, tests, language="python", hidden=()):
    task = {"mode": "run", "language": language, "name": name}
    task |= {"examples": [{"given": g, "result": r} for g, r in tests], "hidden": list(hidden)}
    checks, printed = run_code(task, code, with_hidden=True)
    return [check.passed for check in checks], [check.got for check in checks], printed


def test_code_runs_and_is_compared():
    passed, got, printed = run(
        "f", "print('hi')\ndef f(x):\n    return x / 2", [([4], 2), ([3], 1.5), ([1], True)]
    )
    assert passed == [True, True, False] and got[2] == "0.5" and printed == "hi"
    script = "console.log('hi'); function f(x) { return x === 1 ? {b: 1, a: [x]} : undefined }"
    passed, got, printed = run(
        "f", script, [([1], {"a": [1], "b": 1}), ([2], None), ([2], 0)], "javascript"
    )
    assert passed == [True, True, False] and printed == "hi"
    for language, code in (("python", "def g(): pass"), ("javascript", "let g = 1")):
        assert run("f", code, [([1], 1)], language)[0] == [False]
    assert "Expected" in run("f", "def f(:", [([1], 1)])[1][0]
    assert "does not work here" in run("f", "def f(x):\n    del x", [([1], 1)])[1][0]


@pytest.mark.parametrize(
    ("language", "code"),
    [
        ("python", "def f():\n    while True: pass"),
        ("python", "def f():\n    x = 'a'\n    while True: x += x"),
        ("python", "import os\ndef f(): return os.listdir('/')"),
        ("python", "def f(): return open('.env').read()"),
        ("python", "import socket\ndef f(): return 1"),
        ("javascript", "function f() { while (true) {} }"),
        ("javascript", "function f() { let a = [1]; while (true) a = a.concat(a) }"),
        ("javascript", "function f() { return require('fs').readFileSync('.env') }"),
        ("javascript", "function f() { return fetch('http://127.0.0.1') }"),
    ],
)
def test_harmful_code_is_stopped(language, code):
    passed, got, _ = run("f", code, [([], 1)], language)
    assert passed == [False]
    # The sandbox answered itself, so it did not just fail to start.
    assert got[0] != "1" and got[0] != "Your code stopped the program."


def test_a_long_but_right_loop_is_fine():
    code = "def f(n):\n    total = 0\n    for i in range(n): total += i\n    return total"
    assert run("f", code, [([1_000_000], 499_999_500_000)])[0] == [True]


def test_printed_text_cannot_look_like_a_result():
    code = "import json\nfor _ in range(9): print(json.dumps({'value': 7}))\ndef f(): return 0"
    assert run("f", code, [([], 7)])[0] == [False]


def test_the_sandbox_gets_no_keys(monkeypatch):
    started = {}

    class Done:
        stdout = '{"results": [], "printed": ""}'

    def fake(command, **options):
        started.update(options)
        return Done

    monkeypatch.setattr("app.code_runner.subprocess.run", fake)
    run("f", "", [([], 1)])
    assert set(started["env"]) <= {"SYSTEMROOT", "PROCESSOR_ARCHITECTURE", "PYTHONUTF8"}


def test_sql_answers_are_compared_and_can_only_read():
    (task,) = (question.body for question in read_questions("PostgreSQL", SQL))
    checks, _ = run_code(task, "select name from people where age > 17 order by 1", True)
    assert [check.passed for check in checks] == [True, True]
    checks, _ = run_code(task, "select 'Sana'", True)
    assert [check.passed for check in checks] == [True, False]
    assert checks[1].got == "" and checks[1].hidden
    endless = "with recursive n(i) as (select 1 union all select i + 1 from n) select max(i) from n"
    for query in (
        "delete from people",
        "drop table people",
        "attach 'x.db' as x",
        "pragma table_info(people)",
        "select load_extension('x')",
        "select 1; select 2",
        endless,
    ):
        checks, _ = run_code(task, query, True)
        assert not any(check.passed for check in checks), query


def test_a_mistake_in_a_question_file_changes_nothing(engine, tmp_path):
    (tmp_path / "python.txt").write_text(QUESTIONS)
    (tmp_path / "c.txt").write_text("")
    with Session(engine) as db:
        assert load(db, tmp_path) == 13
        (tmp_path / "git.txt").write_text("? Only one answer\n+ yes\n- no")
        with pytest.raises(WrongQuestion, match="Git: . Only one answer"):
            load(db, tmp_path)
        db.rollback()
        assert db.query(QuizQuestion).count() == 13


def written(text, right="Yes", wrong=("No", "Maybe", "Never"), code=""):
    return {"text": text, "code": code, "right": right, "wrong": list(wrong)}


@pytest.fixture
def writer(monkeypatch):
    """AI that writes eight questions, and answers them again without the right answer."""
    seen = []

    def answer(instructions, body, form):
        seen.append(body)
        if form is question_writer._Written:
            return form(
                questions=[
                    written("Good one?"),
                    written("In question 3, which text is printed?"),  # We have it already.
                    written("Another topic, same answer?", right="right 3"),
                    written(
                        "How do you say please?", right="s'il vous plait", code="S'il vous plait"
                    ),
                    written("Two the same?", wrong=("No", "no", "Never")),
                    written("Only two wrong?", wrong=("No", "Never")),
                    written("Wrong answer?", right="Blue"),
                    written("Several are right?", right="Yes sir"),
                ]
            )
        answers = []
        for part in body.split("QUESTION ")[1:]:
            lines = part.splitlines()
            letter = next((line[0] for line in lines if line[1:].startswith(". Yes")), "A")
            answers.append(
                {
                    "number": int(lines[0]),
                    "letter": letter if "Blue" not in part else "E",
                    "only_one_right": "Several are right" not in part,
                }
            )
        return form(answers=answers)

    monkeypatch.setattr(ai, "is_ready", lambda: True)
    monkeypatch.setattr(ai, "ask", answer)
    return seen


def test_ai_questions_wait_for_an_admin(client, engine, person, bank, writer, tmp_path):
    admin, student = person("admin"), person("student")
    call(client, student, "GET", "/admin/questions", 403)
    call(client, student, "POST", "/admin/questions", 403, skill="Python")
    assert call(client, admin, "POST", "/admin/questions", skill="Python") == {
        "added": 1,
        "thrown_away": 7,
    }
    # The second look does not say which answer is the right one.
    assert "- Question 3 (right 3)" in writer[0] and writer[1].count("QUESTION") == 3
    assert "right" not in writer[1].replace("Several are right", "")
    page = call(client, admin, "GET", "/admin/questions")
    assert page["skills"] == [{"skill": "Python", "ready": 10, "by_ai": 0, "waiting": 1}]
    (question,) = page["waiting"]
    assert question["text"] == "Good one?" and question["right"] == "Yes"

    def texts():
        with Session(engine) as db:
            return {q["text"] for _ in range(40) for q in quizzes.pick_questions(db, "Python")}

    assert "Good one?" not in texts()
    path = f"/admin/questions/{question['id']}"
    call(client, student, "POST", f"{path}/accept", 403)
    call(client, admin, "POST", f"{path}/accept", 204)
    call(client, admin, "DELETE", path, 404)
    assert "Good one?" in texts()

    # Loading our own questions again keeps it, and AI does not write it a second time.
    (tmp_path / "python.txt").write_text(QUESTIONS)
    with Session(engine) as db:
        load(db, tmp_path)
    assert "Good one?" in texts()
    assert call(client, admin, "POST", "/admin/questions", skill="Python")["added"] == 0


def test_an_admin_can_throw_a_question_away(client, person, bank, writer):
    admin = person("admin")
    call(client, admin, "POST", "/admin/questions", 404, skill="Cooking")
    call(client, admin, "POST", "/admin/questions", skill="Python")
    (question,) = call(client, admin, "GET", "/admin/questions")["waiting"]
    call(client, admin, "DELETE", f"/admin/questions/{question['id']}", 204)
    page = call(client, admin, "GET", "/admin/questions")
    assert page["waiting"] == [] and page["skills"][0]["ready"] == 10
