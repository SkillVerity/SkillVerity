"""Runs the code of one student. code_runner.py starts this file as a separate program.

- Python runs in Monty, a Python engine made for code that nobody trusts, and JavaScript in the
  QuickJS engine. Neither has files, a network or other programs.
- SQL runs in an empty database in memory, and may only read.
- Time and memory are limited, so an endless loop stops by itself.

This program gets no keys and no settings. It reads one task as JSON and prints one answer.
"""

import json
import sqlite3
import sys
import time

SECONDS = 4
MEMORY = 48 * 1024 * 1024
MAX_ROWS = 200
TOO_SLOW = "It took too long. Look for a loop that never ends."


def run_python(code: str, name: str, calls: list) -> dict:
    from pydantic_monty import CollectString, Monty, MontyError

    printed = CollectString()
    limits = {"max_feed_duration_secs": SECONDS, "max_memory": MEMORY, "max_total_sleep_secs": 0.1}
    results = []
    with Monty() as engine, engine.checkout(limits=limits) as page:
        problem = None
        try:
            page.feed_run(code, print_callback=printed)
        except MontyError as error:
            problem = _first_line(error)
        for values in calls:
            if problem:
                results.append({"error": problem})
                continue
            try:
                value = page.feed_run(
                    f"{name}(*values)", inputs={"values": values}, print_callback=printed
                )
                json.dumps(value)  # Only plain values can be compared.
                results.append({"value": value})
            except (MontyError, TypeError, ValueError) as error:
                results.append({"error": _first_line(error)})
    return {"results": results, "printed": printed.output.rstrip("\n")}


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
    if "interrupted" in text or text.startswith("TimeoutError"):
        return TOO_SLOW
    if text.startswith("NotImplementedError"):
        return "This part of Python does not work here, such as yield and del. Try another way."
    return text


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
