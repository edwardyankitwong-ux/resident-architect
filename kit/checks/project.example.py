"""What the checks beside this file have to know about this project: values, and a few small rules about paths. Changing one runs the checks' tests at
the next commit."""
import re

# the rules, each read in full before source code is changed, and the page every session and agent is told at its start
RULES_FOLDER = "docs/rules"
RULES = ["workflow.md", "design-review.md", "one-home.md", "structure.md", "tests-and-builds.md"]
WORKFLOW = "docs/rules/workflow.md"
# the list of open tasks, which keep_going.py reads when a turn wants to end (switched on by the setup with --keep-going)
TASKS = "docs/TASKS.md"
# the rule it stands for, among the rules
TASKS_RULE = "tasks.md"
# where the design documents lie: <date>-<name>-design.md
DESIGNS = "docs/designs"
# the first cell of each row of a design review, and what its answer has to say
QUESTIONS = {
    "framework": "the contract it is built on and the rules read for it before the first line; if none fits, what the user agreed to",
    "data source": "which kinds of data it asks for, and where a provider is named (only in an adapter)",
    "encapsulation": "what it keeps to itself",
    "decoupling": "what it is given, and which other part's details it knows (none)",
    "one home per fact": "what exists already and is used, not copied",
    "the next one": "what is edited when the next variant comes",
    "solid and patterns": "which of the five principles it touches and how it keeps them; the pattern used and the problem that calls for it, or why plain code is enough",
    "cleanest way": "whether this is it; if not, that the user was asked and what they answered",
    "what else": "where else the same applies or is wrong, and what this work leaves out and why; what is left out was said to the user",
    "checked by": "who other than its writer read the design, when, and what they found",
}
# a question you add later -> the first day it is asked ("<year>-<month>-<day>"): a design whose name bears an earlier date stays whole without it
SINCE = {}

# source code: the folders ("." = the whole project) and the endings
FOLDERS = ["src"]
ENDINGS = [".py"]
# tests, the checks themselves and build output are not locked
EXEMPT = re.compile(r"^_guardrails/|(^|/)(tests?|__tests__|node_modules|build|dist|target|vendor|\.venv)/|(^|/)(test_[^/]*|conftest|[^/]*_tests?|[^/]*\.(test|spec))\.\w+$")
# never a small fix, however small (money, security, migrations ...): a pattern for paths that begin with "/"; None = nothing
ALWAYS = None
ALWAYS_SAYS = "one of the files that are never a small fix"
# a change that adds more lines than this to a file is a feature
BIG = 80
# a list of files that only moved, `<new path> <- <old path>`: they need no design of their own; None = none is kept
MOVES = None

# the branch finished work goes to, and the check that lets it
MAIN = "main"
LANDING = "landing"
# what counts as a build and waits for the machine's one turn; the turn's name is the same in projects that should wait for each other
BUILD_COMMANDS = r"cargo (?:build|check|clippy|run|test)|gradle|\./gradlew|make|msbuild"
BUILDS = r"(?m)(?:^|[;&|(])\s*(?:\w+=\S*\s+)*(?:" + BUILD_COMMANDS + r")\b"
TURN = "guardrails"
# run before a commit that holds source code; and everything, before a branch lands (nothing lands while EVERYTHING is empty)
CHECK = []
EVERYTHING = []


def is_source(path):
    """Whether a path from the root is source code the rules bind."""
    p = path.replace("\\", "/")
    return any(f in ("", ".") or p.startswith(f.strip("/") + "/") for f in FOLDERS) and p.endswith(tuple(ENDINGS)) and not EXEMPT.search(p)


def key(path):
    """The way the list of moves names a file."""
    return path


def short(path):
    """The way a design document names a file: its path from the root."""
    return path


def names(doc, path):
    """Whether a design document speaks of a file."""
    return re.search(r"(?<![\w./-])" + re.escape(path) + r"(?![\w/-])", doc) is not None


def build_env(argv, env):
    """The environment a build runs in."""
    return env
