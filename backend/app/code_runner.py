"""Checks a code answer of a quiz by running it in the sandbox."""

import json
import os
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

SANDBOX = Path(__file__).with_name("sandbox.py")
# Longer than the limits inside the sandbox. If those ever fail, the program is stopped.
SECONDS = 15
MAX_PRINTED = 2_000
# Windows needs these two to start a program.
NEEDED = ("SYSTEMROOT", "PROCESSOR_ARCHITECTURE")
MAX_SHOWN = 600
# Two at a time, so that students cannot slow down the whole server.
_places = threading.BoundedSemaphore(2)


class RunnerBusy(Exception):
    """The message is safe to show."""


@dataclass
class Check:
    """One test of the student's code. A hidden test shows only if it passed."""

    passed: bool
    hidden: bool
    given: str = ""
    expected: str = ""
    got: str = ""


def _start_sandbox(task: dict) -> dict:
    # Almost no settings: the sandbox never sees the keys of the server.
    environment = {name: os.environ[name] for name in NEEDED if name in os.environ}
    environment["PYTHONUTF8"] = "1"
    if not _places.acquire(timeout=20):
        raise RunnerBusy("Many students run code right now. Try again in a moment.")
    try:
        done = subprocess.run(  # noqa: S603  (our own file, and the code goes in as data)
            [sys.executable, "-I", str(SANDBOX)],
            input=json.dumps(task),
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=environment,
            timeout=SECONDS,
        )
        return json.loads(done.stdout.splitlines()[-1])
    except (subprocess.TimeoutExpired, ValueError, IndexError):
        return {"results": [], "printed": ""}
    finally:
        _places.release()


def show(value) -> str:
    """The same text for the same value: 2.0 and 2 are equal, but 1 and true are not."""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, list):
        return "[" + ", ".join(show(item) for item in value) + "]"
    if isinstance(value, dict):
        pairs = sorted((str(key), show(item)) for key, item in value.items())
        return "{" + ", ".join(f"{json.dumps(key)}: {item}" for key, item in pairs) + "}"
    return json.dumps(value, ensure_ascii=False)


def _compare(result: dict | None, expected, given: str, hidden: bool) -> Check:
    if result is None:
        result = {"error": "Your code stopped the program."}
    passed = "value" in result and show(result["value"]) == show(expected)
    if hidden:
        return Check(passed, hidden=True)
    got = show(result["value"]) if "value" in result else result["error"]
    return Check(passed, False, given, show(expected), got[:MAX_SHOWN])


def run_code(task: dict, code: str, with_hidden: bool) -> tuple[list[Check], str]:
    """Runs an answer. While the quiz is open, a student only sees the examples."""
    if task["mode"] == "sql":
        setups = [task["setup"], *([task["hidden_setup"]] if with_hidden else [])]
        # The right answer runs on the same data, so there is nothing to keep up to date.
        right = _start_sandbox({"language": "sql", "code": task["answer"], "setups": setups})
        done = _start_sandbox({"language": "sql", "code": code, "setups": setups})
        wanted = [(result["value"], "The example data") for result in right["results"]]
    else:
        tests = task["examples"] + (task["hidden"] if with_hidden else [])
        calls = [test["given"] for test in tests]
        done = _start_sandbox(
            {"language": task["language"], "code": code, "name": task["name"], "calls": calls}
        )
        wanted = [
            (test["result"], f"{task['name']}({', '.join(map(show, test['given']))})")
            for test in tests
        ]
    visible = 1 if task["mode"] == "sql" else len(task["examples"])
    checks = []
    for number, (expected, given) in enumerate(wanted):
        result = done["results"][number] if number < len(done["results"]) else None
        checks.append(_compare(result, expected, given, hidden=number >= visible))
    return checks, done["printed"][:MAX_PRINTED]
