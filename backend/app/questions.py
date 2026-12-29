"""Interview questions for every skill we know, with what a good answer covers.

Companies see one for a candidate's weakest skill, and students practise with them.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    text: str
    covers: tuple[str, ...]


def _q(text: str, *covers: str) -> Question:
    return Question(text, covers)


QUESTIONS: dict[str, tuple[Question, ...]] = {
    "Python": (
        _q(
            "When would you use a dictionary instead of a list?",
            "Look up by key, not by position",
            "A key lookup stays fast as the data grows",
            "Give an example from your own code",
        ),
        _q(
            "A script works on your computer but fails on another one. What do you check?",
            "The Python version",
            "The installed packages and their versions",
            "Paths and settings that only exist on your computer",
        ),
        _q(
            "What does a generator do that a list does not?",
            "It makes one item at a time",
            "It keeps memory use low for large data",
            "It can only be read through once",
        ),
    ),
    "JavaScript": (
        _q(
            "A page shows an empty list before its data arrives. How would you fix that?",
            "Show that it is loading",
            "Show the list when the data arrives",
            "Say what the user sees when the request fails",
        ),
        _q(
            "What is the difference between == and ===?",
            "=== compares without changing types",
            "== converts types first",
            "Use === unless you have a reason not to",
        ),
        _q(
            "What happens when you call an async function without await?",
            "You get a promise, not the result",
            "The next line runs straight away",
            "An error can be missed if nobody handles it",
        ),
    ),
    "TypeScript": (
        _q(
            "What does TypeScript catch that JavaScript does not?",
            "Wrong types before the code runs",
            "Missing fields and possible null values",
            "It does not check data that arrives while running",
        ),
        _q(
            "When is unknown better than any?",
            "unknown must be checked before use",
            "any turns the checks off",
            "Use unknown for data from outside",
        ),
        _q(
            "How would you type a value that can be loading, ready or failed?",
            "One type for each state",
            "A shared field that tells them apart",
            "The compiler then forces you to handle each one",
        ),
    ),
    "Java": (
        _q(
            "What is the difference between an interface and an abstract class?",
            "A class can use many interfaces",
            "An abstract class can hold shared state",
            "Give a case for each",
        ),
        _q(
            "Why should you override hashCode when you override equals?",
            "Equal objects must have equal hash codes",
            "Hash maps rely on it",
            "Say what breaks without it",
        ),
        _q(
            "How do you handle an error that the caller can recover from?",
            "Throw a clear exception type",
            "Do not swallow it",
            "Close resources safely",
        ),
    ),
    "C#": (
        _q(
            "What does await do in a method?",
            "It waits without blocking the thread",
            "The method continues when the result is ready",
            "Avoid mixing it with .Result",
        ),
        _q(
            "When would you use LINQ, and when a plain loop?",
            "LINQ reads well for filtering and mapping",
            "A loop can be clearer for many steps",
            "Know when the query actually runs",
        ),
        _q(
            "What does the using statement do?",
            "It frees a resource at the end",
            "It works even when an error happens",
            "Give an example, such as a file",
        ),
    ),
    "C++": (
        _q(
            "What is the difference between a pointer and a reference?",
            "A pointer can be null and can change target",
            "A reference must be set at the start",
            "Say when you would choose each",
        ),
        _q(
            "How do you avoid memory leaks in modern C++?",
            "Use smart pointers and containers",
            "Tie each resource to an object's lifetime",
            "Avoid raw new and delete",
        ),
        _q(
            "When would you use a vector, and when a map?",
            "A vector for ordered items by position",
            "A map for finding items by key",
            "Compare the cost of finding an item",
        ),
    ),
    "PHP": (
        _q(
            "How do you stop SQL injection in PHP?",
            "Use prepared statements",
            "Never join user input into a query",
            "Check input as well",
        ),
        _q(
            "What is the difference between include and require?",
            "require stops when the file is missing",
            "include only warns",
            "Say which one you use and why",
        ),
        _q(
            "How does PHP remember a signed-in user between pages?",
            "A session on the server",
            "A cookie holds only the session id",
            "Change the id after sign in",
        ),
    ),
    "Go": (
        _q(
            "What is a goroutine, and how do you wait for several?",
            "A light thread run by Go",
            "Use a wait group or a channel",
            "Avoid leaving one running forever",
        ),
        _q(
            "How does Go handle errors?",
            "Functions return an error value",
            "Check it straight away",
            "Add context when you pass it on",
        ),
        _q(
            "What is the difference between a slice and an array?",
            "An array has a fixed size",
            "A slice points to part of an array",
            "Appending can move the data",
        ),
    ),
    "Kotlin": (
        _q(
            "How does Kotlin help you avoid null errors?",
            "A type says if it can be null",
            "Safe calls and the Elvis operator",
            "Avoid the !! operator",
        ),
        _q(
            "What is a data class for?",
            "Holding data",
            "It gives equals, copy and toString",
            "Give an example",
        ),
        _q(
            "What does a coroutine do for an Android screen?",
            "Runs slow work off the main thread",
            "Keeps the screen responsive",
            "Stops when the screen closes",
        ),
    ),
    "Dart": (
        _q(
            "What is the difference between final and const?",
            "const is known before the program runs",
            "final is set once while it runs",
            "Why const helps Flutter",
        ),
        _q(
            "What does a Future stand for?",
            "A result that arrives later",
            "Use await or then",
            "Handle the error too",
        ),
        _q(
            "How does null safety change the way you write Dart?",
            "A type says if it can be null",
            "Check before you use it",
            "late is a promise you must keep",
        ),
    ),
    "REST APIs": (
        _q(
            "Which status code would you return when a user may not see a record, and why?",
            "401 is for not signed in",
            "403 is for signed in but not allowed",
            "404 can hide that the record exists",
        ),
        _q(
            "A client sends the same payment request twice. How do you avoid paying twice?",
            "Send a unique key with each request",
            "Save the key with the result",
            "Return the first result again",
        ),
        _q(
            "How would you return a list of 50,000 orders?",
            "Return it in pages",
            "Let the client filter and sort",
            "Set a limit on the page size",
        ),
    ),
    "PostgreSQL": (
        _q(
            "A query became slow after the table grew. What do you do first?",
            "Read the plan with EXPLAIN",
            "Look for a missing index",
            "Check that the query only reads what it needs",
        ),
        _q(
            "Two people book the last bed at the same moment. How do you stop a double booking?",
            "Use a transaction",
            "Lock the row, or add a unique rule",
            "Tell the second person clearly",
        ),
        _q(
            "When would you use a left join instead of an inner join?",
            "To keep rows that have no match",
            "Missing values come back as null",
            "Give an example",
        ),
    ),
    "MySQL": (
        _q(
            "What does an index speed up, and what does it cost?",
            "Finding and sorting rows",
            "Slower writes and more space",
            "Choose columns used in filters",
        ),
        _q(
            "What is a foreign key for?",
            "It links two tables",
            "It stops links to rows that do not exist",
            "Say what happens on delete",
        ),
        _q(
            "What does a transaction promise?",
            "All steps happen, or none",
            "Others do not see half of it",
            "Give an example, such as a payment",
        ),
    ),
    "MongoDB": (
        _q(
            "When would you put data inside a document, and when in its own collection?",
            "Inside when it is read together",
            "Separate when it grows without limit",
            "Think about how it is updated",
        ),
        _q(
            "How do you make a slow find faster?",
            "Add an index for the filter",
            "Check it with explain",
            "Return only the fields you need",
        ),
        _q(
            "What do you lose when there is no fixed schema?",
            "Nothing stops wrong data by itself",
            "Add validation rules",
            "Old and new shapes can live together",
        ),
    ),
    "Redis": (
        _q(
            "What would you keep in Redis, and what would you not?",
            "Data that is read often and can be rebuilt",
            "Not the only copy of important data",
            "Set a time after which it expires",
        ),
        _q(
            "A value in the cache is out of date. How do you handle that?",
            "Delete or update it when the data changes",
            "Give it a short life",
            "Accept a small delay where it is safe",
        ),
        _q(
            "How can Redis help you limit how often someone calls an API?",
            "Count calls for each user",
            "Let the counter expire",
            "Return a clear error over the limit",
        ),
    ),
    "Docker": (
        _q(
            "Your container runs on your laptop but fails on the server. What do you check first?",
            "Read the container logs",
            "Compare the environment variables",
            "Check the ports",
        ),
        _q(
            "Why does the order of lines in a Dockerfile matter?",
            "Each line is saved as a layer",
            "A change rebuilds every layer after it",
            "Copy the package list before the code",
        ),
        _q(
            "Where should a database in a container keep its data?",
            "In a volume, not in the container",
            "A new container then keeps the data",
            "Back the volume up",
        ),
    ),
    "Kubernetes": (
        _q(
            "A pod keeps restarting. How do you find out why?",
            "Describe the pod and read its events",
            "Read the logs of the last run",
            "Check memory limits and health checks",
        ),
        _q(
            "What is the difference between a deployment and a service?",
            "A deployment keeps pods running",
            "A service gives them one address",
            "They find each other by labels",
        ),
        _q(
            "How do you release a new version without downtime?",
            "A rolling update",
            "A readiness check",
            "Know how to roll back",
        ),
    ),
    "Git": (
        _q(
            "You and a teammate changed the same lines. How do you solve it?",
            "Read both changes first",
            "Ask when the intent is not clear",
            "Run the tests after the merge",
        ),
        _q(
            "You committed a password by mistake. What do you do?",
            "Change the password first",
            "Removing the commit is not enough",
            "Keep secrets in an ignored file",
        ),
        _q(
            "What makes a commit easy to review?",
            "It does one thing",
            "The message says why",
            "It is small and the tests pass",
        ),
    ),
    "Linux": (
        _q(
            "A server has run out of disk space. How do you find the cause?",
            "See which disk is full with df",
            "Find large folders with du",
            "Look at logs before deleting anything",
        ),
        _q(
            "What does chmod 640 allow?",
            "The owner reads and writes",
            "The group only reads",
            "Everyone else gets nothing",
        ),
        _q(
            "How do you see what is using port 8000?",
            "Use ss or lsof",
            "Find the process id",
            "Know what it is before you stop it",
        ),
    ),
    "React": (
        _q(
            "Why does a list in React need keys?",
            "They tell React which item is which",
            "An index breaks when the order changes",
            "Use an id from the data",
        ),
        _q(
            "When do you need useEffect, and when not?",
            "For things outside React",
            "Not for values you can work out while drawing",
            "Clean up when it ends",
        ),
        _q(
            "Two parts of a page need the same value. Where do you keep it?",
            "In the closest shared parent",
            "Pass it down",
            "Use context only when many parts need it",
        ),
    ),
    "Next.js": (
        _q(
            "What is the difference between a server and a client component?",
            "A server component sends no code to the browser",
            "A client component can use state and clicks",
            "Keep secrets on the server",
        ),
        _q(
            "How do you keep an API key out of the browser?",
            "Read it only on the server",
            "Do not use a public variable name",
            "Call the service from a server action or route",
        ),
        _q(
            "When would you let a page be made once, and when for each visit?",
            "Once when it is the same for everyone",
            "Each visit when it depends on the user",
            "Refresh it after a set time when it changes slowly",
        ),
    ),
    "Node.js": (
        _q(
            "What happens to other users when one request does heavy calculation?",
            "One thread runs the JavaScript",
            "Everyone else waits",
            "Move the work to a worker or a queue",
        ),
        _q(
            "How do you handle an error in an async route?",
            "Catch it in one place",
            "Return a clear status and message",
            "Log the details, not to the user",
        ),
        _q(
            "Where do you keep settings that differ between your laptop and the server?",
            "In environment variables",
            "Not in the code",
            "Stop at the start when one is missing",
        ),
    ),
    "Django": (
        _q(
            "A page makes 200 database queries. How do you find and fix that?",
            "Look at the queries for the page",
            "Use select_related or prefetch_related",
            "Check again after the change",
        ),
        _q(
            "What is a migration, and why do you commit it?",
            "It changes the database step by step",
            "Everyone gets the same tables",
            "Never edit one that already ran",
        ),
        _q(
            "How does Django protect a form from other sites?",
            "A CSRF token in the form",
            "Django checks it on every post",
            "Do not switch it off",
        ),
    ),
    "FastAPI": (
        _q(
            "What does a Pydantic model do for an endpoint?",
            "It checks the data that comes in",
            "Wrong data gets a clear error",
            "It also documents the endpoint",
        ),
        _q(
            "What is a dependency in FastAPI good for?",
            "Sharing work such as sign-in checks",
            "It runs before the endpoint",
            "Tests can replace it",
        ),
        _q(
            "When should an endpoint be async?",
            "When it waits on async libraries",
            "A blocking call inside it stops others",
            "A normal function runs in its own thread",
        ),
    ),
    "Flask": (
        _q(
            "How do you organise a Flask app that has grown to 30 routes?",
            "Split it with blueprints",
            "Create the app in a function",
            "Keep the logic outside the routes",
        ),
        _q(
            "Where does Flask keep session data by default?",
            "In a signed cookie",
            "Users can read it but not change it",
            "Never put secrets in it",
        ),
        _q(
            "How do you test a Flask route?",
            "Use the test client",
            "Check the status and the body",
            "Use a separate database",
        ),
    ),
    "Laravel": (
        _q(
            "What is the N+1 problem in Eloquent, and how do you fix it?",
            "One extra query for each row",
            "Load relations with with()",
            "Check the query count",
        ),
        _q(
            "Where do you put validation in Laravel?",
            "In a form request",
            "Keep the controller short",
            "Return clear messages",
        ),
        _q(
            "When would you use a queue?",
            "For slow work such as email",
            "The user does not have to wait",
            "Handle jobs that fail",
        ),
    ),
    "Flutter": (
        _q(
            "What is the difference between a stateless and a stateful widget?",
            "A stateful one keeps values that change",
            "Use stateless when you can",
            "setState draws it again",
        ),
        _q(
            "A long list scrolls badly. What do you change?",
            "Build items only when they show",
            "Use ListView.builder",
            "Keep heavy work out of build",
        ),
        _q(
            "How do you show data that is still loading?",
            "Show loading, data and error",
            "Use a FutureBuilder or state management",
            "Do not start the request in build",
        ),
    ),
    "Pandas": (
        _q(
            "A column has missing values. What do you do?",
            "Find out why they are missing",
            "Drop or fill them for a reason",
            "Say what you did in the report",
        ),
        _q(
            "How do you find average sales for each city?",
            "Group by city, then take the mean",
            "Check for missing and wrong values",
            "Compare with the median",
        ),
        _q(
            "Your loop over rows is slow. What do you try?",
            "Work on whole columns",
            "Avoid iterrows",
            "Measure before and after",
        ),
    ),
    "TensorFlow": (
        _q(
            "Your model does well in training and badly on new data. What is happening?",
            "It has learned the training data by heart",
            "Use more data or a simpler model",
            "Watch a validation set",
        ),
        _q(
            "Why do you keep a separate test set?",
            "To check on data it has never seen",
            "Do not tune on it",
            "Say how you split the data",
        ),
        _q(
            "The loss does not go down. What do you check?",
            "The learning rate",
            "The data and its labels",
            "Whether it can learn a tiny sample",
        ),
    ),
    "PyTorch": (
        _q(
            "Why do you call zero_grad in a training loop?",
            "Gradients add up otherwise",
            "Call it before each backward step",
            "Say what goes wrong without it",
        ),
        _q(
            "What do model.eval() and no_grad() each do?",
            "eval changes layers such as dropout",
            "no_grad stops tracking and saves memory",
            "Use both when you test",
        ),
        _q(
            "You run out of GPU memory. What do you try?",
            "A smaller batch",
            "Do not keep old graphs alive",
            "Use mixed precision",
        ),
    ),
    "Airflow": (
        _q(
            "A daily task failed two days ago. How do you run it again safely?",
            "Clear that day's run",
            "The task must be safe to repeat",
            "Check the tasks that depend on it",
        ),
        _q(
            "What does it mean that a task can be repeated safely?",
            "Running twice gives the same result",
            "Replace the day's data, do not add to it",
            "Give an example",
        ),
        _q(
            "How do you stop one slow source from delaying everything?",
            "Set a time limit and retries",
            "Let other branches continue",
            "Send an alert",
        ),
    ),
    "Testing": (
        _q(
            "What do you test first in a new feature?",
            "The main path that users take",
            "Then the edges and the errors",
            "What would hurt most if it broke",
        ),
        _q(
            "A test fails only sometimes. What do you do?",
            "Look for time, order or shared data",
            "Make it fail on purpose first",
            "Do not just run it again",
        ),
        _q(
            "When is it right to replace a real service in a test?",
            "When it is slow, costs money or is outside your control",
            "Keep the replacement close to the real one",
            "Test the real one somewhere too",
        ),
    ),
}


def first_question(skill: str) -> Question:
    return QUESTIONS[skill][0]
