"""What to learn for every skill we know: a few topics in order, with links to official guides.
Easier lessons, practice and videos are in learning_links.py.

Topics are shared. Linux is one topic, used by Docker, Kubernetes and Airflow, so a student who
finished it for one roadmap does not learn it again for another.
"""

from dataclasses import dataclass

from app.learning_links import COURSES, EXTRA, Link
from app.learning_links import practise as _try
from app.learning_links import read as _read


@dataclass(frozen=True)
class Topic:
    id: str
    title: str
    goal: str
    hours: int
    links: tuple[Link, ...]
    # Why another skill needs this first. Only for topics that are used that way.
    why: str = ""


@dataclass(frozen=True)
class Road:
    # What to learn first: the skill it belongs to, and the topic.
    first: tuple[tuple[str, str], ...]
    own: tuple[str, ...]


_MDN = "https://developer.mozilla.org/en-US/docs/"
_LEARN = _MDN + "Learn_web_development/"
_DO = "https://www.digitalocean.com/community/tutorials/"
_DOCKER = "https://docs.docker.com/"
_K8S = "https://kubernetes.io/docs/"
_PG = "https://www.postgresql.org/docs/current/"
_MYSQL = "https://dev.mysql.com/doc/refman/8.4/en/"
_MONGO = "https://www.mongodb.com/docs/manual/"
_REDIS = "https://redis.io/docs/latest/develop/"
_PY = "https://docs.python.org/3/tutorial/"
_REACT = "https://react.dev/learn"
_NEXT = "https://nextjs.org/"
_NODE = "https://nodejs.org/learn/"
_TS = "https://www.typescriptlang.org/docs/handbook/"
_JAVA = "https://dev.java/learn/"
_CSHARP = "https://learn.microsoft.com/en-us/dotnet/csharp/"
_CPP = "https://www.learncpp.com/cpp-tutorial/"
_PHP = "https://www.php.net/manual/en/"
_GO = "https://go.dev/doc/"
_KOTLIN = "https://kotlinlang.org/docs/"
_DART = "https://dart.dev/"
_DJANGO = "https://docs.djangoproject.com/en/stable/"
_FASTAPI = "https://fastapi.tiangolo.com/tutorial/"
_FLASK = "https://flask.palletsprojects.com/en/stable/"
_LARAVEL = "https://laravel.com/php/docs/"
_FLUTTER = "https://docs.flutter.dev/"
_PANDAS = "https://pandas.pydata.org/docs/"
_TF = "https://www.tensorflow.org/tutorials/"
_TORCH = "https://docs.pytorch.org/tutorials/beginner/"
_AIRFLOW = "https://airflow.apache.org/docs/apache-airflow/stable/"
_PYTEST = "https://docs.pytest.org/en/stable/"
_GIT = "https://git-scm.com/book/en/v2/"

_ALL = (
    # Python
    Topic(
        "python-basics",
        "Python basics",
        "Write small programs with values, loops and functions",
        5,
        (
            _try("Values and text", "Python tutorial: An informal introduction",
                 _PY + "introduction.html"),
            _try("Loops and functions", "Python tutorial: More control flow tools",
                 _PY + "controlflow.html"),
        ),
        "It is written in Python, so the basics come first.",
    ),
    Topic(
        "python-data",
        "Lists and dictionaries",
        "Sort, filter and count a list of records",
        4,
        (
            _try("Collections", "Python tutorial: Data structures", _PY + "datastructures.html"),
            _read("Files and JSON", "Python tutorial: Input and output",
                  _PY + "inputoutput.html"),
        ),
    ),
    Topic(
        "python-projects",
        "Classes and packages",
        "Split a program into parts and install what it needs",
        5,
        (
            _read("Classes", "Python tutorial: Classes", _PY + "classes.html"),
            _try("Virtual environments", "Python tutorial: Virtual environments and packages",
                 _PY + "venv.html"),
        ),
    ),
    # JavaScript and TypeScript
    Topic(
        "js-functions",
        "Functions and arrays",
        "Sort and filter a list of items in plain JavaScript",
        5,
        (
            _read("Functions", "MDN guide to functions", _MDN + "Web/JavaScript/Guide/Functions"),
            _try("Arrays", "MDN lesson on arrays", _LEARN + "Core/Scripting/Arrays"),
        ),
        "It is built on JavaScript, so the basics come first.",
    ),
    Topic(
        "js-events",
        "Pages and events",
        "Make a form respond as someone fills it in",
        6,
        (
            _try("Events", "MDN introduction to events", _LEARN + "Core/Scripting/Events"),
            _try("Objects", "MDN lesson on objects", _LEARN + "Core/Scripting/Object_basics"),
        ),
    ),
    Topic(
        "js-fetch",
        "Loading data from an API",
        "Show live data on a page, and a message when it fails",
        5,
        (
            _read("Promises", "MDN guide to promises",
                  _MDN + "Web/JavaScript/Guide/Using_promises"),
            _try("Fetch", "MDN guide to fetch", _MDN + "Web/API/Fetch_API/Using_Fetch"),
        ),
    ),
    Topic(
        "ts-values",
        "Types for values",
        "Add types to a small script you already have",
        4,
        (
            _read("First types", "TypeScript handbook: The basics", _TS + "2/basic-types.html"),
            _read("Everyday types", "TypeScript handbook: Everyday types",
                  _TS + "2/everyday-types.html"),
        ),
    ),
    Topic(
        "ts-functions",
        "Types for functions and objects",
        "Describe what each function takes and gives back",
        4,
        (
            _read("Functions", "TypeScript handbook: More on functions", _TS + "2/functions.html"),
            _read("Objects", "TypeScript handbook: Object types", _TS + "2/objects.html"),
        ),
    ),
    # Other languages
    Topic(
        "java-basics",
        "Java basics",
        "Write, compile and run a first program",
        5,
        (
            _try("Your first program", "dev.java: Getting started", _JAVA + "getting-started/"),
            _read("The language", "dev.java: Java language basics", _JAVA + "language-basics/"),
        ),
    ),
    Topic(
        "java-objects",
        "Classes and collections",
        "Model a few real things, then keep them in lists and maps",
        6,
        (
            _read("Classes and objects", "dev.java: Classes and objects",
                  _JAVA + "classes-objects/"),
            _read("Lists and maps", "dev.java: The Collections Framework",
                  _JAVA + "api/collections-framework/"),
        ),
    ),
    Topic(
        "csharp-basics",
        "C# basics",
        "Write a first program with values and loops",
        5,
        (
            _read("The language", "Microsoft: A tour of C#", _CSHARP + "tour-of-csharp/"),
            _try("Your first program", "Microsoft: Hello World tutorial",
                 _CSHARP + "tour-of-csharp/tutorials/hello-world"),
        ),
    ),
    Topic(
        "csharp-objects",
        "Classes and queries",
        "Model a few real things, then filter them with LINQ",
        6,
        (
            _try("Classes", "Microsoft tutorial on classes and objects",
                 _CSHARP + "fundamentals/tutorials/classes"),
            _read("LINQ", "Microsoft guide to LINQ", _CSHARP + "linq/"),
        ),
    ),
    Topic(
        "cpp-basics",
        "C++ basics",
        "Write, compile and run a first program",
        6,
        (
            _read("How a program is built", "LearnCpp: Statements and the structure of a program",
                  _CPP + "statements-and-the-structure-of-a-program/"),
            _try("Functions", "LearnCpp: Introduction to functions",
                 _CPP + "introduction-to-functions/"),
        ),
    ),
    Topic(
        "cpp-memory",
        "Classes, vectors and memory",
        "Keep objects in a vector, and know who frees the memory",
        7,
        (
            _read("Vectors", "LearnCpp: Introduction to std::vector",
                  _CPP + "introduction-to-stdvector-and-list-constructors/"),
            _read("Smart pointers", "LearnCpp: Smart pointers and move semantics",
                  _CPP + "introduction-to-smart-pointers-move-semantics/"),
        ),
    ),
    Topic(
        "php-basics",
        "PHP basics",
        "Make a page that greets someone by the name they typed",
        5,
        (
            _try("A first page", "PHP manual: A simple tutorial", _PHP + "tutorial.php"),
            _read("The language", "PHP manual: Language reference", _PHP + "langref.php"),
        ),
        "It is written in PHP, so the basics come first.",
    ),
    Topic(
        "php-database",
        "Classes and a database",
        "Save what someone typed, safely",
        6,
        (
            _read("Classes and objects", "PHP manual: Classes and objects",
                  _PHP + "language.oop5.php"),
            _try("Prepared statements", "PHP manual: Prepared statements",
                 _PHP + "pdo.prepared-statements.php"),
        ),
    ),
    Topic(
        "go-basics",
        "Go basics",
        "Write small programs with functions, slices and maps",
        5,
        (
            _try("The language", "A Tour of Go", "https://go.dev/tour/"),
            _try("Your first module", "Go tutorial: Getting started",
                 _GO + "tutorial/getting-started"),
        ),
    ),
    Topic(
        "go-web",
        "A small web service",
        "Answer web requests with only the standard library",
        6,
        (
            _try("Web pages", "Go: Writing web applications", _GO + "articles/wiki/"),
            _read("Good habits", "Go: Effective Go", _GO + "effective_go"),
        ),
    ),
    Topic(
        "kotlin-basics",
        "Kotlin basics",
        "Write small programs with functions and null safety",
        5,
        (
            _try("The language", "Kotlin: Take a tour", _KOTLIN + "kotlin-tour-welcome.html"),
            _read("Null safety", "Kotlin guide to null safety", _KOTLIN + "null-safety.html"),
        ),
    ),
    Topic(
        "kotlin-objects",
        "Classes and coroutines",
        "Model a few real things, then load them without blocking",
        6,
        (
            _read("Classes", "Kotlin guide to classes", _KOTLIN + "classes.html"),
            _try("Coroutines", "Kotlin: Coroutines basics", _KOTLIN + "coroutines-basics.html"),
        ),
    ),
    Topic(
        "dart-basics",
        "Dart basics",
        "Write small programs with functions and classes",
        5,
        (
            _read("The language", "Dart: Introduction to Dart", _DART + "language"),
            _read("Classes", "Dart guide to classes", _DART + "language/classes"),
        ),
        "Every screen is written in Dart, so the basics come first.",
    ),
    Topic(
        "dart-async",
        "Waiting for data",
        "Load data from the internet and handle a failure",
        4,
        (
            _try("Futures and async", "Dart: Asynchronous programming",
                 _DART + "libraries/async/async-await"),
            _read("Null safety", "Dart: Sound null safety", _DART + "null-safety"),
        ),
    ),
    # REST APIs
    Topic(
        "api-http",
        "How HTTP works",
        "Know what a request and an answer are made of",
        3,
        (
            _read("Requests and answers", "MDN: Overview of HTTP",
                  _MDN + "Web/HTTP/Guides/Overview"),
            _read("Status codes", "MDN: HTTP response status codes",
                  _MDN + "Web/HTTP/Reference/Status"),
        ),
        "Every request to it is a web request, so know what one is made of.",
    ),
    Topic(
        "api-design",
        "Design the addresses",
        "Plan the addresses and answers for one small app",
        4,
        (
            _read("Addresses and methods", "Microsoft: Web API design best practices",
                  "https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-design"),
            _read("Methods", "MDN: HTTP request methods", _MDN + "Web/HTTP/Reference/Methods"),
        ),
    ),
    Topic(
        "api-safety",
        "Keep it safe",
        "Check every input, and check who is asking",
        4,
        (
            _read("Common mistakes", "OWASP: API Security Top 10",
                  "https://api-security.owasp.org/editions/2023/en/0x11-t10/"),
            _read("Safe habits", "OWASP REST security cheat sheet",
                  "https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html"),
        ),
    ),
    # Databases
    Topic(
        "pg-tables",
        "Tables and queries",
        "Make two tables and read from both of them",
        5,
        (
            _try("First tables", "PostgreSQL tutorial: The SQL language",
                 _PG + "tutorial-sql.html"),
            _try("Joins", "PostgreSQL tutorial: Joins between tables", _PG + "tutorial-join.html"),
        ),
    ),
    Topic(
        "pg-design",
        "Rules, indexes and transactions",
        "Stop wrong data, and find out why a query is slow",
        5,
        (
            _read("Rules for data", "PostgreSQL guide to constraints",
                  _PG + "ddl-constraints.html"),
            _read("Indexes", "PostgreSQL guide to indexes", _PG + "indexes-intro.html"),
            _read("Slow queries", "PostgreSQL: Using EXPLAIN", _PG + "using-explain.html"),
        ),
    ),
    Topic(
        "mysql-tables",
        "Tables and queries",
        "Make two tables and read from both of them",
        5,
        (
            _try("First tables", "MySQL tutorial", _MYSQL + "tutorial.html"),
            _try("Common queries", "MySQL: Examples of common queries",
                 _MYSQL + "examples.html"),
        ),
    ),
    Topic(
        "mysql-design",
        "Keys, indexes and transactions",
        "Stop wrong data, and find out why a query is slow",
        5,
        (
            _read("Foreign keys", "MySQL guide to foreign keys",
                  _MYSQL + "create-table-foreign-keys.html"),
            _read("Indexes", "MySQL: How MySQL uses indexes", _MYSQL + "mysql-indexes.html"),
        ),
    ),
    Topic(
        "mongo-documents",
        "Documents and queries",
        "Save a few documents, find them and change them",
        4,
        (
            _try("First documents", "MongoDB: Getting started",
                 _MONGO + "tutorial/getting-started/"),
            _read("Save and find", "MongoDB: CRUD operations", _MONGO + "crud/"),
        ),
    ),
    Topic(
        "mongo-model",
        "Plan the data",
        "Decide what belongs in one document, then speed it up",
        5,
        (
            _read("Data modelling", "MongoDB guide to data modelling", _MONGO + "data-modeling/"),
            _read("Indexes", "MongoDB guide to indexes", _MONGO + "indexes/"),
        ),
    ),
    Topic(
        "redis-keys",
        "Keys and data types",
        "Store and read your first values",
        3,
        (
            _read("Keys and values", "Redis guide to keys",
                  _REDIS + "using-commands/keyspace/"),
            _read("Data types", "Redis guide to data types", _REDIS + "data-types/"),
        ),
    ),
    Topic(
        "redis-cache",
        "Caching",
        "Make the slowest page of an app load faster",
        4,
        (
            _try("Keep one record", "Redis guide to hashes", _REDIS + "data-types/hashes/"),
            _read("When memory is full", "Redis guide to key eviction",
                  _REDIS + "reference/eviction/"),
        ),
    ),
    # Tools
    Topic(
        "git-commits",
        "Save your work in commits",
        "Record changes, read the history and undo a mistake",
        3,
        (
            _try("Record changes", "Pro Git: Recording changes",
                 _GIT + "Git-Basics-Recording-Changes-to-the-Repository"),
            _try("Undo things", "Pro Git: Undoing things", _GIT + "Git-Basics-Undoing-Things"),
        ),
    ),
    Topic(
        "git-branches",
        "Branches and pull requests",
        "Work on a branch, fix a conflict and merge it",
        4,
        (
            _try("Branches", "Pro Git: Basic branching and merging",
                 _GIT + "Git-Branching-Basic-Branching-and-Merging"),
            _try("Pull requests", "GitHub: Hello World",
                 "https://docs.github.com/en/get-started/using-github/hello-world"),
        ),
    ),
    Topic(
        "linux-shell",
        "Linux command line",
        "Find your way around a server without a mouse",
        3,
        (
            _try("Files and folders", "Ubuntu: The Linux command line for beginners",
                 "https://ubuntu.com/tutorials/command-line-for-beginners"),
            _read("Reading logs", "DigitalOcean guide to journalctl",
                  _DO + "how-to-use-journalctl-to-view-and-manipulate-systemd-logs"),
        ),
        "Servers have no desktop, so every later step is typed.",
    ),
    Topic(
        "linux-network",
        "Networking and SSH",
        "Know how a request reaches a server, and how you sign in to it",
        3,
        (
            _read("Names and addresses", "MDN: What is a domain name?",
                  _LEARN + "Howto/Web_mechanics/What_is_a_domain_name"),
            _read("Ports", "MDN: Port", _MDN + "Glossary/Port"),
            _try("Signing in with SSH", "DigitalOcean guide to SSH",
                 _DO + "how-to-use-ssh-to-connect-to-a-remote-server"),
        ),
        "Its parts talk over a network. You need ports to connect them.",
    ),
    Topic(
        "linux-services",
        "Services",
        "Keep an app running, and find out why it stopped",
        4,
        (
            _read("Run an app as a service", "DigitalOcean guide to systemd units",
                  _DO + "understanding-systemd-units-and-unit-files"),
            _try("Start and stop it", "DigitalOcean guide to systemctl",
                 _DO + "how-to-use-systemctl-to-manage-systemd-services-and-units"),
        ),
    ),
    Topic(
        "docker-images",
        "Images and containers",
        "Package an app so it starts the same way on any computer",
        5,
        (
            _read("What a container is", "Docker: What is a container?",
                  _DOCKER + "learn/content/what-is-a-container/"),
            _try("Your first Dockerfile", "Docker: Write your first Dockerfile",
                 _DOCKER + "learn/content/write-your-first-dockerfile/"),
        ),
        "It runs containers, so you need to build one first.",
    ),
    Topic(
        "docker-compose",
        "Docker Compose",
        "Start an app and its database with one command",
        4,
        (
            _try("Two services together", "Docker Compose quickstart",
                 _DOCKER + "compose/gettingstarted/"),
            _read("Keep the data", "Docker guide to volumes",
                  _DOCKER + "engine/storage/volumes/"),
        ),
    ),
    Topic(
        "k8s-cluster",
        "Clusters",
        "Start a small cluster on your own laptop",
        4,
        (
            _try("Create a cluster", "Kubernetes tutorial with Minikube",
                 _K8S + "tutorials/kubernetes-basics/create-cluster/cluster-intro/"),
            _read("kubectl commands", "kubectl quick reference",
                  _K8S + "reference/kubectl/quick-reference/"),
        ),
    ),
    Topic(
        "k8s-deploy",
        "Deployments",
        "Run two copies of an app and update them without stopping",
        5,
        (
            _try("Deploy an app", "Kubernetes tutorial on deployments",
                 _K8S + "tutorials/kubernetes-basics/deploy-app/deploy-intro/"),
            _try("Update it", "Kubernetes tutorial on rolling updates",
                 _K8S + "tutorials/kubernetes-basics/update/update-intro/"),
        ),
    ),
    Topic(
        "airflow-tasks",
        "Tasks and schedules",
        "Run one Python task every morning",
        4,
        (
            _try("Your first workflow", "Airflow 101 tutorial",
                 _AIRFLOW + "tutorial/fundamentals.html"),
        ),
    ),
    Topic(
        "airflow-pipeline",
        "Connected tasks",
        "Load data, clean it, then save it",
        5,
        (
            _read("Order and retries", "Airflow guide to Dags",
                  _AIRFLOW + "core-concepts/dags.html"),
            _read("Good habits", "Airflow best practices", _AIRFLOW + "best-practices.html"),
        ),
    ),
    Topic(
        "tests-first",
        "First tests",
        "Check one rule of an app you already have",
        3,
        (
            _try("Write and run a test", "pytest: Get started",
                 _PYTEST + "getting-started.html"),
            _read("Check for an error", "pytest: Assertions", _PYTEST + "how-to/assert.html"),
        ),
    ),
    Topic(
        "tests-data",
        "Test data",
        "Give every test a clean set of records",
        4,
        (
            _read("Fixtures", "pytest guide to fixtures", _PYTEST + "how-to/fixtures.html"),
            _try("Many cases at once", "pytest guide to parametrized tests",
                 _PYTEST + "how-to/parametrize.html"),
        ),
    ),
    # Web frameworks
    Topic(
        "react-components",
        "Components",
        "Split a page into small reusable parts",
        5,
        (
            _try("Plan the page", "React: Thinking in React", _REACT + "/thinking-in-react"),
            _read("Pass data down", "React guide to props",
                  _REACT + "/passing-props-to-a-component"),
        ),
        "Its pages are React components, so learn those first.",
    ),
    Topic(
        "react-state",
        "State",
        "Update the page when someone makes a choice",
        5,
        (
            _try("Remember a choice", "React guide to state",
                 _REACT + "/state-a-components-memory"),
            _read("Share it", "React: Sharing state between components",
                  _REACT + "/sharing-state-between-components"),
        ),
    ),
    Topic(
        "react-data",
        "Loading data",
        "Show live data from an API",
        4,
        (
            _read("Effects", "React guide to effects", _REACT + "/synchronizing-with-effects"),
            _read("When not to use them", "React: You might not need an effect",
                  _REACT + "/you-might-not-need-an-effect"),
        ),
    ),
    Topic(
        "next-pages",
        "Pages and layouts",
        "Make a small site with three linked pages",
        4,
        (
            _try("Your first app", "Next.js: Learn the App Router",
                 _NEXT + "learn/dashboard-app"),
            _read("Pages", "Next.js guide to layouts and pages",
                  _NEXT + "docs/app/getting-started/layouts-and-pages"),
        ),
    ),
    Topic(
        "next-data",
        "Data on the server",
        "Read data on the server and save a form",
        6,
        (
            _read("Load data", "Next.js guide to fetching data",
                  _NEXT + "docs/app/getting-started/fetching-data"),
            _read("Server and client", "Next.js guide to server and client components",
                  _NEXT + "docs/app/getting-started/server-and-client-components"),
        ),
    ),
    Topic(
        "node-basics",
        "Node.js basics",
        "Run JavaScript outside the browser and read a file",
        4,
        (
            _read("What it is", "Node.js: Introduction",
                  _NODE + "getting-started/introduction-to-nodejs"),
            _try("Read a file", "Node.js: Reading files",
                 _NODE + "manipulating-files/reading-files-with-nodejs"),
        ),
    ),
    Topic(
        "node-server",
        "A small web server",
        "Answer requests, check the input and handle errors",
        6,
        (
            _try("Routes", "Express guide to routing", "https://expressjs.com/en/guide/routing/"),
            _read("Errors", "Express guide to error handling",
                  "https://expressjs.com/en/guide/error-handling/"),
        ),
    ),
    Topic(
        "django-start",
        "Pages and models",
        "Make a small app that reads from a database",
        6,
        (
            _try("First app", "Django tutorial, part 1", _DJANGO + "intro/tutorial01/"),
            _try("Models", "Django tutorial, part 2", _DJANGO + "intro/tutorial02/"),
        ),
    ),
    Topic(
        "django-forms",
        "Forms and accounts",
        "Let people sign in and save something of their own",
        6,
        (
            _try("Forms", "Django tutorial, part 4", _DJANGO + "intro/tutorial04/"),
            _read("Sign in", "Django guide to user accounts",
                  _DJANGO + "topics/auth/default/"),
        ),
    ),
    Topic(
        "fastapi-start",
        "Requests and checks",
        "Answer a request and refuse input that is wrong",
        4,
        (
            _try("First steps", "FastAPI tutorial: First steps", _FASTAPI + "first-steps/"),
            _try("Check the input", "FastAPI tutorial: Request body", _FASTAPI + "body/"),
        ),
    ),
    Topic(
        "fastapi-app",
        "Database and sign-in",
        "Save records, and only show people their own",
        6,
        (
            _try("Database", "FastAPI tutorial: SQL databases", _FASTAPI + "sql-databases/"),
            _read("Sign in", "FastAPI tutorial: Security", _FASTAPI + "security/"),
        ),
    ),
    Topic(
        "flask-start",
        "Routes and pages",
        "Make a site with a few pages and a form",
        4,
        (
            _try("Quickstart", "Flask: Quickstart", _FLASK + "quickstart/"),
            _read("Templates", "Flask tutorial: Templates", _FLASK + "tutorial/templates/"),
        ),
    ),
    Topic(
        "flask-app",
        "A complete small app",
        "Add a database, sign-in and tests",
        7,
        (
            _try("Build a blog", "Flask tutorial", _FLASK + "tutorial/"),
            _read("Test it", "Flask tutorial: Test coverage", _FLASK + "tutorial/tests/"),
        ),
    ),
    Topic(
        "laravel-start",
        "Routes and pages",
        "Make a site with a few pages and a form",
        5,
        (
            _read("Routes", "Laravel guide to routing", _LARAVEL + "routing"),
            _read("Check the input", "Laravel guide to validation", _LARAVEL + "validation"),
        ),
    ),
    Topic(
        "laravel-data",
        "Models and migrations",
        "Save records and change the tables safely",
        6,
        (
            _read("Models", "Laravel: Getting started with Eloquent", _LARAVEL + "eloquent"),
            _read("Migrations", "Laravel guide to migrations", _LARAVEL + "migrations"),
        ),
    ),
    Topic(
        "flutter-start",
        "Widgets and layout",
        "Build one screen that fits small and large phones",
        6,
        (
            _try("Your first app", "Flutter learning pathway", _FLUTTER + "learn/pathway"),
            _read("Layouts", "Flutter guide to layouts", _FLUTTER + "ui/layout"),
        ),
    ),
    Topic(
        "flutter-data",
        "State and live data",
        "Show data from an API and update the screen",
        6,
        (
            _try("Load data", "Flutter: Fetch data from the internet",
                 _FLUTTER + "cookbook/networking/fetch-data"),
            _read("State", "Flutter guide to state management",
                  _FLUTTER + "data-and-backend/state-mgmt/intro"),
        ),
    ),
    # Data
    Topic(
        "pandas-tables",
        "Tables in Python",
        "Load a file and pick the rows you need",
        4,
        (
            _try("First steps", "pandas: 10 minutes to pandas",
                 _PANDAS + "user_guide/10min.html"),
            _read("Load files", "pandas: Reading and writing tables",
                  _PANDAS + "getting_started/intro_tutorials/02_read_write.html"),
        ),
    ),
    Topic(
        "pandas-clean",
        "Clean and group data",
        "Fix missing values, then answer a question with the data",
        5,
        (
            _read("Missing values", "pandas guide to missing data",
                  _PANDAS + "user_guide/missing_data.html"),
            _read("Group and count", "pandas guide to group by",
                  _PANDAS + "user_guide/groupby.html"),
        ),
    ),
    Topic(
        "tf-first",
        "Your first model",
        "Train a small model that reads handwritten numbers",
        4,
        (
            _try("Train one", "TensorFlow quickstart for beginners",
                 _TF + "quickstart/beginner"),
            _try("Sort pictures", "TensorFlow: Basic classification",
                 _TF + "keras/classification"),
        ),
    ),
    Topic(
        "tf-check",
        "Check and save a model",
        "See if it works on data it has never seen",
        5,
        (
            _read("When a model memorises", "TensorFlow: Overfit and underfit",
                  _TF + "keras/overfit_and_underfit"),
            _try("Save it", "TensorFlow: Save and load models", _TF + "keras/save_and_load"),
        ),
    ),
    Topic(
        "torch-first",
        "Tensors and data",
        "Load a set of pictures, ready for training",
        4,
        (
            _try("Tensors", "PyTorch tutorial: Tensors", _TORCH + "basics/tensorqs_tutorial.html"),
            _try("Data", "PyTorch tutorial: Datasets and DataLoaders",
                 _TORCH + "basics/data_tutorial.html"),
        ),
    ),
    Topic(
        "torch-train",
        "Train a model",
        "Build a small network and check it on unseen data",
        6,
        (
            _try("Build it", "PyTorch tutorial: Build the neural network",
                 _TORCH + "basics/buildmodel_tutorial.html"),
            _try("Train it", "PyTorch tutorial: Optimizing model parameters",
                 _TORCH + "basics/optimization_tutorial.html"),
        ),
    ),
)  # fmt: skip
TOPICS = {topic.id: topic for topic in _ALL}

_PYTHON = ("Python", "python-basics")
_JS = ("JavaScript", "js-functions")
_LINUX = ("Linux", "linux-shell")
_HTTP = ("REST APIs", "api-http")

ROADS: dict[str, Road] = {
    "Python": Road((), ("python-basics", "python-data", "python-projects")),
    "JavaScript": Road((), ("js-functions", "js-events", "js-fetch")),
    "TypeScript": Road((_JS,), ("ts-values", "ts-functions")),
    "Java": Road((), ("java-basics", "java-objects")),
    "C#": Road((), ("csharp-basics", "csharp-objects")),
    "C++": Road((), ("cpp-basics", "cpp-memory")),
    "PHP": Road((), ("php-basics", "php-database")),
    "Go": Road((), ("go-basics", "go-web")),
    "Kotlin": Road((), ("kotlin-basics", "kotlin-objects")),
    "Dart": Road((), ("dart-basics", "dart-async")),
    "REST APIs": Road((), ("api-http", "api-design", "api-safety")),
    "PostgreSQL": Road((), ("pg-tables", "pg-design")),
    "MySQL": Road((), ("mysql-tables", "mysql-design")),
    "MongoDB": Road((), ("mongo-documents", "mongo-model")),
    "Redis": Road((), ("redis-keys", "redis-cache")),
    "Docker": Road((_LINUX,), ("docker-images", "docker-compose")),
    "Kubernetes": Road(
        (_LINUX, ("Linux", "linux-network"), ("Docker", "docker-images")),
        ("k8s-cluster", "k8s-deploy"),
    ),
    "Git": Road((), ("git-commits", "git-branches")),
    "Linux": Road((), ("linux-shell", "linux-network", "linux-services")),
    "React": Road((_JS,), ("react-components", "react-state", "react-data")),
    "Next.js": Road((_JS, ("React", "react-components")), ("next-pages", "next-data")),
    "Node.js": Road((_JS, _HTTP), ("node-basics", "node-server")),
    "Django": Road((_PYTHON,), ("django-start", "django-forms")),
    "FastAPI": Road((_PYTHON, _HTTP), ("fastapi-start", "fastapi-app")),
    "Flask": Road((_PYTHON,), ("flask-start", "flask-app")),
    "Laravel": Road((("PHP", "php-basics"),), ("laravel-start", "laravel-data")),
    "Flutter": Road((("Dart", "dart-basics"),), ("flutter-start", "flutter-data")),
    "Pandas": Road((_PYTHON,), ("pandas-tables", "pandas-clean")),
    "TensorFlow": Road((_PYTHON,), ("tf-first", "tf-check")),
    "PyTorch": Road((_PYTHON,), ("torch-first", "torch-train")),
    "Airflow": Road((_PYTHON, _LINUX), ("airflow-tasks", "airflow-pipeline")),
    "Testing": Road((_PYTHON,), ("tests-first", "tests-data")),
}

README_GUIDE = _read(
    "A readme others can follow",
    "GitHub guide to readme files",
    "https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/"
    "customizing-your-repository/about-readmes",
)


def all_links() -> list[str]:
    """Every page we send students to, each one once."""
    groups = [topic.links for topic in _ALL] + [*EXTRA.values(), *COURSES.values()]
    urls = [link.url for links in groups for link in links]
    return list(dict.fromkeys([*urls, README_GUIDE.url]))
