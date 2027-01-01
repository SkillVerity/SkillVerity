"""The skills we know, and how each one is recognised in text and in code."""

import re

# Other ways people write a skill. The first name is the one we show.
NAMES: dict[str, tuple[str, ...]] = {
    "Python": ("python",),
    "JavaScript": ("javascript", "es6"),
    "TypeScript": ("typescript",),
    "Java": ("java",),
    "C#": ("c#",),
    "C++": ("c++",),
    "PHP": ("php",),
    "Go": ("golang",),
    "Kotlin": ("kotlin",),
    "Dart": ("dart",),
    "REST APIs": ("rest api", "rest apis", "restful api", "restful apis", "restful"),
    "PostgreSQL": ("postgresql", "postgres"),
    "MySQL": ("mysql",),
    "MongoDB": ("mongodb", "mongo db"),
    "Redis": ("redis",),
    "Docker": ("docker", "docker compose", "docker-compose", "dockerised", "dockerized"),
    "Kubernetes": ("kubernetes", "k8s"),
    "Git": ("git", "version control"),
    "Linux": ("linux", "ubuntu"),
    "React": ("react", "react.js", "reactjs"),
    "Next.js": ("next.js", "nextjs"),
    "Node.js": ("node.js", "nodejs"),
    "Django": ("django",),
    "FastAPI": ("fastapi", "fast api"),
    "Flask": ("flask",),
    "Laravel": ("laravel",),
    "Flutter": ("flutter",),
    "Pandas": ("pandas",),
    "TensorFlow": ("tensorflow",),
    "PyTorch": ("pytorch",),
    "Airflow": ("airflow",),
    "Testing": ("pytest", "unit test", "unit tests", "unit testing", "test automation"),
}


def _make_pattern(aliases: dict[str, str]) -> re.Pattern[str]:
    # Longest first, so "react native" style names never match half of a longer one.
    names = sorted(aliases, key=len, reverse=True)
    return re.compile(
        r"(?<![\w.#+-])(?:" + "|".join(re.escape(name) for name in names) + r")(?![\w#+]|\.\w|-\w)",
        re.IGNORECASE,
    )


_BUILT_IN = {alias: skill for skill, aliases in NAMES.items() for alias in aliases}
_ALIASES = dict(_BUILT_IN)
_PATTERN = _make_pattern(_ALIASES)


def use_aliases(added: dict[str, str]) -> None:
    """Adds the names that an admin saved to the ones above."""
    global _ALIASES, _PATTERN
    _ALIASES = _BUILT_IN | added
    _PATTERN = _make_pattern(_ALIASES)


def is_known(word: str) -> bool:
    return word.lower() in _ALIASES


def file_name(skill: str) -> str:
    """Such as "rest-apis.txt" for "REST APIs"."""
    name = skill.lower().replace("#", "sharp").replace("+", "p")
    return name.replace(" ", "-").replace(".", "-") + ".txt"


# The language each kind of file is written in.
LANGUAGES = {
    ".py": "Python",
    ".ipynb": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".cs": "C#",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++",
    ".php": "PHP",
    ".go": "Go",
    ".kt": "Kotlin",
    ".dart": "Dart",
}

# Libraries that show a skill when a project lists them as something it needs.
LIBRARIES: dict[str, tuple[str, ...]] = {
    "React": ("react",),
    "Next.js": ("next",),
    "Node.js": ("express", "@nestjs/core", "fastify", "koa"),
    "Django": ("django",),
    "FastAPI": ("fastapi",),
    "Flask": ("flask",),
    "Laravel": ("laravel/framework",),
    "Flutter": ("flutter",),
    "Pandas": ("pandas",),
    "TensorFlow": ("tensorflow",),
    "PyTorch": ("torch",),
    "Airflow": ("apache-airflow",),
    "Redis": ("redis", "ioredis", "django-redis"),
    "MongoDB": ("mongoose", "mongodb", "pymongo", "motor"),
    "MySQL": ("mysql", "mysql2", "pymysql", "mysqlclient", "mysql-connector-python"),
    "PostgreSQL": (
        "pg",
        "postgres",
        "psycopg",
        "psycopg2",
        "psycopg2-binary",
        "asyncpg",
        "postgresql",
        "npgsql",
    ),
}
LIBRARY_SKILLS = {library: skill for skill, names in LIBRARIES.items() for library in names}


def skills_in_order(text: str) -> list[str]:
    """Each skill once, in the order the text names them."""
    return list(dict.fromkeys(_ALIASES[m.group().lower()] for m in _PATTERN.finditer(text)))


def find_skills(text: str) -> set[str]:
    return set(skills_in_order(text))
