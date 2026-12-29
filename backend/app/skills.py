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

_ALIASES = {alias: skill for skill, aliases in NAMES.items() for alias in aliases}
_PATTERN = re.compile(
    # Longest first, so "react native" style names never match half of a longer one.
    r"(?<![\w.#+-])(?:"
    + "|".join(re.escape(a) for a in sorted(_ALIASES, key=len, reverse=True))
    + r")(?![\w#+]|\.\w|-\w)",
    re.IGNORECASE,
)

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
