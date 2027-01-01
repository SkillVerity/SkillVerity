"""Free lessons, practice sites and videos for the roadmaps, next to the official guides.

- EXTRA has easier lessons and practice for one step of a roadmap.
- COURSES has a whole course for a skill.

We only link to these pages and never copy them. Each one was opened and checked by hand on
1 January 2027, and job_sources.check_links looks once a week if they are still there.

roadmap.sh is not in these lists. Its terms allow a link to its homepage only, and no copying
and no automatic visits. The website has that one link, and the weekly check leaves it out.
"""

from dataclasses import dataclass
from typing import Literal

Kind = Literal["read", "practise", "watch"]


@dataclass(frozen=True)
class Link:
    title: str
    source: str
    url: str
    kind: Kind


def read(title: str, source: str, url: str) -> Link:
    return Link(title, source, url, "read")


def practise(title: str, source: str, url: str) -> Link:
    return Link(title, source, url, "practise")


def _watch(title: str, channel: str, video: str) -> Link:
    return Link(title, f"{channel} on YouTube", f"https://www.youtube.com/watch?v={video}", "watch")


def _w3(title: str, page: str) -> Link:
    return read(title, "W3Schools", f"https://www.w3schools.com/{page}")


def _exercism(track: str) -> Link:
    return practise("Small exercises", "Exercism", f"https://exercism.org/tracks/{track}")


_JS_INFO = "The Modern JavaScript Tutorial"
_OPEN = "https://fullstackopen.com/en/"
_MEGA = "https://blog.miguelgrinberg.com/post/the-flask-mega-tutorial-part-"
_HANDBOOK = "https://jakevdp.github.io/PythonDataScienceHandbook/"
_TORCH_BOOK = "https://www.learnpytorch.io/"

_SQL_LESSONS = practise("SQL lessons with exercises", "SQLBolt", "https://sqlbolt.com/")
_SQL_INDEXES = read(
    "How indexes make queries fast", "Use The Index, Luke", "https://use-the-index-luke.com/"
)
_GIT_GAME = practise("Git as a game", "Learn Git Branching", "https://learngitbranching.js.org/")

EXTRA: dict[str, tuple[Link, ...]] = {
    # Languages
    "python-basics": (_w3("Python for beginners", "python/python_intro.asp"), _exercism("python")),
    "python-data": (
        _w3("Dictionaries", "python/python_dictionaries.asp"),
        _w3("Lists in one line", "python/python_lists_comprehension.asp"),
    ),
    "python-projects": (
        _w3("Classes with examples", "python/python_classes.asp"),
        practise(
            "Small programs for daily work",
            "Automate the Boring Stuff with Python",
            "https://automatetheboringstuff.com/",
        ),
    ),
    "js-functions": (
        read("Functions from the start", _JS_INFO, "https://javascript.info/function-basics"),
        practise("Array methods with tasks", _JS_INFO, "https://javascript.info/array-methods"),
    ),
    "js-events": (
        practise(
            "Browser events with tasks",
            _JS_INFO,
            "https://javascript.info/introduction-browser-events",
        ),
    ),
    "js-fetch": (
        practise("Async and await with tasks", _JS_INFO, "https://javascript.info/async-await"),
        read("Fetch with examples", _JS_INFO, "https://javascript.info/fetch"),
    ),
    "ts-values": (
        _w3("TypeScript for beginners", "typescript/typescript_intro.php"),
        _exercism("typescript"),
    ),
    "ts-functions": (_w3("Generics with examples", "typescript/typescript_basic_generics.php"),),
    "java-basics": (
        _w3("Java for beginners", "java/java_intro.asp"),
        practise(
            "A free course with exercises",
            "University of Helsinki",
            "https://java-programming.mooc.fi/",
        ),
    ),
    "java-objects": (_w3("HashMap with examples", "java/java_hashmap.asp"), _exercism("java")),
    "csharp-basics": (_w3("C# for beginners", "cs/cs_intro.php"),),
    "csharp-objects": (_exercism("csharp"),),
    "cpp-basics": (_w3("C++ for beginners", "cpp/cpp_intro.asp"),),
    "cpp-memory": (_w3("Vectors with examples", "cpp/cpp_vectors.asp"), _exercism("cpp")),
    "php-basics": (_w3("PHP for beginners", "php/php_intro.asp"), _exercism("php")),
    "php-database": (
        _w3("Safe queries with examples", "php/php_mysql_prepared_statements.asp"),
        read("Good habits in modern PHP", "PHP: The Right Way", "https://phptherightway.com/"),
    ),
    "go-basics": (
        practise("Short examples to run", "Go by Example", "https://gobyexample.com/"),
        _exercism("go"),
    ),
    "go-web": (
        read(
            "A web server in a few lines", "Go by Example", "https://gobyexample.com/http-servers"
        ),
        practise(
            "Build an app test by test",
            "Learn Go with Tests",
            "https://quii.gitbook.io/learn-go-with-tests",
        ),
    ),
    "kotlin-basics": (
        practise(
            "Small exercises in the browser",
            "Kotlin Koans",
            "https://play.kotlinlang.org/koans/overview",
        ),
        _exercism("kotlin"),
    ),
    "kotlin-objects": (
        practise(
            "Build Android apps, step by step",
            "Android Developers",
            "https://developer.android.com/courses/android-basics-compose/course",
        ),
    ),
    "dart-basics": (
        practise(
            "Short exercises in the browser",
            "Dart cheatsheet",
            "https://dart.dev/resources/dart-cheatsheet",
        ),
    ),
    "dart-async": (_exercism("dart"),),
    # Web requests
    "api-http": (
        _w3("The methods with examples", "tags/ref_httpmethods.asp"),
        practise(
            "Send requests to a free test API",
            "JSONPlaceholder",
            "https://jsonplaceholder.typicode.com/guide/",
        ),
    ),
    "api-design": (read("What REST means", "REST API Tutorial", "https://restfulapi.net/"),),
    "api-safety": (
        practise(
            "Find mistakes in a practice API",
            "PortSwigger Web Security Academy",
            "https://portswigger.net/web-security/api-testing",
        ),
    ),
    # Databases
    "pg-tables": (
        _SQL_LESSONS,
        practise(
            "Questions to answer with SQL", "PostgreSQL Exercises", "https://pgexercises.com/"
        ),
    ),
    "pg-design": (_SQL_INDEXES,),
    "mysql-tables": (_w3("MySQL for beginners", "mysql/mysql_intro.asp"), _SQL_LESSONS),
    "mysql-design": (
        _w3("Foreign keys with examples", "mysql/mysql_foreignkey.asp"),
        _SQL_INDEXES,
    ),
    "mongo-documents": (_w3("MongoDB for beginners", "mongodb/"),),
    "mongo-model": (practise("Free courses", "MongoDB University", "https://learn.mongodb.com/"),),
    "redis-keys": (
        practise(
            "Install it and try the first commands",
            "Redis tutorial",
            "https://redis.io/tutorials/howtos/quick-start/",
        ),
    ),
    "redis-cache": (
        read(
            "How a cache works in an app",
            "Redis tutorial",
            "https://redis.io/tutorials/howtos/solutions/microservices/caching/",
        ),
        read(
            "Good habits for caching",
            "Amazon Web Services",
            "https://aws.amazon.com/caching/best-practices/",
        ),
    ),
    # Tools
    "git-commits": (
        _GIT_GAME,
        read("When something went wrong", "Oh Shit, Git!?!", "https://ohshitgit.com/"),
    ),
    "git-branches": (
        _GIT_GAME,
        practise("Hands-on lessons", "GitHub Learn", "https://learn.github.com/skills"),
    ),
    "linux-shell": (
        practise(
            "A lesson with exercises",
            "MIT: The Missing Semester",
            "https://missing.csail.mit.edu/2020/course-shell/",
        ),
        practise(
            "A game that teaches commands",
            "OverTheWire: Bandit",
            "https://overthewire.org/wargames/bandit/",
        ),
    ),
    "linux-network": (
        read(
            "How names become addresses, as a comic",
            "DNSimple",
            "https://dnsimple.com/comics/how-dns-works/",
        ),
        read(
            "Working on another computer",
            "MIT: The Missing Semester",
            "https://missing.csail.mit.edu/2020/command-line/",
        ),
    ),
    "linux-services": (
        practise("Repair a broken server", "SadServers", "https://sadservers.com/"),
    ),
    "docker-images": (
        practise("Docker from the start", "Docker Curriculum", "https://docker-curriculum.com/"),
        practise(
            "Docker in the browser, nothing to install",
            "Play with Docker",
            "https://labs.play-with-docker.com/",
        ),
    ),
    "docker-compose": (
        practise(
            "A learning path with projects",
            "Docker",
            "https://docs.docker.com/learn/paths/get-started-with-docker-containers/",
        ),
    ),
    "k8s-cluster": (
        practise(
            "Install a cluster, step by step",
            "minikube",
            "https://minikube.sigs.k8s.io/docs/start/",
        ),
    ),
    "k8s-deploy": (
        read(
            "The main ideas with examples",
            "Spacelift",
            "https://spacelift.io/blog/kubernetes-tutorial",
        ),
        practise(
            "Run a small app with a database",
            "Kubernetes tutorial",
            "https://kubernetes.io/docs/tutorials/stateless-application/guestbook/",
        ),
    ),
    "airflow-tasks": (
        practise(
            "A first pipeline, step by step",
            "Astronomer",
            "https://www.astronomer.io/docs/airflow/get-started-with-airflow",
        ),
    ),
    "airflow-pipeline": (
        read(
            "How to write good Dags",
            "Astronomer",
            "https://www.astronomer.io/docs/airflow/dag-best-practices",
        ),
    ),
    "tests-first": (
        practise(
            "A short course on pytest",
            "Test Automation University",
            "https://testautomationu.applitools.com/pytest-tutorial/",
        ),
    ),
    "tests-data": (
        practise(
            "A lesson with exercises",
            "CodeRefinery",
            "https://coderefinery.github.io/testing/",
        ),
    ),
    # Web frameworks
    "react-components": (
        _w3("React for beginners", "react/react_intro.asp"),
        practise("Build a small game", "React", "https://react.dev/learn/tutorial-tic-tac-toe"),
    ),
    "react-state": (practise("React with exercises", "Full Stack Open", f"{_OPEN}part1"),),
    "react-data": (
        practise(
            "Load data, with exercises", "Full Stack Open", f"{_OPEN}part2/getting_data_from_server"
        ),
    ),
    "next-pages": (
        read("The React you need first", "Next.js", "https://nextjs.org/learn/react-foundations"),
    ),
    "next-data": (
        practise(
            "Save a form, step by step",
            "Next.js",
            "https://nextjs.org/learn/dashboard-app/mutating-data",
        ),
    ),
    "node-basics": (
        practise(
            "Lessons with projects",
            "The Odin Project",
            "https://www.theodinproject.com/paths/full-stack-javascript/courses/nodejs",
        ),
    ),
    "node-server": (
        practise(
            "A server, with exercises", "Full Stack Open", f"{_OPEN}part3/node_js_and_express"
        ),
    ),
    "django-start": (
        practise(
            "A first site, for beginners",
            "Django Girls",
            "https://tutorial.djangogirls.org/en/",
        ),
    ),
    "django-forms": (
        practise(
            "Build a library website",
            "MDN",
            "https://developer.mozilla.org/en-US/docs/Learn_web_development/Extensions/"
            "Server-side/Django",
        ),
    ),
    "fastapi-start": (
        read(
            "One long guide with examples",
            "freeCodeCamp",
            "https://www.freecodecamp.org/news/fastapi-quickstart/",
        ),
    ),
    "fastapi-app": (
        practise(
            "An app with tests",
            "TestDriven.io",
            "https://testdriven.io/blog/fastapi-crud/",
        ),
        read(
            "A complete project to read",
            "FastAPI on GitHub",
            "https://github.com/fastapi/full-stack-fastapi-template",
        ),
    ),
    "flask-start": (
        practise("The Flask Mega-Tutorial", "Miguel Grinberg", f"{_MEGA}i-hello-world"),
    ),
    "flask-app": (
        practise("Add a database, step by step", "Miguel Grinberg", f"{_MEGA}iv-database"),
    ),
    "laravel-start": (
        practise(
            "30 days to learn Laravel",
            "Laracasts",
            "https://laracasts.com/series/30-days-to-learn-laravel-11",
        ),
    ),
    "laravel-data": (
        read(
            "How records belong together",
            "Laravel guide to relationships",
            "https://laravel.com/php/docs/eloquent-relationships",
        ),
    ),
    "flutter-start": (
        practise(
            "A first app, step by step",
            "Google Codelabs",
            "https://codelabs.developers.google.com/codelabs/flutter-codelab-first",
        ),
    ),
    "flutter-data": (
        practise(
            "More guided projects",
            "Flutter",
            "https://docs.flutter.dev/reference/learning-resources",
        ),
    ),
    # Data
    "pandas-tables": (
        _w3("pandas for beginners", "python/pandas/default.asp"),
        read(
            "Tables explained",
            "Python Data Science Handbook",
            f"{_HANDBOOK}03.00-introduction-to-pandas.html",
        ),
    ),
    "pandas-clean": (
        _w3("Cleaning data", "python/pandas/pandas_cleaning.asp"),
        practise(
            "Exercises with real data",
            "pandas exercises on GitHub",
            "https://github.com/guipsamora/pandas_exercises",
        ),
    ),
    "tf-first": (
        _watch("What a neural network is", "3Blue1Brown", "aircAruvnKk"),
        practise(
            "A network to play with", "TensorFlow Playground", "https://playground.tensorflow.org/"
        ),
    ),
    "tf-check": (
        read(
            "When a model only remembers",
            "Google: Machine Learning Crash Course",
            "https://developers.google.com/machine-learning/crash-course/overfitting/overfitting",
        ),
    ),
    "torch-first": (
        practise(
            "PyTorch from the start", "Learn PyTorch", f"{_TORCH_BOOK}00_pytorch_fundamentals/"
        ),
    ),
    "torch-train": (
        practise("Training, step by step", "Learn PyTorch", f"{_TORCH_BOOK}01_pytorch_workflow/"),
    ),
}

_CAMP, _MOSH, _NANA = "freeCodeCamp", "Programming with Mosh", "TechWorld with Nana"

COURSES: dict[str, tuple[Link, ...]] = {
    "Python": (
        _watch("Python, full course for beginners", _CAMP, "rfscVS0vtbw"),
        practise("CS50's Python course", "Harvard", "https://cs50.harvard.edu/python/"),
    ),
    "JavaScript": (
        _watch("JavaScript, full course for beginners", _CAMP, "PkZNo7MFNFg"),
        practise("Lessons and projects", _CAMP, "https://www.freecodecamp.org/learn/"),
    ),
    "TypeScript": (_watch("TypeScript course for beginners", "Academind", "BwuLxPH8IDs"),),
    "Java": (_watch("Java, full course for beginners", _MOSH, "eIrMbAQSU34"),),
    "C#": (_watch("C#, full course for beginners", _CAMP, "GhQdlIFylQ8"),),
    "C++": (_watch("C++, full course for beginners", _CAMP, "vLnPwxZdW4Y"),),
    "PHP": (_watch("PHP, full course", _CAMP, "OK_JCtrrv-c"),),
    "Go": (_watch("Go, tutorial for beginners", _CAMP, "YS4e4q9oBaU"),),
    "Kotlin": (_watch("Kotlin course for beginners", _CAMP, "F9UC9DY-vIU"),),
    "Dart": (_watch("Dart, full course", _CAMP, "Ej_Pcr4uC2Q"),),
    "REST APIs": (_watch("APIs for beginners", _CAMP, "GZvSYJDk-us"),),
    "PostgreSQL": (_watch("PostgreSQL, full course for beginners", _CAMP, "qw--VYLpxG4"),),
    "MySQL": (_watch("SQL course for beginners", _MOSH, "7S_tz1z_5bA"),),
    "MongoDB": (_watch("MongoDB tutorial, part 1", "Net Ninja", "ExcRbA7fy_A"),),
    "Redis": (_watch("Redis course", _CAMP, "XCsS_NVAa1g"),),
    "Docker": (_watch("Docker for beginners, full course", _NANA, "3c-iBn73dDE"),),
    "Kubernetes": (_watch("Kubernetes for beginners, full course", _NANA, "X48VuDVv0do"),),
    "Git": (_watch("Git and GitHub for beginners", _CAMP, "RGOj5yH7evk"),),
    "Linux": (_watch("Linux, crash course for beginners", _CAMP, "ROjZy1WbCIA"),),
    "React": (
        _watch("React course for beginners", _CAMP, "bMknfKXIFA8"),
        practise("A full web course", "Full Stack Open", "https://fullstackopen.com/en/"),
    ),
    "Next.js": (_watch("Next.js for beginners", _MOSH, "ZVnjOPwW4ZA"),),
    "Node.js": (_watch("Node.js and Express, full course", _CAMP, "Oe421EPjeBE"),),
    "Django": (_watch("Django, full course for beginners", _CAMP, "F5mRW0jo-U4"),),
    "FastAPI": (_watch("Build an API with Python", _CAMP, "0sOvCWFmrtA"),),
    "Flask": (_watch("Flask, full tutorial", _CAMP, "Z1RJmh_OqeA"),),
    "Laravel": (_watch("30 days to learn Laravel", "Laracasts", "SqTdHCTWqks"),),
    "Flutter": (_watch("Flutter course for beginners", _CAMP, "VPvVD8t02U8"),),
    "Pandas": (_watch("pandas, complete tutorial", "Keith Galli", "vmEHCJofslg"),),
    "TensorFlow": (_watch("TensorFlow 2, complete course", _CAMP, "tPYj3fFJGjk"),),
    "PyTorch": (_watch("PyTorch, full course", _CAMP, "V_xro1bcAuA"),),
    "Airflow": (_watch("Airflow for beginners, full course", "coder2j", "K9AnJ9_ZAXE"),),
    "Testing": (_watch("How to test Python code with pytest", _CAMP, "cHYq1MRoyI0"),),
}


def address_to_check(url: str) -> str:
    """YouTube answers "fine" even for a video that is gone, so ask its own lookup instead."""
    if url.startswith("https://www.youtube.com/watch"):
        return f"https://www.youtube.com/oembed?format=json&url={url}"
    return url
