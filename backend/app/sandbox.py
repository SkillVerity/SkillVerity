"""Runs the code of one student. code_runner.py starts this file as a separate program.

- Python runs in MicroPython inside WebAssembly, and JavaScript in the QuickJS engine. Neither
  has files, a network or other programs.
- SQL runs in an empty database in memory, and may only read.
- Time and memory are limited, so an endless loop stops by itself.

This program gets no keys and no settings. It reads one task as JSON and prints one answer.
"""

import json
import secrets
import sqlite3
import sys
import time

SECONDS = 3
MEMORY = 48 * 1024 * 1024
MAX_ROWS = 200
TOO_SLOW = "It took too long. Look for a loop that never ends."

# What runs around a Python answer. The student's code is a text here, and runs first.
_PYTHON = """
import json, sys
names = {"__name__": "answer"}
problem = None
try:
    exec(%(code)s, names)
except Exception as error:
    problem = type(error).__name__ + ": " + str(error)
mark = %(mark)s
if problem is None and %(name)s not in names:
    problem = "There is no function called " + %(name)s + "."
for values in json.loads(%(calls)s):
    if problem:
        answer = {"error": problem}
    else:
        try:
            answer = {"value": names[%(name)s](*values)}
            text = json.dumps(answer)
        except Exception as error:
            answer = {"error": type(error).__name__ + ": " + str(error)}
    print(mark + json.dumps(answer))
"""


def run_python(code: str, name: str, calls: list) -> dict:
    from micropython_wasm import MicroPythonWasmError, run

    # Only we know this mark, so printed text can never look like a result.
    mark = secrets.token_hex(8)
    # JSON text is also valid Python text.
    parts = {"code": code, "name": name, "calls": json.dumps(calls), "mark": mark}
    program = _PYTHON % {key: json.dumps(value) for key, value in parts.items()}
    try:
        done = run(program, memory_bytes=MEMORY, fuel=400_000_000, wall_timeout_seconds=SECONDS)
    except MicroPythonWasmError:
        return {"results": [{"error": TOO_SLOW}] * len(calls), "printed": ""}
    results, printed = [], []
    for line in done.stdout.splitlines():
        if line.startswith(mark):
            results.append(json.loads(line.removeprefix(mark)))
        else:
            printed.append(line)
    return {"results": results, "printed": "\n".join(printed)}


def run_javascript(code: str, name: str, calls: list) -> dict:
    import quickjs

    page = quickjs.Context()
    page.set_memory_limit(MEMORY)
    page.set_time_limit(SECONDS)
    page.eval("""
        globalThis.printed = [];
        globalThis.console = { log: (...values) => printed.push(values.map(String).join(" ")) };
    """)
    problem = None
    try:
        page.eval(code)
        if page.eval(f"typeof {name}") != "function":
            problem = f"There is no function called {name}."
    except quickjs.JSException as error:
        problem = _first_line(error)
    results = []
    for values in calls:
        if problem:
            results.append({"error": problem})
            continue
        try:
            given = ", ".join(json.dumps(value) for value in values)
            text = page.eval(f"JSON.stringify({name}({given}))")
            results.append({"value": None if text is None else json.loads(text)})
        except (quickjs.JSException, ValueError, TypeError) as error:
            results.append({"error": _first_line(error)})
    try:
        printed = str(page.eval("printed.join('\\n')"))
    except quickjs.JSException:
        printed = ""
    return {"results": results, "printed": printed}


def _first_line(error: Exception) -> str:
    text = str(error).splitlines()[0] if str(error) else type(error).__name__
    return TOO_SLOW if "interrupted" in text else text


def run_sql(query: str, setups: list[str]) -> dict:
    """Asks the same question to each example database."""
    results = []
    for setup in setups:
        db = sqlite3.connect(":memory:")
        db.executescript(setup)
        reading = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, 33}  # 33: a query with WITH
        db.set_authorizer(
            lambda action, first, second, *_, reading=reading: (
                sqlite3.SQLITE_OK
                if action in reading
                or (action == sqlite3.SQLITE_FUNCTION and second != "load_extension")
                else sqlite3.SQLITE_DENY
            )
        )
        stop_at = time.monotonic() + SECONDS
        db.set_progress_handler(lambda stop_at=stop_at: time.monotonic() > stop_at, 10_000)
        try:
            cursor = db.execute(query)
            rows = [list(row) for row in cursor.fetchmany(MAX_ROWS)]
            columns = [column[0] for column in cursor.description or []]
            results.append({"value": rows, "columns": columns})
        except (sqlite3.Error, sqlite3.Warning) as error:
            text = str(error)
            if "prohibited" in text or "not authorized" in text:
                text = "Here a query can only read, with SELECT."
            results.append({"error": TOO_SLOW if text == "interrupted" else text})
        db.close()
    return {"results": results, "printed": ""}


def main() -> None:
    task = json.load(sys.stdin)
    if task["language"] == "sql":
        answer = run_sql(task["code"], task["setups"])
    elif task["language"] == "python":
        answer = run_python(task["code"], task["name"], task["calls"])
    else:
        answer = run_javascript(task["code"], task["name"], task["calls"])
    print(json.dumps(answer))


if __name__ == "__main__":
    main()
