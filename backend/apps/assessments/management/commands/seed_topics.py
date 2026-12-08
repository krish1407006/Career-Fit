"""Bring every quiz topic up to a 30-question, medium-difficulty CSE bank.

Idempotent: only adds questions whose text is not already in the quiz, and never
grows a quiz past ``TARGET``. It creates the three new topics directly and tops
up any of the other seeded quizzes that already exist.

Run:
    python manage.py seed_topics

If the documented demo quizzes are missing the command runs ``seed_demo`` first.
"""

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand

from apps.assessments.management.commands import (
    seed_advanced_prep,
    seed_interview_prep,
)
from apps.assessments.models import Question, Quiz
from apps.jobs.management.commands import seed_demo

TARGET = 30

# Quizzes this command can create from scratch (metadata only; questions live in
# TOP_UP below).
NEW_QUIZZES = {
    "Operating Systems": {
        "category": "operating_systems",
        "difficulty": "medium",
        "description": "Processes, scheduling, memory, deadlocks, paging and file systems.",
        "duration_minutes": 30,
    },
    "Computer Networks": {
        "category": "computer_networks",
        "difficulty": "medium",
        "description": "OSI/TCP-IP layers, protocols, addressing, routing and security.",
        "duration_minutes": 30,
    },
    "Data Structures": {
        "category": "data_structures",
        "difficulty": "medium",
        "description": "Arrays, linked lists, stacks, queues, trees, heaps, hashing and graphs.",
        "duration_minutes": 30,
    },
}

# Questions added to reach TARGET. For quizzes created by this command the list
# is the full 30; for quizzes created by the other seeders the list is the
# remainder needed to reach 30.
TOP_UP = {
    "Python Fundamentals": [
        {"text": "What is the value of 3 // 2 in Python?", "options": ["1.5", "1", "0.5", "2"], "correct_index": 1, "topic": "Operators", "difficulty": "medium", "explanation": "// is floor division, so 3 // 2 is 1."},
        {"text": "Which of these Python types is mutable?", "options": ["list", "tuple", "str", "frozenset"], "correct_index": 0, "topic": "Data types", "difficulty": "medium", "explanation": "Lists can be changed after creation; the others are immutable."},
        {"text": "What does len('hello'[1:4]) return?", "options": ["3", "4", "2", "5"], "correct_index": 0, "topic": "Slicing", "difficulty": "medium", "explanation": "The slice is 'ell', which has length 3."},
        {"text": "Which list method removes and returns the last item?", "options": ["pop()", "remove()", "discard()", "clear()"], "correct_index": 0, "topic": "Lists", "difficulty": "medium", "explanation": "list.pop() with no argument removes the last element."},
        {"text": "What is the result of bool([])?", "options": ["True", "False", "Error", "None"], "correct_index": 1, "topic": "Truthiness", "difficulty": "medium", "explanation": "An empty list is falsy."},
        {"text": "Which construct handles exceptions in Python?", "options": ["try/except", "if/else", "switch", "do/while"], "correct_index": 0, "topic": "Exceptions", "difficulty": "medium", "explanation": "try/except captures and handles raised exceptions."},
        {"text": "What does [x*x for x in range(3)] produce?", "options": ["[0, 1, 4]", "[1, 4, 9]", "[0, 1, 2]", "[1, 2, 3]"], "correct_index": 0, "topic": "Comprehensions", "difficulty": "medium", "explanation": "Squares of 0, 1 and 2 are 0, 1 and 4."},
        {"text": "Which keyword turns a function into a generator?", "options": ["yield", "return", "emit", "gen"], "correct_index": 0, "topic": "Generators", "difficulty": "medium", "explanation": "A function containing yield returns a generator."},
        {"text": "What is the type of (1,) in Python?", "options": ["int", "tuple", "list", "set"], "correct_index": 1, "topic": "Data types", "difficulty": "medium", "explanation": "The trailing comma makes it a one-element tuple."},
        {"text": "Which dict method returns key-value pairs?", "options": ["items()", "keys()", "values()", "pairs()"], "correct_index": 0, "topic": "Dictionaries", "difficulty": "medium", "explanation": "dict.items() yields (key, value) tuples."},
        {"text": "What does **kwargs collect in a function signature?", "options": ["Positional arguments", "Keyword arguments into a dict", "Both positional and keyword arguments", "Nothing"], "correct_index": 1, "topic": "Functions", "difficulty": "medium", "explanation": "**kwargs gathers extra keyword arguments as a dictionary."},
        {"text": "Which decorator defines a method that does not receive self?", "options": ["@classmethod", "@staticmethod", "@property", "@abstractmethod"], "correct_index": 1, "topic": "OOP", "difficulty": "medium", "explanation": "@staticmethod defines a method with no implicit first argument."},
        {"text": "What does sorted({3, 1, 2}) return?", "options": ["[1, 2, 3]", "{1, 2, 3}", "[3, 2, 1]", "Error"], "correct_index": 0, "topic": "Collections", "difficulty": "medium", "explanation": "sorted() always returns a list in ascending order."},
        {"text": "Which statement about tuples is true?", "options": ["They are mutable", "They can be dict keys if all elements are hashable", "They cannot be nested", "They support append()"], "correct_index": 1, "topic": "Data types", "difficulty": "medium", "explanation": "Hashable tuples can be used as dictionary keys."},
        {"text": "What does enumerate(['a', 'b']) yield?", "options": ["Only the values", "Index-value pairs", "Only the indexes", "Reversed values"], "correct_index": 1, "topic": "Iteration", "difficulty": "medium", "explanation": "enumerate yields (index, value) tuples."},
        {"text": "Which creates a shallow copy of a list named a?", "options": ["a[:]", "a.copy()", "list(a)", "All of the above"], "correct_index": 3, "topic": "Lists", "difficulty": "medium", "explanation": "All three produce a shallow copy."},
        {"text": "What is the purpose of __init__ in a class?", "options": ["Destructor", "Initializer called on object creation", "String representation", "Comparison operator"], "correct_index": 1, "topic": "OOP", "difficulty": "medium", "explanation": "__init__ initializes a new instance."},
        {"text": "Which exception is raised by int('abc')?", "options": ["ValueError", "TypeError", "KeyError", "IndexError"], "correct_index": 0, "topic": "Exceptions", "difficulty": "medium", "explanation": "A string that cannot be parsed raises ValueError."},
        {"text": "What does the 'is' operator compare?", "options": ["Values", "Object identity", "Types", "Hash values"], "correct_index": 1, "topic": "Operators", "difficulty": "medium", "explanation": "'is' checks whether two names refer to the same object."},
        {"text": "Which module provides defaultdict?", "options": ["collections", "itertools", "functools", "os"], "correct_index": 0, "topic": "Modules", "difficulty": "medium", "explanation": "defaultdict lives in the collections module."},
        {"text": "What does 'a,b,c'.split(',') return?", "options": ["['a', 'b', 'c']", "'abc'", "('a', 'b', 'c')", "['a,b,c']"], "correct_index": 0, "topic": "Strings", "difficulty": "medium", "explanation": "split() returns a list of substrings."},
        {"text": "Which statement about the GIL is correct?", "options": ["It allows multi-core parallelism for CPU-bound threads", "Only one thread executes Python bytecode at a time", "It applies only to I/O-bound code", "It was removed in Python 3"], "correct_index": 1, "topic": "Concurrency", "difficulty": "medium", "explanation": "The GIL serializes bytecode execution across threads."},
        {"text": "What does using 'with open(...) as f' guarantee?", "options": ["The file is never closed", "Automatic closing via the context manager", "Faster reads", "Binary mode"], "correct_index": 1, "topic": "File I/O", "difficulty": "medium", "explanation": "The context manager closes the file on exit."},
        {"text": "Which method adds a single element to the end of a list?", "options": ["append()", "insert()", "extend()", "push()"], "correct_index": 0, "topic": "Lists", "difficulty": "medium", "explanation": "append() adds one element; extend() adds many."},
        {"text": "What is the result of bool('False')?", "options": ["False", "True", "Error", "None"], "correct_index": 1, "topic": "Truthiness", "difficulty": "medium", "explanation": "Any non-empty string is truthy."},
    ],
    "JavaScript Essentials": [
        {"text": "Which declaration is function-scoped rather than block-scoped?", "options": ["var", "let", "const", "static"], "correct_index": 0, "topic": "Scope", "difficulty": "medium", "explanation": "var is function-scoped; let and const are block-scoped."},
        {"text": "What is the result of 0.1 + 0.2 === 0.3?", "options": ["true", "false", "NaN", "Error"], "correct_index": 1, "topic": "Numbers", "difficulty": "medium", "explanation": "Floating point rounding makes the sum slightly off from 0.3."},
        {"text": "Which operator compares both value and type?", "options": ["==", "===", "=", "=>"], "correct_index": 1, "topic": "Operators", "difficulty": "medium", "explanation": "=== is strict equality."},
        {"text": "What does a closure give a function access to?", "options": ["Only global variables", "Variables of its enclosing scope after it returns", "Class fields only", "Nothing"], "correct_index": 1, "topic": "Closures", "difficulty": "medium", "explanation": "Closures retain access to their lexical scope."},
        {"text": "When called as obj.method(), what does 'this' refer to?", "options": ["The global object", "obj", "undefined", "window"], "correct_index": 1, "topic": "this", "difficulty": "medium", "explanation": "In a method call, this is the calling object."},
        {"text": "How do arrow functions differ from regular functions?", "options": ["They have their own this", "They inherit this from the enclosing scope", "They are always faster", "They are hoisted differently"], "correct_index": 1, "topic": "Functions", "difficulty": "medium", "explanation": "Arrow functions do not bind their own this."},
        {"text": "What does Array.prototype.map return?", "options": ["The mutated original array", "A new array of the same length", "A single value", "A boolean"], "correct_index": 1, "topic": "Arrays", "difficulty": "medium", "explanation": "map builds a new array from the callback results."},
        {"text": "Which method reduces an array to a single value?", "options": ["map", "filter", "reduce", "forEach"], "correct_index": 2, "topic": "Arrays", "difficulty": "medium", "explanation": "reduce folds the array into one accumulated value."},
        {"text": "What is typeof null?", "options": ["null", "object", "undefined", "boolean"], "correct_index": 1, "topic": "Types", "difficulty": "medium", "explanation": "A long-standing quirk: typeof null is object."},
        {"text": "Which of these is falsy?", "options": ["The string '0'", "The number 0", "An empty array", "An empty object"], "correct_index": 1, "topic": "Truthiness", "difficulty": "medium", "explanation": "The number 0 is falsy; empty arrays and objects are truthy."},
        {"text": "What does Promise.all resolve with?", "options": ["The first settled value", "An array of all results", "An error only", "Nothing"], "correct_index": 1, "topic": "Promises", "difficulty": "medium", "explanation": "It resolves with an array of all fulfilled values."},
        {"text": "What does an async function always return?", "options": ["A promise", "A plain value", "undefined", "A callback"], "correct_index": 0, "topic": "Async", "difficulty": "medium", "explanation": "async functions always return a promise."},
        {"text": "What does await do inside an async function?", "options": ["Pauses the function until the promise settles", "Blocks the whole thread", "Creates a promise", "Throws an error"], "correct_index": 0, "topic": "Async", "difficulty": "medium", "explanation": "await suspends the async function until the promise resolves."},
        {"text": "Which method handles a rejected promise?", "options": ["then", "catch", "finally", "done"], "correct_index": 1, "topic": "Promises", "difficulty": "medium", "explanation": "catch() registers the rejection handler."},
        {"text": "What is the result of 1 + '1'?", "options": ["The number 2", "The string 11", "NaN", "A TypeError"], "correct_index": 1, "topic": "Coercion", "difficulty": "medium", "explanation": "The number is coerced to a string and concatenated."},
        {"text": "Which array method removes the first element?", "options": ["shift()", "unshift()", "pop()", "slice()"], "correct_index": 0, "topic": "Arrays", "difficulty": "medium", "explanation": "shift() removes and returns the first element."},
        {"text": "Which syntax creates a shallow copy of an object?", "options": ["{...obj}", "...obj", "obj.copy()", "Object.clonify(obj)"], "correct_index": 0, "topic": "Objects", "difficulty": "medium", "explanation": "Object spread {...obj} copies own enumerable properties."},
        {"text": "What does const {a} = obj do?", "options": ["Binds a to obj.a", "Deletes obj.a", "Creates a new object", "Throws an error"], "correct_index": 0, "topic": "Destructuring", "difficulty": "medium", "explanation": "Destructuring extracts obj.a into a local variable."},
        {"text": "What is the event loop responsible for?", "options": ["Compiling the code", "Running async callbacks when the call stack is empty", "Garbage collection", "Rendering only"], "correct_index": 1, "topic": "Event loop", "difficulty": "medium", "explanation": "It schedules queued callbacks once the stack clears."},
        {"text": "Which of these is NOT a primitive type?", "options": ["number", "string", "object", "boolean"], "correct_index": 2, "topic": "Types", "difficulty": "medium", "explanation": "object is a reference type, not a primitive."},
        {"text": "What does Array.isArray([]) return?", "options": ["true", "false", "array", "Error"], "correct_index": 0, "topic": "Arrays", "difficulty": "medium", "explanation": "Array.isArray reliably checks for arrays."},
        {"text": "Which keyword declares a block-scoped constant?", "options": ["var", "let", "const", "static"], "correct_index": 2, "topic": "Scope", "difficulty": "medium", "explanation": "const declares a block-scoped, non-reassignable binding."},
        {"text": "What is hoisting?", "options": ["Moving declarations to the top of their scope", "Caching results", "Minifying code", "Deferring scripts"], "correct_index": 0, "topic": "Scope", "difficulty": "medium", "explanation": "Declarations are processed before code runs."},
        {"text": "What does JSON.stringify({a: 1}) produce?", "options": ["{a: 1}", "{\"a\":1}", "a=1", "Error"], "correct_index": 1, "topic": "JSON", "difficulty": "medium", "explanation": "It returns a JSON-formatted string."},
        {"text": "Which method returns the first element matching a predicate?", "options": ["find()", "filter()", "indexOf() only", "map()"], "correct_index": 0, "topic": "Arrays", "difficulty": "medium", "explanation": "find() returns the first matching element."},
        {"text": "What does setTimeout(fn, 0) guarantee?", "options": ["The callback runs immediately", "The callback runs after the current stack clears", "It runs before all other code", "It never runs"], "correct_index": 1, "topic": "Event loop", "difficulty": "medium", "explanation": "It is queued and runs after the current synchronous code."},
        {"text": "Which syntax imports an ES module?", "options": ["require()", "import", "include", "using"], "correct_index": 1, "topic": "Modules", "difficulty": "medium", "explanation": "ES modules use the import statement."},
    ],
    "Django + REST": [
        {"text": "Which ORM call returns a lazy QuerySet without hitting the database?", "options": ["get()", "filter()", "count()", "exists()"], "correct_index": 1, "topic": "ORM", "difficulty": "medium", "explanation": "filter() builds a QuerySet that is only evaluated when used."},
        {"text": "What does select_related do?", "options": ["Joins a foreign key in a single query", "Prefetches many-to-many", "Caches results", "Deletes rows"], "correct_index": 0, "topic": "ORM", "difficulty": "medium", "explanation": "select_related performs a SQL join for forward foreign keys."},
        {"text": "Which is used to prefetch a many-to-many relation efficiently?", "options": ["select_related", "prefetch_related", "annotate", "aggregate"], "correct_index": 1, "topic": "ORM", "difficulty": "medium", "explanation": "prefetch_related issues a separate query for the related set."},
        {"text": "What does makemigrations do?", "options": ["Applies migrations", "Creates migration files", "Rolls back migrations", "Seeds data"], "correct_index": 1, "topic": "Migrations", "difficulty": "medium", "explanation": "makemigrations writes migration files; migrate applies them."},
        {"text": "Which DRF class provides full CRUD via a router?", "options": ["APIView", "ModelViewSet", "GenericAPIView", "Serializer"], "correct_index": 1, "topic": "DRF", "difficulty": "medium", "explanation": "ModelViewSet bundles all CRUD actions."},
        {"text": "What is a serializer's primary role?", "options": ["Convert querysets to native types and validate input", "Render templates", "Route URLs", "Manage the database"], "correct_index": 0, "topic": "DRF", "difficulty": "medium", "explanation": "Serializers translate between Python objects and JSON and validate data."},
        {"text": "Which HTTP status code means Created?", "options": ["200", "201", "204", "400"], "correct_index": 1, "topic": "HTTP", "difficulty": "medium", "explanation": "201 Created is returned after a successful create."},
        {"text": "Which DRF permission class requires authentication?", "options": ["AllowAny", "IsAuthenticated", "IsAdminUser", "ReadOnly"], "correct_index": 1, "topic": "Permissions", "difficulty": "medium", "explanation": "IsAuthenticated allows only logged-in users."},
        {"text": "What does get_object_or_404 do?", "options": ["Returns None when missing", "Raises Http404 when the object is missing", "Creates the object", "Deletes the object"], "correct_index": 1, "topic": "Views", "difficulty": "medium", "explanation": "It raises Http404 instead of returning None."},
        {"text": "Which setting lists the enabled applications?", "options": ["MIDDLEWARE", "INSTALLED_APPS", "DATABASES", "TEMPLATES"], "correct_index": 1, "topic": "Settings", "difficulty": "medium", "explanation": "INSTALLED_APPS registers Django apps."},
        {"text": "Which setting stores the location of user uploads?", "options": ["STATIC_ROOT", "MEDIA_ROOT", "TEMPLATES", "LOGGING"], "correct_index": 1, "topic": "Settings", "difficulty": "medium", "explanation": "MEDIA_ROOT is where uploaded files are stored."},
        {"text": "Which expression makes a queryset run immediately?", "options": ["Assigning it to a variable", "list(queryset)", "Calling .filter() on it", "Declaring it in a function"], "correct_index": 1, "topic": "ORM", "difficulty": "medium", "explanation": "Iterating or list() forces evaluation."},
        {"text": "What does an F() expression allow?", "options": ["Atomic field updates referencing other fields", "String formatting", "Date filtering", "Query caching"], "correct_index": 0, "topic": "ORM", "difficulty": "medium", "explanation": "F() references a field in the database for atomic updates."},
        {"text": "Which is used to compute a value per object?", "options": ["annotate()", "filter()", "exclude()", "order_by()"], "correct_index": 0, "topic": "ORM", "difficulty": "medium", "explanation": "annotate() adds computed fields to each object."},
        {"text": "What does the @api_view decorator do?", "options": ["Turns a function into a DRF view", "Creates a model", "Hides a URL", "Adds a database"], "correct_index": 0, "topic": "DRF", "difficulty": "medium", "explanation": "It adapts a function-based view to DRF requests."},
        {"text": "Why does Django include CSRF protection?", "options": ["To stop cross-site request forgery on state-changing requests", "To prevent SQL injection", "To compress responses", "To cache pages"], "correct_index": 0, "topic": "Security", "difficulty": "medium", "explanation": "CSRF tokens ensure requests originate from your site."},
        {"text": "Which command gathers static files for production?", "options": ["collectstatic", "migrate", "runserver", "makemigrations"], "correct_index": 0, "topic": "Static files", "difficulty": "medium", "explanation": "collectstatic copies static assets to STATIC_ROOT."},
        {"text": "What does on_delete=models.CASCADE do?", "options": ["Forbids deletion", "Deletes related rows when the parent is deleted", "Sets the column to NULL", "Ignores the relation"], "correct_index": 1, "topic": "Models", "difficulty": "medium", "explanation": "CASCADE removes dependent rows."},
        {"text": "How do you filter for rows where a field is NULL?", "options": ["field=None", "field__isnull=True", "field__null=True", "isnull(field)"], "correct_index": 1, "topic": "ORM", "difficulty": "medium", "explanation": "The isnull lookup filters NULL values."},
        {"text": "Which is valid DRF router registration?", "options": ["router.register('x', XViewSet)", "router.add('x', X)", "urlpatterns += X", "register(x)"], "correct_index": 0, "topic": "DRF", "difficulty": "medium", "explanation": "Routers register viewsets with register(prefix, viewset)."},
        {"text": "What is transaction.atomic used for?", "options": ["Wrapping DB operations in a transaction", "Atomic counters", "Caching", "Async execution"], "correct_index": 0, "topic": "Transactions", "difficulty": "medium", "explanation": "It makes a block succeed or roll back as a unit."},
        {"text": "Which file maps URL patterns to views?", "options": ["urls.py", "views.py", "models.py", "settings.py"], "correct_index": 0, "topic": "URLs", "difficulty": "medium", "explanation": "urls.py defines URL-to-view mappings."},
        {"text": "What does a model's __str__ control?", "options": ["Its display in admin and the shell", "Its API key", "Its database column type", "Its URL"], "correct_index": 0, "topic": "Models", "difficulty": "medium", "explanation": "__str__ is the human-readable representation."},
        {"text": "Which lookup filters rows whose value is in a list?", "options": ["field__in=[...]", "field__has=[...]", "field__list=[...]", "field__any=[...]"], "correct_index": 0, "topic": "ORM", "difficulty": "medium", "explanation": "The __in lookup matches any value in the list."},
        {"text": "Which class-based view renders a list of objects read-only?", "options": ["ListAPIView", "CreateAPIView", "DestroyAPIView", "UpdateAPIView"], "correct_index": 0, "topic": "DRF", "difficulty": "medium", "explanation": "ListAPIView provides read-only listing."},
        {"text": "Which file holds settings such as secret keys and debug flags?", "options": ["settings.py", "urls.py", "manage.py", "wsgi.py"], "correct_index": 0, "topic": "Settings", "difficulty": "medium", "explanation": "settings.py configures the Django project."},
        {"text": "What does the migrate command do?", "options": ["Applies pending migrations", "Creates migration files", "Runs the development server", "Collects static files"], "correct_index": 0, "topic": "Migrations", "difficulty": "medium", "explanation": "migrate applies migrations to the database."},
    ],
    "SQL Query Basics": [
        {"text": "Which clause sorts the result set?", "options": ["ORDER BY", "GROUP BY", "WHERE", "HAVING"], "correct_index": 0, "topic": "Sorting", "difficulty": "medium", "explanation": "ORDER BY sorts rows."},
        {"text": "Which aggregate counts only non-NULL values?", "options": ["COUNT(*)", "COUNT(column)", "SUM", "AVG"], "correct_index": 1, "topic": "Aggregates", "difficulty": "medium", "explanation": "COUNT(column) ignores NULLs; COUNT(*) counts rows."},
        {"text": "Which JOIN returns only matching rows?", "options": ["INNER JOIN", "LEFT JOIN", "RIGHT JOIN", "FULL JOIN"], "correct_index": 0, "topic": "Joins", "difficulty": "medium", "explanation": "INNER JOIN keeps only rows that match in both tables."},
        {"text": "Which JOIN returns all rows from both tables?", "options": ["FULL OUTER JOIN", "INNER JOIN", "LEFT JOIN", "CROSS JOIN"], "correct_index": 0, "topic": "Joins", "difficulty": "medium", "explanation": "FULL OUTER JOIN keeps unmatched rows from both sides."},
        {"text": "Which operator matches a string pattern?", "options": ["LIKE", "=", "IN", "BETWEEN"], "correct_index": 0, "topic": "Filtering", "difficulty": "medium", "explanation": "LIKE matches patterns with % and _ wildcards."},
        {"text": "What does BETWEEN 10 AND 20 include?", "options": ["10 and 20 inclusive", "Exclusive of both", "Only 10", "Only 20"], "correct_index": 0, "topic": "Filtering", "difficulty": "medium", "explanation": "BETWEEN is inclusive of both bounds."},
        {"text": "Which keyword limits returned rows in PostgreSQL?", "options": ["TOP", "LIMIT", "ROWNUM", "FETCH"], "correct_index": 1, "topic": "Pagination", "difficulty": "medium", "explanation": "PostgreSQL uses LIMIT."},
        {"text": "Which is the correct logical order of SQL clauses?", "options": ["SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY", "FROM, SELECT, WHERE, ORDER BY, GROUP BY, HAVING", "WHERE, SELECT, FROM, GROUP BY, HAVING, ORDER BY", "SELECT, WHERE, FROM, HAVING, GROUP BY, ORDER BY"], "correct_index": 0, "topic": "Syntax", "difficulty": "medium", "explanation": "This is the standard logical processing order."},
        {"text": "Which keeps duplicate rows in a UNION result?", "options": ["UNION", "UNION ALL", "INTERSECT", "EXCEPT"], "correct_index": 1, "topic": "Set ops", "difficulty": "medium", "explanation": "UNION ALL does not remove duplicates."},
        {"text": "Which operator tests membership in a list?", "options": ["IN", "LIKE", "BETWEEN", "EXISTS"], "correct_index": 0, "topic": "Filtering", "difficulty": "medium", "explanation": "IN checks against a set of values."},
        {"text": "Which condition matches rows with no value?", "options": ["= NULL", "IS NULL", "== NULL", "NULL IS NULL"], "correct_index": 1, "topic": "NULL", "difficulty": "medium", "explanation": "IS NULL is the correct null test."},
        {"text": "Which statement adds new rows?", "options": ["INSERT", "UPDATE", "ALTER", "CREATE"], "correct_index": 0, "topic": "DML", "difficulty": "medium", "explanation": "INSERT adds rows."},
        {"text": "Which statement modifies existing rows?", "options": ["UPDATE", "INSERT", "DELETE", "DROP"], "correct_index": 0, "topic": "DML", "difficulty": "medium", "explanation": "UPDATE changes existing rows."},
        {"text": "Which removes all rows but keeps the table structure and is DML-style here?", "options": ["DELETE without WHERE", "DROP", "TRUNCATE", "ALTER"], "correct_index": 0, "topic": "DML", "difficulty": "medium", "explanation": "DELETE without WHERE removes all rows and can be rolled back."},
        {"text": "A subquery inside the FROM clause is called a:", "options": ["Correlated subquery", "Derived table", "Scalar subquery", "Join"], "correct_index": 1, "topic": "Subqueries", "difficulty": "medium", "explanation": "A subquery in FROM acts as a derived table."},
        {"text": "Which function returns the first non-NULL value?", "options": ["COALESCE", "NULLIF", "CONCAT", "UPPER"], "correct_index": 0, "topic": "Functions", "difficulty": "medium", "explanation": "COALESCE returns the first non-NULL argument."},
        {"text": "What does CASE WHEN ... THEN ... END provide?", "options": ["Conditional expressions", "Loops", "Joins", "Indexes"], "correct_index": 0, "topic": "Functions", "difficulty": "medium", "explanation": "CASE builds conditional output values."},
        {"text": "Which clause filters groups after aggregation?", "options": ["WHERE", "HAVING", "ORDER BY", "LIMIT"], "correct_index": 1, "topic": "Grouping", "difficulty": "medium", "explanation": "HAVING filters aggregated groups."},
        {"text": "What does AVG ignore?", "options": ["NULL values", "Zeros", "Duplicates", "Nothing"], "correct_index": 0, "topic": "Aggregates", "difficulty": "medium", "explanation": "AVG skips NULLs when averaging."},
        {"text": "What is the result of NULL = NULL?", "options": ["TRUE", "UNKNOWN (not true)", "FALSE", "Error"], "correct_index": 1, "topic": "NULL", "difficulty": "medium", "explanation": "Comparing NULL yields unknown, which filters out in WHERE."},
        {"text": "Which keyword gives a column a temporary alias?", "options": ["AS", "RENAME", "ALIAS", "SET"], "correct_index": 0, "topic": "Syntax", "difficulty": "medium", "explanation": "AS assigns a column or table alias."},
        {"text": "What does DISTINCT apply to?", "options": ["The entire selected row", "Only the first column", "The primary key", "Nothing"], "correct_index": 0, "topic": "Filtering", "difficulty": "medium", "explanation": "DISTINCT removes duplicate result rows."},
        {"text": "Which JOIN matches every row of one table with every row of another?", "options": ["CROSS JOIN", "INNER JOIN", "LEFT JOIN", "SELF JOIN"], "correct_index": 0, "topic": "Joins", "difficulty": "medium", "explanation": "CROSS JOIN produces the Cartesian product."},
        {"text": "Which function returns the number of rows in a group?", "options": ["COUNT()", "LEN()", "SIZE()", "TOTAL()"], "correct_index": 0, "topic": "Aggregates", "difficulty": "medium", "explanation": "COUNT() counts rows in the group."},
        {"text": "Which statement removes a table entirely?", "options": ["DROP TABLE", "DELETE", "TRUNCATE", "ALTER TABLE"], "correct_index": 0, "topic": "DDL", "difficulty": "medium", "explanation": "DROP TABLE removes the table and its data."},
        {"text": "Which predicate checks whether a subquery returns any rows?", "options": ["EXISTS", "IN", "LIKE", "BETWEEN"], "correct_index": 0, "topic": "Subqueries", "difficulty": "medium", "explanation": "EXISTS tests whether a subquery yields at least one row."},
        {"text": "Which statement changes a table's structure, such as adding a column?", "options": ["ALTER TABLE", "UPDATE", "INSERT", "SELECT"], "correct_index": 0, "topic": "DDL", "difficulty": "medium", "explanation": "ALTER TABLE modifies a table's definition."},
        {"text": "Which constraint prevents duplicate values while allowing NULLs?", "options": ["PRIMARY KEY", "UNIQUE", "NOT NULL", "CHECK"], "correct_index": 1, "topic": "Constraints", "difficulty": "medium", "explanation": "UNIQUE forbids duplicates but permits NULLs."},
        {"text": "What does GROUP BY do?", "options": ["Groups rows with equal values for aggregation", "Sorts the result", "Filters individual rows", "Removes duplicates"], "correct_index": 0, "topic": "Grouping", "difficulty": "medium", "explanation": "GROUP BY collects equal values for aggregate functions."},
        {"text": "Which aggregate returns the total of a numeric column, ignoring NULLs?", "options": ["SUM", "AVG", "COUNT", "MAX"], "correct_index": 0, "topic": "Aggregates", "difficulty": "medium", "explanation": "SUM adds numeric values and skips NULLs."},
    ],
    "DBMS Concepts": [
        {"text": "What does DBMS stand for?", "options": ["Database Management System", "Data Backup Management Software", "Digital Base Management System", "Document Base Management System"], "correct_index": 0, "topic": "Basics", "difficulty": "medium", "explanation": "DBMS is a Database Management System."},
        {"text": "Which key uniquely identifies each row?", "options": ["Foreign key", "Primary key", "Alternate key", "Composite attribute"], "correct_index": 1, "topic": "Keys", "difficulty": "medium", "explanation": "The primary key uniquely identifies rows."},
        {"text": "A candidate key not chosen as the primary key is called a:", "options": ["Super key", "Alternate key", "Foreign key", "Partial key"], "correct_index": 1, "topic": "Keys", "difficulty": "medium", "explanation": "Unused candidate keys are alternate keys."},
        {"text": "1NF requires that all attribute values are:", "options": ["Atomic", "Composite", "Nullable", "Indexed"], "correct_index": 0, "topic": "Normalization", "difficulty": "medium", "explanation": "1NF demands indivisible (atomic) values."},
        {"text": "2NF removes:", "options": ["Partial dependencies", "Transitive dependencies", "Multivalued dependencies", "All dependencies"], "correct_index": 0, "topic": "Normalization", "difficulty": "medium", "explanation": "2NF eliminates partial dependencies on a composite key."},
        {"text": "3NF removes:", "options": ["Transitive dependencies", "Partial dependencies", "Atomic values", "Primary keys"], "correct_index": 0, "topic": "Normalization", "difficulty": "medium", "explanation": "3NF removes transitive dependencies."},
        {"text": "BCNF requires every determinant to be a:", "options": ["Candidate key", "Foreign key", "Nullable column", "Composite attribute"], "correct_index": 0, "topic": "Normalization", "difficulty": "medium", "explanation": "In BCNF every determinant is a candidate key."},
        {"text": "In ACID, the I stands for:", "options": ["Integrity", "Isolation", "Index", "Instance"], "correct_index": 1, "topic": "Transactions", "difficulty": "medium", "explanation": "Isolation keeps concurrent transactions independent."},
        {"text": "Which property guarantees committed changes survive failures?", "options": ["Atomicity", "Consistency", "Isolation", "Durability"], "correct_index": 3, "topic": "Transactions", "difficulty": "medium", "explanation": "Durability persists committed data."},
        {"text": "A schedule where transactions do not interleave is:", "options": ["Serial", "Parallel", "Concurrent", "Deadlocked"], "correct_index": 0, "topic": "Concurrency", "difficulty": "medium", "explanation": "A serial schedule runs one transaction at a time."},
        {"text": "Which anomaly reads uncommitted data?", "options": ["Dirty read", "Phantom read", "Non-repeatable read", "Lost update"], "correct_index": 0, "topic": "Concurrency", "difficulty": "medium", "explanation": "A dirty read sees data from an uncommitted transaction."},
        {"text": "Which is a DDL statement?", "options": ["CREATE", "INSERT", "UPDATE", "SELECT"], "correct_index": 0, "topic": "SQL", "difficulty": "medium", "explanation": "CREATE defines schema objects."},
        {"text": "Which is a DML statement?", "options": ["CREATE", "DROP", "UPDATE", "ALTER"], "correct_index": 2, "topic": "SQL", "difficulty": "medium", "explanation": "UPDATE manipulates data; the others are DDL."},
        {"text": "A view is a:", "options": ["Physical table", "Virtual table based on a query", "Index", "Trigger"], "correct_index": 1, "topic": "Views", "difficulty": "medium", "explanation": "A view is a stored query presented as a table."},
        {"text": "Which key enforces referential integrity?", "options": ["Primary key", "Foreign key", "Unique key", "Check constraint"], "correct_index": 1, "topic": "Keys", "difficulty": "medium", "explanation": "Foreign keys reference keys in another table."},
        {"text": "An entity in an ER diagram is drawn as a:", "options": ["Rectangle", "Ellipse", "Diamond", "Line"], "correct_index": 0, "topic": "ER model", "difficulty": "medium", "explanation": "Entities are rectangles."},
        {"text": "A relationship in an ER diagram is drawn as a:", "options": ["Rectangle", "Ellipse", "Diamond", "Triangle"], "correct_index": 2, "topic": "ER model", "difficulty": "medium", "explanation": "Relationships are diamonds."},
        {"text": "An attribute in an ER diagram is drawn as an:", "options": ["Rectangle", "Ellipse", "Diamond", "Line"], "correct_index": 1, "topic": "ER model", "difficulty": "medium", "explanation": "Attributes are ellipses."},
        {"text": "Cardinality of a relationship refers to the:", "options": ["Number of participating entity instances", "Number of attributes", "Number of keys", "Number of rows returned"], "correct_index": 0, "topic": "ER model", "difficulty": "medium", "explanation": "Cardinality describes participation counts."},
        {"text": "Which index structure suits range queries best?", "options": ["Hash", "B+ tree", "Bitmap only", "Stack"], "correct_index": 1, "topic": "Indexing", "difficulty": "medium", "explanation": "B+ trees support efficient range scans."},
        {"text": "Denormalization is typically done to:", "options": ["Reduce joins and speed up reads", "Increase redundancy for writes", "Enforce stricter ACID", "Remove all indexes"], "correct_index": 0, "topic": "Normalization", "difficulty": "medium", "explanation": "Denormalization trades redundancy for read speed."},
        {"text": "Data independence means:", "options": ["Changing the schema without changing applications", "Encrypting the data", "Scheduling backups", "Compressing tables"], "correct_index": 0, "topic": "Architecture", "difficulty": "medium", "explanation": "Applications are insulated from schema changes."},
        {"text": "MongoDB is which kind of NoSQL database?", "options": ["Key-value", "Document", "Column-family", "Graph"], "correct_index": 1, "topic": "NoSQL", "difficulty": "medium", "explanation": "MongoDB stores JSON-like documents."},
        {"text": "A stored procedure is:", "options": ["Precompiled SQL stored in the database", "A view", "A trigger", "An index"], "correct_index": 0, "topic": "Procedures", "difficulty": "medium", "explanation": "Stored procedures are saved, reusable SQL programs."},
        {"text": "What does a trigger do?", "options": ["Runs automatically on a specified event", "Schedules backups", "Joins tables", "Creates indexes"], "correct_index": 0, "topic": "Triggers", "difficulty": "medium", "explanation": "Triggers fire automatically in response to events."},
        {"text": "A composite key consists of:", "options": ["One attribute", "Two or more attributes", "Only a foreign key", "Only an index"], "correct_index": 1, "topic": "Keys", "difficulty": "medium", "explanation": "A composite key uses multiple columns together."},
        {"text": "Which normal form deals with multivalued dependencies?", "options": ["2NF", "3NF", "4NF", "BCNF"], "correct_index": 2, "topic": "Normalization", "difficulty": "medium", "explanation": "4NF addresses multivalued dependencies."},
        {"text": "Which statement about a primary key is true?", "options": ["It may contain NULLs", "It is unique and not NULL", "It must be an integer", "A table can have many"], "correct_index": 1, "topic": "Keys", "difficulty": "medium", "explanation": "A primary key is unique and cannot be NULL."},
    ],
    "Aptitude — Numbers": [
        {"text": "If 20% of a number is 50, what is the number?", "options": ["200", "250", "300", "400"], "correct_index": 1, "topic": "Percentages", "difficulty": "medium", "explanation": "0.2x = 50, so x = 250."},
        {"text": "A sum doubles in 8 years at simple interest. The rate is:", "options": ["10%", "12.5%", "15%", "25%"], "correct_index": 1, "topic": "Simple interest", "difficulty": "medium", "explanation": "100% growth over 8 years is 12.5% per year."},
        {"text": "The average of 5 numbers is 20. If 30 is removed, the new average is:", "options": ["17.5", "18", "20", "22"], "correct_index": 0, "topic": "Averages", "difficulty": "medium", "explanation": "Sum 100; removing 30 leaves 70 over 4 = 17.5."},
        {"text": "Two numbers are in ratio 3:4 and sum to 70. The larger is:", "options": ["30", "40", "35", "45"], "correct_index": 1, "topic": "Ratios", "difficulty": "medium", "explanation": "Parts are 30 and 40; the larger is 40."},
        {"text": "A boat covers 30 km downstream in 2 h with stream speed 3 km/h. Its still-water speed is:", "options": ["12 km/h", "15 km/h", "18 km/h", "9 km/h"], "correct_index": 0, "topic": "Speed & distance", "difficulty": "medium", "explanation": "Downstream 15 km/h minus stream 3 = 12 km/h."},
        {"text": "Simple interest on 5000 at 10% for 2 years is:", "options": ["500", "1000", "1100", "1200"], "correct_index": 1, "topic": "Simple interest", "difficulty": "medium", "explanation": "5000 x 10% x 2 = 1000."},
        {"text": "Compound interest on 1000 at 10% for 2 years is:", "options": ["200", "210", "220", "100"], "correct_index": 1, "topic": "Compound interest", "difficulty": "medium", "explanation": "1000(1.1)^2 - 1000 = 210."},
        {"text": "What is 25% of 25% of 400?", "options": ["25", "50", "100", "4"], "correct_index": 0, "topic": "Percentages", "difficulty": "medium", "explanation": "25% of 400 is 100; 25% of 100 is 25."},
        {"text": "A person sells an item costing 500 at 20% profit. The selling price is:", "options": ["600", "550", "650", "520"], "correct_index": 0, "topic": "Profit & loss", "difficulty": "medium", "explanation": "500 + 20% = 600."},
        {"text": "If price rises 20%, by what percent must consumption fall to keep spending constant?", "options": ["16.67%", "20%", "25%", "10%"], "correct_index": 0, "topic": "Percentages", "difficulty": "medium", "explanation": "The required cut is 20/120 = 16.67%."},
        {"text": "The LCM of 12 and 18 is:", "options": ["36", "72", "24", "54"], "correct_index": 0, "topic": "Number theory", "difficulty": "medium", "explanation": "The least common multiple is 36."},
        {"text": "The GCD of 24 and 36 is:", "options": ["6", "12", "8", "18"], "correct_index": 1, "topic": "Number theory", "difficulty": "medium", "explanation": "The greatest common divisor is 12."},
        {"text": "A number is increased by 10% then decreased by 10%. The net change is:", "options": ["No change", "1% decrease", "1% increase", "10% decrease"], "correct_index": 1, "topic": "Percentages", "difficulty": "medium", "explanation": "1.1 x 0.9 = 0.99, a 1% decrease."},
        {"text": "Time to cover 240 km at 60 km/h is:", "options": ["3 h", "4 h", "5 h", "2 h"], "correct_index": 1, "topic": "Speed & distance", "difficulty": "medium", "explanation": "240 / 60 = 4 hours."},
        {"text": "Average speed for 60 km at 30 km/h and 60 km at 60 km/h is:", "options": ["40 km/h", "45 km/h", "50 km/h", "42 km/h"], "correct_index": 0, "topic": "Averages", "difficulty": "medium", "explanation": "Total 120 km in 3 h = 40 km/h."},
        {"text": "Two numbers are in ratio 2:3 and their product is 150. Their sum is:", "options": ["20", "25", "30", "35"], "correct_index": 1, "topic": "Ratios", "difficulty": "medium", "explanation": "Numbers are 10 and 15; their sum is 25."},
        {"text": "Simple interest on 8000 at 5% for 3 years is:", "options": ["1200", "1000", "800", "1500"], "correct_index": 0, "topic": "Simple interest", "difficulty": "medium", "explanation": "8000 x 5% x 3 = 1200."},
        {"text": "An item marked 40% above cost is sold at 25% discount. The profit percent is:", "options": ["5%", "10%", "15%", "0%"], "correct_index": 0, "topic": "Profit & loss", "difficulty": "medium", "explanation": "1.4 x 0.75 = 1.05, a 5% profit."},
        {"text": "If 12 men finish a job in 10 days, 15 men finish it in:", "options": ["8 days", "6 days", "12 days", "9 days"], "correct_index": 0, "topic": "Work", "difficulty": "medium", "explanation": "12 x 10 / 15 = 8 days."},
        {"text": "The difference between CI and SI on 10000 at 10% for 2 years is:", "options": ["100", "200", "50", "150"], "correct_index": 0, "topic": "Interest", "difficulty": "medium", "explanation": "CI 2100 minus SI 2000 = 100."},
        {"text": "What must be added to 15 to make it 25% of 100?", "options": ["10", "15", "5", "20"], "correct_index": 0, "topic": "Percentages", "difficulty": "medium", "explanation": "25% of 100 is 25; 25 - 15 = 10."},
        {"text": "A 150 m train at 72 km/h crosses a 300 m platform in:", "options": ["22.5 s", "20 s", "25 s", "18 s"], "correct_index": 0, "topic": "Speed & distance", "difficulty": "medium", "explanation": "72 km/h = 20 m/s; 450 m / 20 = 22.5 s."},
        {"text": "The average of the first 10 natural numbers is:", "options": ["5", "5.5", "6", "4.5"], "correct_index": 1, "topic": "Averages", "difficulty": "medium", "explanation": "Sum 55 over 10 = 5.5."},
        {"text": "If 3x = 12, then x squared is:", "options": ["12", "16", "9", "8"], "correct_index": 1, "topic": "Algebra", "difficulty": "medium", "explanation": "x = 4, so x^2 = 16."},
        {"text": "A sum of 1000 grows to 1331 in 3 years at compound interest. The rate is:", "options": ["10%", "11%", "12%", "9%"], "correct_index": 0, "topic": "Compound interest", "difficulty": "medium", "explanation": "1.1^3 = 1.331, so the rate is 10%."},
    ],
    "Logical Reasoning": [
        {"text": "Find the next term: 3, 6, 11, 18, 27, ?", "options": ["36", "37", "38", "39"], "correct_index": 2, "topic": "Number series", "difficulty": "medium", "explanation": "Differences increase by 2 (3,5,7,9,11); 27 + 11 = 38."},
        {"text": "If CANDLE is coded by shifting each letter one forward, what is the code?", "options": ["DBOEMF", "DBPEMF", "CBOEMF", "DBODMF"], "correct_index": 0, "topic": "Coding-decoding", "difficulty": "medium", "explanation": "Each letter moves +1: C->D, A->B, N->O, D->E, L->M, E->F."},
        {"text": "A woman says, 'His mother is the only daughter of my mother.' How is she related to the man?", "options": ["Mother", "Aunt", "Sister", "Grandmother"], "correct_index": 0, "topic": "Blood relations", "difficulty": "medium", "explanation": "The only daughter of her mother is herself, so she is his mother."},
        {"text": "Which is the odd one out: 8, 27, 64, 100, 125?", "options": ["8", "27", "100", "125"], "correct_index": 2, "topic": "Odd one out", "difficulty": "medium", "explanation": "All except 100 are perfect cubes."},
        {"text": "Find the next term: 2, 3, 5, 7, 11, ?", "options": ["12", "13", "14", "15"], "correct_index": 1, "topic": "Number series", "difficulty": "medium", "explanation": "These are consecutive primes; next is 13."},
        {"text": "Find the next letter: A, C, F, J, O, ?", "options": ["P", "Q", "T", "U"], "correct_index": 3, "topic": "Letter series", "difficulty": "medium", "explanation": "Gaps grow +2, +3, +4, +5, +6; O + 6 = U."},
        {"text": "If LIGHT is coded as KHFGS (each letter one back), how is NIGHT coded?", "options": ["MHFGS", "MGGHS", "MHFGT", "NIGHT"], "correct_index": 0, "topic": "Coding-decoding", "difficulty": "medium", "explanation": "Each letter shifts -1: N->M, I->H, G->F, H->G, T->S."},
        {"text": "A man walks 5 km north, turns right 3 km, then turns right 5 km. Where is he from the start?", "options": ["3 km east", "3 km west", "5 km north", "8 km south"], "correct_index": 0, "topic": "Direction sense", "difficulty": "medium", "explanation": "North then south cancel; he ends 3 km east."},
        {"text": "B is the brother of C, and C is the mother of D. How is B related to D?", "options": ["Father", "Uncle", "Brother", "Grandfather"], "correct_index": 1, "topic": "Blood relations", "difficulty": "medium", "explanation": "B is the brother of D's mother, so B is D's uncle."},
        {"text": "Find the next term: 1, 4, 9, 16, 25, ?", "options": ["30", "36", "49", "42"], "correct_index": 1, "topic": "Number series", "difficulty": "medium", "explanation": "These are perfect squares; next is 36."},
        {"text": "If MONDAY is coded as OQPFCA (each letter +2), how is FRIDAY coded?", "options": ["HTKFCA", "HSKFCA", "HTKFCZ", "GTKFCA"], "correct_index": 0, "topic": "Coding-decoding", "difficulty": "medium", "explanation": "Each letter moves +2 to give HTKFCA."},
        {"text": "A is taller than B, B is taller than C, and C is taller than D. Who is shortest?", "options": ["A", "B", "C", "D"], "correct_index": 3, "topic": "Ordering", "difficulty": "medium", "explanation": "The order A > B > C > D makes D the shortest."},
        {"text": "Which is the odd one out: Dog, Cat, Lion, Table?", "options": ["Dog", "Cat", "Lion", "Table"], "correct_index": 3, "topic": "Odd one out", "difficulty": "medium", "explanation": "Table is not a living being."},
        {"text": "Find the next term: 5, 11, 23, 47, ?", "options": ["94", "95", "96", "93"], "correct_index": 1, "topic": "Number series", "difficulty": "medium", "explanation": "Each term is 2x + 1; 47 x 2 + 1 = 95."},
        {"text": "All pens are books. Some books are red. What follows?", "options": ["All pens are red", "Some pens are red", "Some books are pens", "No pens are red"], "correct_index": 2, "topic": "Syllogisms", "difficulty": "medium", "explanation": "Conversion of 'all pens are books' gives 'some books are pens'."},
        {"text": "If today is Monday, what day is it after 61 days?", "options": ["Friday", "Saturday", "Sunday", "Thursday"], "correct_index": 1, "topic": "Calendar", "difficulty": "medium", "explanation": "61 mod 7 = 5, so Monday + 5 = Saturday."},
        {"text": "What is the angle between the clock hands at 3:30?", "options": ["75 degrees", "90 degrees", "105 degrees", "80 degrees"], "correct_index": 0, "topic": "Clock", "difficulty": "medium", "explanation": "Hour hand at 105, minute hand at 180; difference is 75 degrees."},
        {"text": "Doctor : Hospital :: Teacher : ?", "options": ["School", "Student", "Book", "Class"], "correct_index": 0, "topic": "Analogy", "difficulty": "medium", "explanation": "A teacher works in a school, like a doctor in a hospital."},
        {"text": "Find the next letter: Z, X, V, T, ?", "options": ["R", "S", "Q", "P"], "correct_index": 0, "topic": "Letter series", "difficulty": "medium", "explanation": "Each step moves back 2 letters; T - 2 = R."},
        {"text": "If PEN = 35 by summing letter positions, what is INK?", "options": ["34", "35", "33", "36"], "correct_index": 0, "topic": "Coding-decoding", "difficulty": "medium", "explanation": "9 + 14 + 11 = 34."},
        {"text": "A is left of B, C is right of B, and D is left of A. Who is leftmost?", "options": ["A", "B", "C", "D"], "correct_index": 3, "topic": "Seating", "difficulty": "medium", "explanation": "The order is D, A, B, C, so D is leftmost."},
        {"text": "Which is the odd one out: 121, 144, 169, 200?", "options": ["121", "144", "169", "200"], "correct_index": 3, "topic": "Odd one out", "difficulty": "medium", "explanation": "All except 200 are perfect squares."},
        {"text": "Find the next term: 1, 8, 27, 64, ?", "options": ["100", "125", "216", "81"], "correct_index": 1, "topic": "Number series", "difficulty": "medium", "explanation": "These are cubes; next is 5^3 = 125."},
        {"text": "Some apples are fruits and all fruits are sweet. What follows?", "options": ["All apples are sweet", "Some apples are sweet", "No apples are sweet", "None of these"], "correct_index": 1, "topic": "Syllogisms", "difficulty": "medium", "explanation": "Only the apples that are fruits are certainly sweet."},
        {"text": "Find the next term: 7, 14, 28, 56, ?", "options": ["102", "112", "108", "120"], "correct_index": 1, "topic": "Number series", "difficulty": "medium", "explanation": "Each term doubles; 56 x 2 = 112."},
        {"text": "If TRAIN is written in reverse, what is the result?", "options": ["NIART", "NIATR", "NIRAT", "TNIAR"], "correct_index": 0, "topic": "Coding-decoding", "difficulty": "medium", "explanation": "Reversing TRAIN gives NIART."},
    ],
    "DSA Fundamentals": [
        {"text": "Time complexity of inserting at the head of a singly linked list?", "options": ["O(1)", "O(n)", "O(log n)", "O(n log n)"], "correct_index": 0, "topic": "Linked List", "difficulty": "medium", "explanation": "Head insertion only updates a couple of pointers."},
        {"text": "Which traversal uses a queue?", "options": ["DFS", "BFS", "Inorder", "Preorder"], "correct_index": 1, "topic": "Graph", "difficulty": "medium", "explanation": "Breadth-first search uses a queue."},
        {"text": "Worst-case time complexity of quicksort?", "options": ["O(n log n)", "O(n^2)", "O(n)", "O(log n)"], "correct_index": 1, "topic": "Sorting", "difficulty": "medium", "explanation": "Poor pivots degrade quicksort to O(n^2)."},
        {"text": "In a min-heap, the smallest element is at the:", "options": ["Any leaf", "Root", "Last index", "Middle"], "correct_index": 1, "topic": "Heap", "difficulty": "medium", "explanation": "The heap property puts the minimum at the root."},
        {"text": "The height of a balanced binary tree with n nodes is:", "options": ["O(n)", "O(log n)", "O(1)", "O(n log n)"], "correct_index": 1, "topic": "Trees", "difficulty": "medium", "explanation": "Balanced trees have logarithmic height."},
    ],
    "OOPS Concepts": [
        {"text": "Which SOLID principle says a class should have one reason to change?", "options": ["Single Responsibility", "Open/Closed", "Liskov Substitution", "Dependency Inversion"], "correct_index": 0, "topic": "SOLID", "difficulty": "medium", "explanation": "The Single Responsibility Principle is about one reason to change."},
        {"text": "Which relationship is an is-a relationship?", "options": ["Inheritance", "Composition", "Aggregation", "Association"], "correct_index": 0, "topic": "Relationships", "difficulty": "medium", "explanation": "Inheritance models is-a; composition models has-a."},
        {"text": "Dynamic method dispatch implements:", "options": ["Compile-time polymorphism", "Runtime polymorphism", "Encapsulation", "Abstraction"], "correct_index": 1, "topic": "Polymorphism", "difficulty": "medium", "explanation": "Overridden methods are resolved at runtime."},
        {"text": "Which access modifier restricts visibility to the same class?", "options": ["public", "protected", "private", "default"], "correct_index": 2, "topic": "Access", "difficulty": "medium", "explanation": "private members are visible only within the class."},
        {"text": "An abstract class in most OOP languages:", "options": ["Can be instantiated directly", "Cannot be instantiated directly", "Has only static methods", "Has no methods"], "correct_index": 1, "topic": "Abstraction", "difficulty": "medium", "explanation": "Abstract classes cannot be instantiated on their own."},
    ],
    "DBMS Interview Prep": [
        {"text": "Which normal form eliminates partial dependencies?", "options": ["1NF", "2NF", "3NF", "BCNF"], "correct_index": 1, "topic": "Normalization", "difficulty": "medium", "explanation": "2NF removes partial dependencies."},
        {"text": "Which join returns all rows from the left table?", "options": ["INNER JOIN", "LEFT OUTER JOIN", "RIGHT OUTER JOIN", "CROSS JOIN"], "correct_index": 1, "topic": "Joins", "difficulty": "medium", "explanation": "LEFT JOIN keeps all left rows."},
        {"text": "Which clause filters grouped rows?", "options": ["WHERE", "HAVING", "ORDER BY", "GROUP BY"], "correct_index": 1, "topic": "SQL", "difficulty": "medium", "explanation": "HAVING filters after grouping."},
        {"text": "A foreign key enforces:", "options": ["Uniqueness", "Referential integrity", "Atomicity", "Isolation"], "correct_index": 1, "topic": "Keys", "difficulty": "medium", "explanation": "Foreign keys enforce valid references."},
        {"text": "Which transaction property means all or nothing?", "options": ["Atomicity", "Consistency", "Isolation", "Durability"], "correct_index": 0, "topic": "Transactions", "difficulty": "medium", "explanation": "Atomicity makes a transaction all-or-nothing."},
    ],
    "DSA Advanced (FAANG Style)": [
        {"text": "Which data structure does BFS use?", "options": ["Stack", "Queue", "Heap", "Tree"], "correct_index": 1, "topic": "Graph/BFS", "difficulty": "medium", "explanation": "BFS explores level by level with a queue."},
        {"text": "Building a heap from n elements takes:", "options": ["O(n log n)", "O(n)", "O(n^2)", "O(log n)"], "correct_index": 1, "topic": "Heap", "difficulty": "medium", "explanation": "Bottom-up heapify is O(n)."},
        {"text": "Which algorithm finds shortest paths with non-negative weights?", "options": ["BFS", "Dijkstra", "DFS", "Prim"], "correct_index": 1, "topic": "Graph", "difficulty": "medium", "explanation": "Dijkstra handles non-negative weighted graphs."},
        {"text": "Memoization is a technique of:", "options": ["Greedy algorithms", "Dynamic programming", "Divide and conquer only", "Backtracking only"], "correct_index": 1, "topic": "DP", "difficulty": "medium", "explanation": "Memoization caches subproblem results in DP."},
        {"text": "The two-pointer technique is commonly used on:", "options": ["Sorted arrays", "Hash maps only", "Heaps", "Trees"], "correct_index": 0, "topic": "Arrays", "difficulty": "medium", "explanation": "Two pointers work well on sorted structures."},
    ],
    "OOPS Advanced (Amazon/Google Style)": [
        {"text": "Which pattern guarantees a single global instance?", "options": ["Factory", "Singleton", "Observer", "Strategy"], "correct_index": 1, "topic": "Design Patterns", "difficulty": "medium", "explanation": "Singleton ensures one instance with global access."},
        {"text": "Which principle states subtypes must be substitutable for base types?", "options": ["SRP", "LSP", "OCP", "DIP"], "correct_index": 1, "topic": "SOLID", "difficulty": "medium", "explanation": "The Liskov Substitution Principle governs substitutability."},
        {"text": "Which pattern defines a family of interchangeable algorithms?", "options": ["Strategy", "Singleton", "Builder", "Adapter"], "correct_index": 0, "topic": "Design Patterns", "difficulty": "medium", "explanation": "Strategy encapsulates interchangeable algorithms."},
        {"text": "Which is a creational pattern?", "options": ["Observer", "Strategy", "Builder", "Decorator"], "correct_index": 2, "topic": "Design Patterns", "difficulty": "medium", "explanation": "Builder is a creational pattern."},
        {"text": "Which concept says to depend on abstractions, not concretions?", "options": ["Dependency Inversion", "Encapsulation", "Overloading", "Casting"], "correct_index": 0, "topic": "SOLID", "difficulty": "medium", "explanation": "The Dependency Inversion Principle favors abstractions."},
    ],
    "DBMS Advanced (Amazon/Google Style)": [
        {"text": "Which isolation level prevents dirty reads in most databases?", "options": ["READ UNCOMMITTED", "READ COMMITTED", "REPEATABLE READ", "SERIALIZABLE"], "correct_index": 1, "topic": "Isolation", "difficulty": "medium", "explanation": "READ COMMITTED disallows reading uncommitted data."},
        {"text": "A B+ tree index is primarily used to:", "options": ["Speed up range and equality queries", "Store BLOBs", "Replace tables", "Encrypt data"], "correct_index": 0, "topic": "Indexing", "difficulty": "medium", "explanation": "B+ trees excel at range and equality lookups."},
        {"text": "The CAP theorem says you can guarantee at most how many of its three properties?", "options": ["1", "2", "3", "4"], "correct_index": 1, "topic": "Distributed DB", "difficulty": "medium", "explanation": "You can fully guarantee at most two of the three."},
        {"text": "Which is a NoSQL document database?", "options": ["MySQL", "MongoDB", "Redis", "Oracle"], "correct_index": 1, "topic": "NoSQL", "difficulty": "medium", "explanation": "MongoDB stores documents."},
        {"text": "Write-ahead logging is primarily used to ensure:", "options": ["Durability and crash recovery", "Isolation only", "Normalization", "Sharding"], "correct_index": 0, "topic": "Recovery", "difficulty": "medium", "explanation": "WAL enables durable, recoverable commits."},
    ],
    "Operating Systems": [
        {"text": "A process is best described as:", "options": ["A program in execution", "A file on disk", "A thread", "An interrupt"], "correct_index": 0, "topic": "Processes", "difficulty": "medium", "explanation": "A process is a running program with its own state."},
        {"text": "Which is shared among threads of the same process?", "options": ["Stack", "Registers", "Heap", "Program counter"], "correct_index": 2, "topic": "Threads", "difficulty": "medium", "explanation": "Threads share the heap and code but have their own stacks."},
        {"text": "Which scheduling algorithm is non-preemptive?", "options": ["FCFS", "Round Robin", "SRTF", "Preemptive priority"], "correct_index": 0, "topic": "Scheduling", "difficulty": "medium", "explanation": "First-Come First-Served lets a process run to completion."},
        {"text": "The convoy effect is associated with:", "options": ["FCFS", "SJF", "Round Robin", "Multilevel queue"], "correct_index": 0, "topic": "Scheduling", "difficulty": "medium", "explanation": "Short jobs wait behind a long job in FCFS."},
        {"text": "Which scheduling ideally minimizes average waiting time?", "options": ["FCFS", "SJF", "Round Robin", "FIFO"], "correct_index": 1, "topic": "Scheduling", "difficulty": "medium", "explanation": "Shortest Job First gives the lowest average wait."},
        {"text": "How many necessary conditions must hold for deadlock?", "options": ["2", "3", "4", "5"], "correct_index": 2, "topic": "Deadlock", "difficulty": "medium", "explanation": "Mutual exclusion, hold and wait, no preemption, circular wait."},
        {"text": "Which is NOT a necessary condition for deadlock?", "options": ["Mutual exclusion", "Hold and wait", "Preemption", "Circular wait"], "correct_index": 2, "topic": "Deadlock", "difficulty": "medium", "explanation": "Deadlock needs no preemption, not preemption."},
        {"text": "Which technique avoids deadlock by imposing a resource order?", "options": ["Lock ordering", "Paging", "Caching", "Spooling"], "correct_index": 0, "topic": "Deadlock", "difficulty": "medium", "explanation": "A global lock order prevents circular waits."},
        {"text": "A semaphore whose value is 0 means:", "options": ["Resources available", "Processes must wait", "Unlocked", "An error state"], "correct_index": 1, "topic": "Synchronization", "difficulty": "medium", "explanation": "A zero count means no resource is available."},
        {"text": "A binary semaphore is most similar to a:", "options": ["Mutex", "Counter", "Queue", "File"], "correct_index": 0, "topic": "Synchronization", "difficulty": "medium", "explanation": "A binary semaphore acts like a mutex."},
        {"text": "Busy waiting is also called:", "options": ["Spinning", "Blocking", "Paging", "Swapping"], "correct_index": 0, "topic": "Synchronization", "difficulty": "medium", "explanation": "A spinlock repeatedly checks a condition."},
        {"text": "LRU stands for:", "options": ["Least Recently Used", "Last Read Unit", "Least Reused Unit", "Longest Run Used"], "correct_index": 0, "topic": "Memory", "difficulty": "medium", "explanation": "LRU evicts the least recently used page."},
        {"text": "Which page replacement can exhibit Belady's anomaly?", "options": ["LRU", "FIFO", "Optimal", "LFU"], "correct_index": 1, "topic": "Memory", "difficulty": "medium", "explanation": "FIFO can fault more with more frames."},
        {"text": "Thrashing occurs due to:", "options": ["Excessive paging", "Too little disk", "Too many CPUs", "Deadlock"], "correct_index": 0, "topic": "Memory", "difficulty": "medium", "explanation": "Thrashing is excessive page faults and swapping."},
        {"text": "Paging divides memory into:", "options": ["Pages and frames", "Segments", "Blocks", "Files"], "correct_index": 0, "topic": "Memory", "difficulty": "medium", "explanation": "Logical memory is split into pages, physical into frames."},
        {"text": "Page size is typically a power of:", "options": ["2", "10", "8", "16"], "correct_index": 0, "topic": "Memory", "difficulty": "medium", "explanation": "Power-of-two sizes simplify address translation."},
        {"text": "A page table maps:", "options": ["Virtual to physical addresses", "Files to blocks", "Threads to CPUs", "Users to groups"], "correct_index": 0, "topic": "Memory", "difficulty": "medium", "explanation": "Page tables translate virtual pages to frames."},
        {"text": "Segmentation uses variable-sized:", "options": ["Pages", "Segments", "Frames", "Blocks"], "correct_index": 1, "topic": "Memory", "difficulty": "medium", "explanation": "Segments vary in size, unlike fixed pages."},
        {"text": "TLB stands for:", "options": ["Translation Lookaside Buffer", "Transfer Load Block", "Thread Local Buffer", "Table Lookup Block"], "correct_index": 0, "topic": "Memory", "difficulty": "medium", "explanation": "The TLB caches page-table entries."},
        {"text": "Context switching involves:", "options": ["Saving and restoring process state", "Paging out memory", "Allocating files", "Compiling code"], "correct_index": 0, "topic": "Processes", "difficulty": "medium", "explanation": "The scheduler saves one context and restores another."},
        {"text": "Which is an inter-process communication mechanism?", "options": ["Shared memory", "Page fault", "TLB miss", "Cache line"], "correct_index": 0, "topic": "IPC", "difficulty": "medium", "explanation": "Shared memory lets processes exchange data."},
        {"text": "System calls execute in:", "options": ["User mode", "Kernel mode", "Both equally", "No mode"], "correct_index": 1, "topic": "Kernel", "difficulty": "medium", "explanation": "System calls switch to kernel mode."},
        {"text": "The fork() system call creates:", "options": ["A thread", "A new process", "A file", "A semaphore"], "correct_index": 1, "topic": "Processes", "difficulty": "medium", "explanation": "fork() creates a child process."},
        {"text": "A zombie process is one that:", "options": ["Finished but was not reaped by its parent", "Is running", "Is waiting for I/O", "Was swapped out"], "correct_index": 0, "topic": "Processes", "difficulty": "medium", "explanation": "A zombie has exited but its exit status is unread."},
        {"text": "Starvation means a process:", "options": ["Waits indefinitely for the CPU", "Finishes quickly", "Has no memory", "Always deadlocks"], "correct_index": 0, "topic": "Scheduling", "difficulty": "medium", "explanation": "Starvation is indefinite postponement."},
        {"text": "Which allocation scheme suffers from external fragmentation?", "options": ["Paging", "Segmentation", "Virtual memory", "Cache memory"], "correct_index": 1, "topic": "Memory", "difficulty": "medium", "explanation": "Variable-sized segments leave external gaps."},
        {"text": "Which allocation scheme suffers from internal fragmentation?", "options": ["Paging", "Segmentation", "Shared memory", "None"], "correct_index": 0, "topic": "Memory", "difficulty": "medium", "explanation": "A page may be larger than its data, wasting space."},
        {"text": "Virtual memory allows:", "options": ["Programs larger than physical memory", "A faster CPU", "No paging", "No context switches"], "correct_index": 0, "topic": "Memory", "difficulty": "medium", "explanation": "Virtual memory pages data to disk as needed."},
        {"text": "The critical section problem concerns:", "options": ["Concurrent access to shared data", "File systems", "Networking", "Booting"], "correct_index": 0, "topic": "Synchronization", "difficulty": "medium", "explanation": "Critical sections guard shared resources."},
        {"text": "Which is a synchronization primitive?", "options": ["Mutex", "Page fault", "Interrupt vector", "TLB entry"], "correct_index": 0, "topic": "Synchronization", "difficulty": "medium", "explanation": "A mutex provides mutual exclusion."},
    ],
    "Computer Networks": [
        {"text": "How many layers does the OSI model have?", "options": ["4", "5", "6", "7"], "correct_index": 3, "topic": "OSI", "difficulty": "medium", "explanation": "The OSI model has seven layers."},
        {"text": "How many layers does the TCP/IP model have?", "options": ["4", "5", "6", "7"], "correct_index": 0, "topic": "TCP/IP", "difficulty": "medium", "explanation": "The TCP/IP model has four layers."},
        {"text": "Which OSI layer routes packets between networks?", "options": ["Data link", "Network", "Transport", "Session"], "correct_index": 1, "topic": "OSI", "difficulty": "medium", "explanation": "The network layer handles routing."},
        {"text": "Which layer provides end-to-end delivery?", "options": ["Network", "Transport", "Data link", "Physical"], "correct_index": 1, "topic": "OSI", "difficulty": "medium", "explanation": "The transport layer provides end-to-end delivery."},
        {"text": "Which protocol is connection-oriented?", "options": ["UDP", "TCP", "IP", "ICMP"], "correct_index": 1, "topic": "Transport", "difficulty": "medium", "explanation": "TCP establishes a connection with a handshake."},
        {"text": "Which protocol is connectionless and unreliable?", "options": ["TCP", "UDP", "HTTP", "FTP"], "correct_index": 1, "topic": "Transport", "difficulty": "medium", "explanation": "UDP sends datagrams without guarantees."},
        {"text": "Which port does HTTPS use by default?", "options": ["80", "443", "21", "25"], "correct_index": 1, "topic": "Ports", "difficulty": "medium", "explanation": "HTTPS defaults to port 443."},
        {"text": "Which port does HTTP use by default?", "options": ["80", "443", "22", "53"], "correct_index": 0, "topic": "Ports", "difficulty": "medium", "explanation": "HTTP defaults to port 80."},
        {"text": "DNS translates:", "options": ["IP to MAC", "Domain names to IP addresses", "Ports to IPs", "MAC to port"], "correct_index": 1, "topic": "DNS", "difficulty": "medium", "explanation": "DNS resolves names to addresses."},
        {"text": "Which device forwards packets between networks?", "options": ["Switch", "Router", "Hub", "Repeater"], "correct_index": 1, "topic": "Devices", "difficulty": "medium", "explanation": "Routers forward packets between networks."},
        {"text": "Which device operates at the data link layer using MAC addresses?", "options": ["Router", "Switch", "Hub", "Modem"], "correct_index": 1, "topic": "Devices", "difficulty": "medium", "explanation": "Switches forward frames by MAC address."},
        {"text": "ARP resolves:", "options": ["IP to MAC", "MAC to IP", "Domain to IP", "Port to IP"], "correct_index": 0, "topic": "ARP", "difficulty": "medium", "explanation": "ARP maps IP addresses to MAC addresses."},
        {"text": "DHCP is used to:", "options": ["Assign IP addresses automatically", "Resolve names", "Route packets", "Encrypt traffic"], "correct_index": 0, "topic": "DHCP", "difficulty": "medium", "explanation": "DHCP hands out network configuration."},
        {"text": "Which of these is a private IPv4 address?", "options": ["8.8.8.8", "192.168.1.1", "1.1.1.1", "172.32.0.1"], "correct_index": 1, "topic": "Addressing", "difficulty": "medium", "explanation": "192.168.x.x is a private range."},
        {"text": "How many bits are in an IPv4 address?", "options": ["32", "64", "128", "16"], "correct_index": 0, "topic": "Addressing", "difficulty": "medium", "explanation": "IPv4 uses 32-bit addresses."},
        {"text": "How many bits are in an IPv6 address?", "options": ["32", "64", "128", "256"], "correct_index": 2, "topic": "Addressing", "difficulty": "medium", "explanation": "IPv6 uses 128-bit addresses."},
        {"text": "NAT stands for:", "options": ["Network Address Translation", "Node Access Table", "Network Access Tunnel", "Name Address Transfer"], "correct_index": 0, "topic": "NAT", "difficulty": "medium", "explanation": "NAT translates addresses between networks."},
        {"text": "The subnet mask 255.255.255.0 corresponds to:", "options": ["/24", "/16", "/8", "/32"], "correct_index": 0, "topic": "Subnetting", "difficulty": "medium", "explanation": "24 one-bits make it a /24 network."},
        {"text": "How many usable hosts does a /24 subnet provide?", "options": ["254", "256", "255", "252"], "correct_index": 0, "topic": "Subnetting", "difficulty": "medium", "explanation": "256 addresses minus network and broadcast = 254."},
        {"text": "Which protocol reports errors such as unreachable hosts?", "options": ["ICMP", "TCP", "UDP", "ARP"], "correct_index": 0, "topic": "ICMP", "difficulty": "medium", "explanation": "ICMP carries diagnostic messages."},
        {"text": "Which protocol securely transfers web pages?", "options": ["HTTP", "HTTPS", "FTP", "SMTP"], "correct_index": 1, "topic": "Application", "difficulty": "medium", "explanation": "HTTPS is HTTP over TLS."},
        {"text": "TLS primarily provides:", "options": ["Encryption and integrity", "Routing", "Addressing", "Compression only"], "correct_index": 0, "topic": "Security", "difficulty": "medium", "explanation": "TLS encrypts and authenticates traffic."},
        {"text": "Which is NOT a transport-layer protocol?", "options": ["TCP", "UDP", "SCTP", "IP"], "correct_index": 3, "topic": "Transport", "difficulty": "medium", "explanation": "IP is a network-layer protocol."},
        {"text": "The TCP three-way handshake establishes:", "options": ["A TCP connection", "A UDP connection", "A DNS lookup", "An ARP entry"], "correct_index": 0, "topic": "TCP", "difficulty": "medium", "explanation": "SYN, SYN-ACK, ACK open a TCP connection."},
        {"text": "Which protocol sends email?", "options": ["SMTP", "HTTP", "FTP", "SNMP"], "correct_index": 0, "topic": "Application", "difficulty": "medium", "explanation": "SMTP sends email."},
        {"text": "Which protocol retrieves email and typically leaves it on the server?", "options": ["POP3", "SMTP", "HTTP", "FTP"], "correct_index": 0, "topic": "Application", "difficulty": "medium", "explanation": "POP3 downloads mail; IMAP syncs it. Given the options, POP3 is the retrieval protocol."},
        {"text": "How many bits are in a MAC address?", "options": ["32", "48", "64", "128"], "correct_index": 1, "topic": "Addressing", "difficulty": "medium", "explanation": "MAC addresses are 48 bits."},
        {"text": "Which topology connects every device to a central switch?", "options": ["Star", "Ring", "Bus", "Mesh"], "correct_index": 0, "topic": "Topology", "difficulty": "medium", "explanation": "A star topology centers on a switch or hub."},
        {"text": "Congestion control is primarily handled by:", "options": ["TCP", "UDP", "IP", "ARP"], "correct_index": 0, "topic": "TCP", "difficulty": "medium", "explanation": "TCP adapts its sending rate to congestion."},
        {"text": "A firewall primarily:", "options": ["Filters network traffic", "Assigns IP addresses", "Routes packets", "Encrypts files"], "correct_index": 0, "topic": "Security", "difficulty": "medium", "explanation": "Firewalls filter traffic by rules."},
    ],
    "Data Structures": [
        {"text": "Which data structure is LIFO?", "options": ["Queue", "Stack", "Array", "Tree"], "correct_index": 1, "topic": "Stack", "difficulty": "medium", "explanation": "A stack is Last In First Out."},
        {"text": "Which data structure is FIFO?", "options": ["Stack", "Queue", "Heap", "Tree"], "correct_index": 1, "topic": "Queue", "difficulty": "medium", "explanation": "A queue is First In First Out."},
        {"text": "Access time of an array element by index is:", "options": ["O(1)", "O(n)", "O(log n)", "O(n log n)"], "correct_index": 0, "topic": "Arrays", "difficulty": "medium", "explanation": "Indexing computes the address directly."},
        {"text": "Appending to a dynamic array is amortized:", "options": ["O(1)", "O(n)", "O(log n)", "O(n^2)"], "correct_index": 0, "topic": "Arrays", "difficulty": "medium", "explanation": "Occasional resizes amortize to O(1)."},
        {"text": "Which data structure naturally models recursion?", "options": ["Queue", "Stack", "Heap", "Graph"], "correct_index": 1, "topic": "Stack", "difficulty": "medium", "explanation": "The call stack realizes recursion."},
        {"text": "Finding the last node of a singly linked list takes:", "options": ["O(1)", "O(n)", "O(log n)", "O(n^2)"], "correct_index": 1, "topic": "Linked List", "difficulty": "medium", "explanation": "You must traverse all nodes without a tail pointer."},
        {"text": "A doubly linked list allows traversal in:", "options": ["Both directions", "Only forward", "Random access", "Sorted order"], "correct_index": 0, "topic": "Linked List", "difficulty": "medium", "explanation": "Each node links to both neighbours."},
        {"text": "Which supports O(1) average lookup by key?", "options": ["Array", "Hash table", "Linked list", "Stack"], "correct_index": 1, "topic": "Hashing", "difficulty": "medium", "explanation": "Hash tables give average O(1) lookup."},
        {"text": "A hash collision happens when:", "options": ["Two keys hash to the same index", "The table is full", "A key is null", "The table shrinks"], "correct_index": 0, "topic": "Hashing", "difficulty": "medium", "explanation": "Collisions occur when keys share a bucket."},
        {"text": "The load factor of a hash table is:", "options": ["Items divided by buckets", "Buckets divided by items", "Items squared", "Bucket count"], "correct_index": 0, "topic": "Hashing", "difficulty": "medium", "explanation": "Load factor roughly measures table fullness."},
        {"text": "In a BST, inorder traversal yields values in:", "options": ["Random order", "Sorted order", "Reverse sorted order", "Level order"], "correct_index": 1, "topic": "BST", "difficulty": "medium", "explanation": "Inorder traversal of a BST is ascending."},
        {"text": "Worst-case search in an unbalanced BST is:", "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"], "correct_index": 2, "topic": "BST", "difficulty": "medium", "explanation": "A skewed tree degrades to a list."},
        {"text": "The height of a complete binary tree with n nodes is:", "options": ["O(log n)", "O(n)", "O(1)", "O(n log n)"], "correct_index": 0, "topic": "Trees", "difficulty": "medium", "explanation": "Complete trees are balanced, giving logarithmic height."},
        {"text": "A max-heap guarantees that:", "options": ["Each parent is at least its children", "Each parent is at most its children", "It is a sorted array", "It is a balanced BST"], "correct_index": 0, "topic": "Heap", "difficulty": "medium", "explanation": "The heap property keeps parents >= children."},
        {"text": "Building a heap from n elements takes:", "options": ["O(n log n)", "O(n)", "O(log n)", "O(n^2)"], "correct_index": 1, "topic": "Heap", "difficulty": "medium", "explanation": "Bottom-up heapify runs in linear time."},
        {"text": "Which structure implements a priority queue efficiently?", "options": ["Array", "Heap", "Stack", "Queue"], "correct_index": 1, "topic": "Heap", "difficulty": "medium", "explanation": "Heaps support efficient extract-min/max."},
        {"text": "Which graph traversal uses a queue?", "options": ["DFS", "BFS", "Inorder", "Postorder"], "correct_index": 1, "topic": "Graph", "difficulty": "medium", "explanation": "BFS uses a queue to explore by level."},
        {"text": "Which traversal uses recursion or an explicit stack?", "options": ["BFS", "DFS", "Level order", "None"], "correct_index": 1, "topic": "Graph", "difficulty": "medium", "explanation": "DFS explores deeply using a stack."},
        {"text": "An adjacency matrix uses space:", "options": ["O(V + E)", "O(V^2)", "O(E)", "O(1)"], "correct_index": 1, "topic": "Graph", "difficulty": "medium", "explanation": "It stores a V x V grid."},
        {"text": "An adjacency list uses space:", "options": ["O(V + E)", "O(V^2)", "O(1)", "O(E^2)"], "correct_index": 0, "topic": "Graph", "difficulty": "medium", "explanation": "It stores only existing edges."},
        {"text": "A complete graph with n vertices has how many edges?", "options": ["n", "n(n-1)/2", "n^2", "2n"], "correct_index": 1, "topic": "Graph", "difficulty": "medium", "explanation": "Every pair is connected: n(n-1)/2 edges."},
        {"text": "A tree with n nodes has how many edges?", "options": ["n", "n-1", "n+1", "2n"], "correct_index": 1, "topic": "Trees", "difficulty": "medium", "explanation": "A tree is connected and acyclic, so n-1 edges."},
        {"text": "Which is a self-balancing BST?", "options": ["AVL tree", "Plain binary tree", "Linked list", "Trie"], "correct_index": 0, "topic": "Trees", "difficulty": "medium", "explanation": "AVL trees rebalance on insert/delete."},
        {"text": "A trie is most useful for:", "options": ["Prefix string searches", "Numeric sorting", "Graph routing", "Matrix math"], "correct_index": 0, "topic": "Trie", "difficulty": "medium", "explanation": "Tries enable fast prefix lookups."},
        {"text": "Which data structure does BFS on a graph use?", "options": ["Stack", "Queue", "Heap", "Set"], "correct_index": 1, "topic": "Graph", "difficulty": "medium", "explanation": "BFS processes nodes in FIFO order."},
        {"text": "Which data structure stores elements in contiguous memory?", "options": ["Linked list", "Array", "Tree", "Graph"], "correct_index": 1, "topic": "Arrays", "difficulty": "medium", "explanation": "Arrays place elements next to each other."},
        {"text": "Which operation is costly in an unsorted array?", "options": ["Index access", "Linear search", "Appending", "Reading the first element"], "correct_index": 1, "topic": "Arrays", "difficulty": "medium", "explanation": "Searching unsorted data is O(n)."},
        {"text": "A deque allows insertion and removal at:", "options": ["Only the front", "Only the back", "Both ends", "Only the middle"], "correct_index": 2, "topic": "Queue", "difficulty": "medium", "explanation": "A double-ended queue works at both ends."},
        {"text": "The lower bound for comparison-based sorting of n elements is:", "options": ["O(n)", "O(n log n)", "O(n^2)", "O(log n)"], "correct_index": 1, "topic": "Sorting", "difficulty": "medium", "explanation": "Comparison sorting is at best O(n log n)."},
        {"text": "Which data structure best supports undo functionality?", "options": ["Queue", "Stack", "Array", "Heap"], "correct_index": 1, "topic": "Stack", "difficulty": "medium", "explanation": "Undo reverses the most recent action (LIFO)."},
    ],
}

# Legacy quiz titles that should reuse another topic's bank when they exist.
ALIASES = {
    "Django + Web Basics": "Django + REST",
    "SQL Basics Test": "SQL Query Basics",
}

# Full question pool per title: the canonical seeder banks plus this file's
# TOP_UP list. Captured at import so this command can rebuild a quiz even if all
# of its questions were deleted (e.g. an accidental admin save).
_BASE_BANKS = {}
for _source in (seed_demo.QUIZZES, seed_interview_prep.QUIZZES, seed_advanced_prep.QUIZZES):
    for _quiz in _source:
        _BASE_BANKS.setdefault(_quiz["title"], list(_quiz.get("questions") or []))

BANKS = {
    title: list(_BASE_BANKS.get(title, [])) + list(questions)
    for title, questions in TOP_UP.items()
}
for _alias, _source in ALIASES.items():
    BANKS[_alias] = list(_BASE_BANKS.get(_source, [])) + list(TOP_UP[_source])


class Command(BaseCommand):
    help = "Top every quiz topic up to 30 medium-level CSE questions."

    def handle(self, *args, **options):
        if not Quiz.objects.filter(title="Python Fundamentals").exists():
            # Fresh database: create the documented demo quizzes first.
            call_command("seed_demo")

        admin = get_user_model().objects.filter(is_superuser=True).first()
        created = added = 0

        for title, questions in BANKS.items():
            meta = NEW_QUIZZES.get(title)
            quiz = Quiz.objects.filter(title=title).first()

            if quiz is None:
                if meta is None:
                    self.stdout.write(self.style.WARNING(
                        f"Skipped '{title}' (quiz not found; run its seeder first)."))
                    continue
                quiz, was_created = Quiz.objects.get_or_create(
                    title=title, defaults={**meta, "created_by": admin})
                created += int(was_created)

            existing = set(quiz.questions.values_list("text", flat=True))
            count = len(existing)
            if count >= TARGET:
                continue

            for q in questions:
                if count >= TARGET:
                    break
                if q["text"] in existing:
                    continue
                Question.objects.create(quiz=quiz, **q)
                existing.add(q["text"])
                count += 1
                added += 1

        self.stdout.write(self.style.SUCCESS(
            f"Quiz banks ready: {created} new quizzes, {added} new questions "
            f"(target {TARGET} per topic)."
        ))
