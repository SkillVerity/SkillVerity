"""How well a library is used, seen in the code itself.

Naming React in package.json proves nothing. So for each code file we ask two questions:
does this file use the library, and which parts of the library does it use?
"""

import re

_JS = ("JavaScript", "TypeScript")
_PY = ("Python",)


def _imports_js(names: str) -> str:
    """Finds `from "name"`, `import "name"` and `require("name")`."""
    return rf"(?:from|import|require\()\s*['\"](?:{names})(?:/[^'\"]*)?['\"]"


def _imports_py(names: str) -> str:
    """Finds `import name` and `from name.part import ...`."""
    return rf"^[ \t]*(?:from|import)\s+(?:{names})\b"


# For each skill: its languages, how a file shows that it uses the skill, and the parts we look
# for. The path of the file is the first line of the text, so a pattern can look at it too.
_LIBRARIES: dict[str, tuple[tuple[str, ...], str, dict[str, str]]] = {
    "React": (
        _JS,
        _imports_js("react|react-dom") + r"|\A[^\n]*\.[jt]sx\n(?s:.*?)(?:</|/>)",
        {
            "state": r"\buseState\b",
            "effects": r"\buse(?:Layout)?Effect\b",
            "shared state": r"\bcreateContext\b|\buseContext\b|\buseSelector\b|\bzustand\b",
            "reducers": r"\buseReducer\b|\bcreateSlice\b",
            "refs": r"\buseRef\b",
            "saved results": r"\buseMemo\b|\buseCallback\b",
            "own hooks": r"\b(?:function|const)\s+use[A-Z]\w*",
            "forms": r"\bonSubmit=|\buseActionState\b|\buseForm\b",
            "lists": r"\bkey=\{",
            "lazy loading": r"<Suspense\b|\blazy\(",
        },
    ),
    "Next.js": (
        _JS,
        _imports_js("next") + r"|\A[^\n]*\b(?:page|layout|route)\.[jt]sx?\n",
        {
            "pages": r"\A[^\n]*\bpage\.[jt]sx?\n|\A(?:[^\n]*/)?pages/",
            "layouts": r"\A[^\n]*\blayout\.[jt]sx?\n",
            "API routes": r"\A[^\n]*(?:\broute\.[jt]s|/api/[^\n]*)\n",
            "pages with a parameter": r"\A[^\n]*\[[^\n]+\]",
            "server actions": r"^[ \t]*['\"]use server['\"]",
            "navigation": r"['\"]next/(?:link|navigation|router)['\"]",
            "images and fonts": r"['\"]next/(?:image|font)",
            "page details for search": r"\bexport\s+(?:const\s+metadata|async function generate)\b",
            "loading and errors": r"\A[^\n]*\b(?:loading|error|not-found)\.[jt]sx?\n",
        },
    ),
    "Node.js": (
        _JS,
        _imports_js(r"express|@nestjs/[\w-]+|fastify|koa|node:\w+"),
        {
            "routes": r"\.(?:get|post|put|patch|delete)\(\s*['\"`]/|@(?:Get|Post|Put|Delete)\(",
            "routers": r"\bRouter\(\)|@Controller\(|@Module\(",
            "steps before a route": r"\b(?:app|router|server)\.use\(|\bnext\(\)|@UseGuards\(",
            "errors": r"\berr(?:or)?\s*,\s*req\b|\bnext\(err|\bHttpException\b",
            "sign-in": r"\bjsonwebtoken\b|\bpassport\b|\bbcrypt",
            "checking input": r"\bexpress-validator\b|\bclass-validator\b|\bjoi\b|['\"]zod['\"]",
            "files": r"['\"](?:node:)?fs(?:/promises)?['\"]|\bmulter\b",
            "live connections": r"\bsocket\.io\b|['\"]ws['\"]",
        },
    ),
    "Django": (
        _PY,
        _imports_py("django|rest_framework"),
        {
            "models": r"\bmodels\.Model\b",
            "views": r"\bdef\s+\w+\(request\b|\b\w*View(?:Set)?\)",
            "addresses": r"\burlpatterns\b",
            "queries": r"\.objects\.",
            "forms": r"\bforms\.(?:Model)?Form\b",
            "API serializers": r"\bserializers\.\w*Serializer\b",
            "admin": r"\badmin\.(?:site\.)?register\b|\badmin\.ModelAdmin\b",
            "sign-in": r"\blogin_required\b|\bLoginRequiredMixin\b|\bIsAuthenticated\b",
            "signals": r"@receiver\(",
        },
    ),
    "FastAPI": (
        _PY,
        _imports_py("fastapi"),
        {
            "endpoints": r"^[ \t]*@\w+\.(?:get|post|put|patch|delete)\(",
            "routers": r"\bAPIRouter\(",
            "dependencies": r"\bDepends\(",
            "checked input": r"\bBaseModel\b|\bresponse_model\b|\b(?:Query|Body|Path)\(",
            "errors": r"\bHTTPException\b|\bexception_handler\(",
            "sign-in": r"\bOAuth2\w+\b|\bHTTPBearer\b|\bSecurity\(",
            "background work": r"\bBackgroundTasks\b|\blifespan\b",
            "middleware": r"\badd_middleware\(|\.middleware\(",
            "files or live data": r"\bUploadFile\b|\bWebSocket\b|\bStreamingResponse\b",
        },
    ),
    "Flask": (
        _PY,
        _imports_py(r"flask\w*"),
        {
            "routes": r"^[ \t]*@\w+\.(?:route|get|post|put|delete)\(",
            "blueprints": r"\bBlueprint\(",
            "templates": r"\brender_template\(",
            "JSON answers": r"\bjsonify\(",
            "errors": r"\berrorhandler\(|\babort\(",
            "sign-in": r"\blogin_required\b|\bLoginManager\b|\bjwt_required\b",
            "a database": r"\bSQLAlchemy\(|\bdb\.session\b",
            "sessions": r"\bsession\[",
        },
    ),
    "Laravel": (
        ("PHP",),
        r"^use\s+(?:Illuminate|App)\\",
        {
            "models": r"\bextends\s+(?:Model|Authenticatable)\b",
            "controllers": r"\bextends\s+(?:Base)?Controller\b",
            "routes": r"\bRoute::",
            "relations": r"->(?:hasMany|hasOne|belongsTo|belongsToMany)\(",
            "checking input": r"->validate\(|\bextends\s+FormRequest\b",
            "queries": r"::(?:where|find|with|query|create)\(",
            "sign-in": r"\bAuth::|\bmiddleware\(\s*['\"\[]+auth",
            "background work": r"\bimplements\s+ShouldQueue\b",
        },
    ),
    "Flutter": (
        ("Dart",),
        r"^import\s+['\"]package:flutter/",
        {
            "screens": r"\bextends\s+StatelessWidget\b",
            "state": r"\bextends\s+StatefulWidget\b|\bsetState\(",
            "navigation": r"\bNavigator\b|\bGoRouter\b",
            "shared state": r"\bChangeNotifier\b|\bBloc\b|\bCubit\b|\bRiverpod\b|\bProvider\b",
            "forms": r"\bTextFormField\(|\bGlobalKey<FormState>",
            "lists": r"\bListView\b|\bGridView\b",
            "waiting for data": r"\bFutureBuilder\b|\bStreamBuilder\b",
            "animation": r"\bAnimationController\b|\bAnimated\w+\(",
            "own drawing": r"\bextends\s+CustomPainter\b",
        },
    ),
    "Pandas": (
        _PY,
        _imports_py("pandas"),
        {
            "reading data": r"\bread_(?:csv|excel|json|sql|parquet)\w*\(",
            "groups": r"\.groupby\(",
            "joining tables": r"\.merge\(|\bpd\.concat\(|\.join\(\s*\w+\s*,\s*on=",
            "cleaning": r"\.(?:fillna|dropna|drop_duplicates|isnull|isna)\(",
            "dates": r"\bto_datetime\(|\.resample\(|\.dt\.",
            "reshaping": r"\.(?:pivot|pivot_table|melt|stack|unstack)\(|\bcrosstab\(",
            "own functions": r"\.apply\(|\.transform\(",
            "choosing rows": r"\.i?loc\[|\.query\(",
            "saving data": r"\.to_(?:csv|excel|json|sql|parquet)\(",
        },
    ),
    "TensorFlow": (
        _PY,
        _imports_py("tensorflow|keras"),
        {
            "models": r"\bSequential\(|\bModel\(",
            "layers": r"\blayers\.\w+\(|\b(?:Dense|Conv2D|LSTM|Dropout)\(",
            "training": r"\.fit\(",
            "testing a model": r"\.evaluate\(|\.predict\(",
            "prepared data": r"\btf\.data\b|\bImageDataGenerator\b|_from_directory\(",
            "early stopping": r"\bEarlyStopping\b|\bModelCheckpoint\b|\bcallbacks\s*=",
            "own training": r"\bGradientTape\b",
            "saving a model": r"\.save\(|\bload_model\(|\bTFLiteConverter\b",
            "ready-made models": r"\bapplications\.\w+|\bhub\.",
        },
    ),
    "PyTorch": (
        _PY,
        _imports_py("torch|torchvision"),
        {
            "models": r"\bnn\.Module\b",
            "layers": r"\bnn\.(?:Linear|Conv\dd|LSTM|Embedding|Transformer)\w*\(",
            "training": r"\.backward\(",
            "optimizers": r"\boptim\.\w+\(",
            "prepared data": r"\bDataLoader\(|\(Dataset\)",
            "testing a model": r"\bno_grad\(|\binference_mode\(|\.eval\(\)",
            "graphics cards": r"\.cuda\(|\.to\(\s*(?:self\.)?device",
            "saving a model": r"\btorch\.(?:save|load)\(",
        },
    ),
    "Airflow": (
        _PY,
        _imports_py("airflow"),
        {
            "workflows": r"\bDAG\(|@dag\b",
            "tasks": r"\b\w+Operator\(|@task\b",
            "order of tasks": r"\w\s*>>\s*[\w\[]",
            "schedules": r"\bschedule(?:_interval)?\s*=",
            "waiting for something": r"\b\w+Sensor\(",
            "sharing results": r"\bxcom_(?:push|pull)\b",
            "connections": r"\b\w+Hook\(",
            "trying again": r"\bretries['\"]?\s*[:=]",
        },
    ),
    "Redis": (
        (*_PY, *_JS),
        _imports_py("redis|django_redis") + "|" + _imports_js(r"redis|ioredis|@upstash/redis"),
        {
            "saving values": r"\.set(?:ex|nx|Ex)?\(",
            "reading values": r"\.get\(",
            "an end time": r"\.expire\(|\.setex\(|\bex\s*=|\bEX\b|\bttl\b",
            "hashes": r"\.h(?:set|get|getall|Set|Get|GetAll)\(",
            "lists and queues": r"\.[lrb]+(?:push|pop|Push|Pop)\(",
            "messages": r"\.(?:publish|subscribe|pubsub)\(",
            "counting": r"\.incr(?:by|By)?\(",
            "several steps at once": r"\.(?:pipeline|multi)\(",
        },
    ),
    "MongoDB": (
        (*_PY, *_JS),
        _imports_py("pymongo|motor|mongoengine|beanie") + "|" + _imports_js("mongoose|mongodb"),
        {
            "a schema": r"\bnew\s+(?:mongoose\.)?Schema\(|\(Document\)",
            "reading": r"\.find(?:One|ById|_one)?\(",
            "adding": r"\.(?:insert_?(?:one|many)|insertOne|insertMany|create|save)\(",
            "changing": r"\.(?:update_?(?:one|many)|updateOne|updateMany|findByIdAndUpdate)\(",
            "deleting": r"\.(?:delete_?(?:one|many)|deleteOne|deleteMany|findByIdAndDelete)\(",
            "reports": r"\.aggregate\(",
            "linked data": r"\.populate\(|\$lookup",
            "indexes": r"\.(?:create_index|createIndex|index)\(",
        },
    ),
    "MySQL": (
        (*_PY, *_JS, "PHP", "Java"),
        _imports_py(r"pymysql|MySQLdb|mysql")
        + "|"
        + _imports_js("mysql|mysql2")
        + r"|\bmysqli?_connect\(|\bnew\s+mysqli\b|mysql:host=|\bmysql(?:\+\w+)?://|jdbc:mysql:"
        + r"|django\.db\.backends\.mysql",
        {
            "reading": r"\bSELECT\b[^;]{1,300}?\bFROM\b",
            "adding": r"\bINSERT\s+INTO\b",
            "changing": r"\bUPDATE\s+\w+\s+SET\b",
            "deleting": r"\bDELETE\s+FROM\b",
            "joining tables": r"\bJOIN\s+\w+",
            "tables": r"\bCREATE\s+TABLE\b",
            "several steps at once": r"\bcommit\(|\bbeginTransaction\b",
            "safe input": r"\.prepare\(|execute\([^)]{1,300}%s",
        },
    ),
}

LIBRARIES_WITH_USE = set(_LIBRARIES)
# Other libraries use the same kinds of files, so the project must list these two as well.
MUST_BE_LISTED = {"React", "Next.js"}

_COMPILED = {
    skill: (
        languages,
        re.compile(used, re.MULTILINE),
        {part: re.compile(pattern, re.MULTILINE) for part, pattern in parts.items()},
    )
    for skill, (languages, used, parts) in _LIBRARIES.items()
}


def find_use(path: str, language: str, text: str) -> dict[str, list[str]]:
    """The libraries that one code file uses, and which parts of each.

    Example: {"React": ["state", "forms"]}
    """
    text = f"{path}\n{text}"
    found = {}
    for skill, (languages, used, parts) in _COMPILED.items():
        if language in languages and used.search(text):
            found[skill] = [part for part, pattern in parts.items() if pattern.search(text)]
    return found
