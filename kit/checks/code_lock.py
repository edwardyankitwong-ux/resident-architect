"""The lock on source code: a Claude Code hook (.claude/settings.json). It refuses a change to a source file until, in this session,

1. the project's rule files were read in full (again after the conversation was summarized), and
2. where the change needs one, a design covers the file: a document names it, and its "## Design review" is answered and was checked by someone other than
   its writer. It needs one for a new file, for a file that has grown by more than BIG lines since the last commit (a feature is a feature in an old file
   too), and always for the files the project lists. A small fix in an existing file needs the rules read and nothing else.

What the project's files, rules and questions are stands in project.py beside this file; this file names no project.

It sees edits made with the file tools exactly. A shell command is judged by what it says: a source file, and something that writes or a program
(python, node, ...) that may, whose saved script is read too. What a script changes without naming it is found before the next build: every build through the
queue looks at what differs from the last commit (`unplanned`). The commit gate (design_gate.py) stands behind both. What it cannot see is whether what was
read was understood, and who wrote "checked by": that is what the reviewers are for.

The same hook refuses a build that goes around the machine's one build queue (build_turn.py), another worktree while two branches are unfinished
(one_branch.py), and a merge into the main branch of code that has not passed its tests (the project's landing). It tells every session and every agent how
work is done here when they start, and an agent reads the rules itself: what the session that started it had read does not count for it.
"""
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_turn  # noqa: E402
import one_branch  # noqa: E402
import project  # noqa: E402
from project import QUESTIONS, RULES  # noqa: E402

landing = importlib.import_module(project.LANDING)

LEAST = 20  # characters of an answer; "n/a" is none
END = "(?:" + "|".join(re.escape(e) for e in project.ENDINGS) + r")\b"
WRITES = re.compile(r"(\bsed\b[^|;&\n]*\s-i|\btee\b|\bcp\b|\bmv\b|\binstall\b|>\s*(?:\"[^\"\n]*|'[^'\n]*|[^\s\"'&|;]+)" + END + r"|write_text|\.write\(|open\([^)]*['\"][wax]b?\+?['\"]|Set-Content|Out-File|Add-Content|WriteAllText|\bgit\s+(apply|am)\b|\bpatch\b)")
SOURCE = re.compile(r"[\w./\\:$~{}-]*\w" + END)
# a path with a space in it stands in quotes
QUOTED = re.compile(r"\"([^\"\n]* [^\"\n]*\w" + END + r")\"|'([^'\n]* [^'\n]*\w" + END + ")'")
# a program that can write whatever its text says, but for the checks' own
PROGRAM = r"(?:^|[\s;&|(\"'])(?:[\w.\\/:~-]*[\\/])?(?:python[\d.]*|py|node|bun|deno|tsx|ts-node|perl|ruby)(?:\.exe)?[\"']?\s"
RUNS = re.compile(PROGRAM + r"(?![^\n;&|]*\b" + re.escape(os.path.basename(HERE)) + r"[\\/]\w+\.py)([^\n;&|]*)")
SCRIPT = re.compile(r"\"([^\"\n]*\.(?:py|js|mjs|cjs|ts|pl|rb))\"|'([^'\n]*\.(?:py|js|mjs|cjs|ts|pl|rb))'|([\w./\\:~-]+\.(?:py|js|mjs|cjs|ts|pl|rb)\b)")
# what is only run is not written: the script named as the program, and what a test runner is given
OPTIONS = r"\s*(?:-[XW]\s+\S+\s+|-(?!m\b|c\b|e\b)\S+\s+)*"
STARTED = re.compile("(" + PROGRAM + OPTIONS + ")(?:" + SCRIPT.pattern + ")")
TESTED = re.compile(PROGRAM + OPTIONS + r"-m\s+(?:pytest|unittest|mypy|flake8|pylint)\b[^\n;&|>]*")


def seen_dir(session):
    """One empty file per rule read: rules read at the same moment never overwrite each other's note."""
    d = os.path.join(tempfile.gettempdir(), "claude-code-lock" + build_turn.OF_USER, re.sub(r"[^\w-]", "_", session or "none"))
    os.makedirs(d, exist_ok=True)
    return d


def read_rules(session):
    return set(os.listdir(seen_dir(session)))


def note(session, names):
    for n in names:
        open(os.path.join(seen_dir(session), n), "w").close()


def forget(session):
    for n in read_rules(session):
        os.remove(os.path.join(seen_dir(session), n))


def root_of(path):
    """The checkout of this project a path lies in (the main folder or a worktree)."""
    d = os.path.abspath(path)
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return d if os.path.isdir(os.path.join(d, project.RULES_FOLDER)) or os.path.exists(os.path.join(d, os.path.basename(HERE), "code_lock.py")) else None
        up = os.path.dirname(d)
        if up == d:
            return None
        d = up


def rel(root, path):
    return os.path.relpath(path, root).replace("\\", "/")


def guarded(path):
    """A source file that ships; tests, the checks and build output are not locked."""
    root = root_of(os.path.dirname(path)) if path.endswith(tuple(project.ENDINGS)) else None
    return root is not None and project.is_source(rel(root, path))


def text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def missing_answers(doc, name=""):
    """The questions a document leaves open; every one when it has no review. A question that came later (project.SINCE) is not asked of a design whose
    name bears an earlier date."""
    day = re.match(r"\d{4}-\d\d-\d\d", os.path.basename(name))
    m = re.search(r"^## Design review\s*$(.*?)(?=^## |\Z)", doc, re.M | re.S)
    rows = {}
    for line in (m.group(1) if m else "").splitlines():
        cells = [c.strip(" *`") for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2:
            rows[cells[0].lower()] = cells[-1]
    return [q for q in QUESTIONS if len(rows.get(q, "")) < LEAST and not (day and day.group() < project.SINCE.get(q, ""))]


def designs(root):
    """The design documents: (name, text)."""
    specs = os.path.join(root, project.DESIGNS)
    return [(n, text(os.path.join(specs, n))) for n in sorted(os.listdir(specs)) if n.endswith("-design.md")] if os.path.isdir(specs) else []


def uncovered(root, path, docs=None):
    """Why no design covers the file, "" when one does. `docs`: the `designs`, read once by who asks about many files."""
    path, gaps = rel(root, path), []
    for n, doc in designs(root) if docs is None else docs:
        if project.names(doc, path):
            left = missing_answers(doc, n)
            if not left:
                return ""
            gaps.append(f"{n} leaves open: {', '.join(left)}")
    return "; ".join(gaps[-2:]) or f"no design document names {project.short(path)}"


def ask_git(root, *questions):
    """The lines git answers to each question, all asked at the same moment: beside a build each takes a second and more, and the hook has 20."""
    asked = [subprocess.Popen(["git", "-c", "core.quotepath=off", *q], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8", cwd=root) for q in questions]
    return [p.communicate()[0].splitlines() for p in asked]


def always(path):
    return bool(project.ALWAYS and project.ALWAYS.search("/" + path))


def need_designs(root, paths, adding):
    """Why a change of each file needs a design, "" for a small fix. Git is asked once for all of them."""
    known = {p: rel(root, p) for p in paths}
    ask = [r for r in known.values() if not always(r)]
    tree, differ = ask_git(root, ["ls-tree", "-r", "--name-only", "HEAD", "--", *ask], ["diff", "HEAD", "--numstat", "--no-renames", "--", *ask]) if ask else ([], [])
    old = {l.lower() for l in tree}
    lines = {}
    for l in differ:
        n, _, f = l.split("\t", 2)
        lines[f.lower()] = int(n) if n.isdigit() else 0
    out = {}
    for p, r in known.items():
        n = lines.get(r.lower(), 0) + adding
        # (new until it is committed, or a file would need a design for its first line only)
        out[p] = project.ALWAYS_SAYS if r not in ask else "a new file" if r.lower() not in old else f"{n} lines added: a feature, not a fix" if n > project.BIG else ""
    return out


def unplanned(root):
    """What the working tree holds that needs a design and has none, however it was written: (file, why it needs one, what is missing)."""
    differ, others = ask_git(root, ["diff", "HEAD", "--numstat", "--summary", "--no-renames", "--diff-filter=AM", "--", *project.FOLDERS],
                             ["ls-files", "--others", "--exclude-standard", "--", *project.FOLDERS])
    lines, new = {}, set(others)
    for l in differ:
        made = re.match(r" create mode \d+ (.*)", l)
        if made:
            new.add(made.group(1))
        elif "\t" in l:
            n, _, f = l.split("\t", 2)
            lines[f] = int(n) if n.isdigit() else 0
    out, docs = [], []
    for f in sorted(set(lines) | new):
        p = os.path.join(root, f).replace("\\", "/")
        if not guarded(p):
            continue
        needs = project.ALWAYS_SAYS if always(f) else "a new file" if f in new else f"{lines[f]} lines added: a feature, not a fix" if lines[f] > project.BIG else ""
        docs = docs or (designs(root) if needs else [])
        why = uncovered(root, p, docs) if needs else ""
        if why:
            out.append((p, needs, why))
    return out


def unread(session):
    """(A rule that is listed and is not there stays unread: a missing rule locks, it does not open.)"""
    seen = read_rules(session)
    return [r for r in RULES if r not in seen]


def refusal(root, session, files, adding):
    out = []
    left = unread(session)
    if left:
        out.append(f"Read these in full first ({project.RULES_FOLDER}/): " + ", ".join(left) + ".")
    wanted = need_designs(root, files, adding)
    docs = designs(root) if any(wanted.values()) else []
    for f, needs in wanted.items():
        why = uncovered(root, f, docs) if needs else ""
        if why:
            out.append(f"{project.short(rel(root, f))} ({needs}): {why}. Write the design first: {project.DESIGNS}/<date>-<name>-design.md with its \"## Design review\", "
                       f"checked by someone other than its writer.")
    return out


def is_test(path):
    """A test of this project: it names the files it is about without writing them."""
    root = root_of(os.path.dirname(path))
    return bool(root) and project.EXEMPT.search(rel(root, path)) is not None


def shell_files(cmd, cwd):
    """The source files a command that writes, or may, speaks of, as paths."""
    # what the command itself puts in a variable is read where it stands
    for name, value in re.findall(r"(?:^|[\s;&])(\w+)=[\"']?([^\s;&'\"$]+)", cmd):
        cmd = re.sub(r"\$(?:%s\b|\{%s\})" % (name, name), lambda _: value, cmd)
    if not RUNS.search(cmd) and not WRITES.search(cmd):
        return None
    base = build_turn.start_of(cmd, cwd)

    def place(p):
        return build_turn.path_at(p, base)

    def scripts(c):
        return {place("".join(s)) for r in RUNS.finditer(c) for s in SCRIPT.findall(r.group(1))}
    # a saved script says what it changes in its own text
    tested, cmd = "\n".join(TESTED.findall(cmd)), TESTED.sub(" ", cmd)
    read = scripts(cmd) | {s for s in scripts(tested) if not is_test(s)}
    cmd = STARTED.sub(r"\1", cmd) + "".join("\n" + text(s) for s in sorted(read))
    # a path may be put together from a folder and a name
    folders = {"".join(f) for f in re.findall(r"\"([^\"\n]+/)\"|'([^'\n]+/)'", cmd)}
    out = set()
    for s in SOURCE.findall(cmd) + ["".join(q) for q in QUOTED.findall(cmd)]:
        if "$" in s or "{" in s or "*" in s:
            continue
        written = re.search(r"(>\s*[\"']?%s|open\(\s*[\"']%s[\"']\s*,\s*[\"'][wax])" % (re.escape(s), re.escape(s)), cmd)
        for p in [place(s), *(place(f + s) for f in folders)]:
            if guarded(p) and (os.path.exists(p) or (written and p == place(s))):
                out.add(p)
    return sorted(out)


def saw(call, session):
    """Notes a rule file that was read in full."""
    inp, got = call.get("tool_input") or {}, set()
    if call.get("tool_name") == "Read":
        p = str(inp.get("file_path", "")).replace("\\", "/")
        if f"/{project.RULES_FOLDER}/" in p and not inp.get("offset") and not inp.get("limit"):
            got.add(p.rsplit("/", 1)[-1])
    else:
        # (printed whole: not into a filter, not into a file)
        for part in re.split(r"[;\n]|&&|\|\|", str(inp.get("command", ""))):
            if re.match(r"\s*(cat|Get-Content)\b", part) and "|" not in part and ">" not in part:
                got |= {r for r in RULES if re.search(re.escape(os.path.basename(project.RULES_FOLDER)) + r"[\\/]" + re.escape(r), part)}
    note(session, got & set(RULES))


def tell(event):
    """How work is done here, for a session or an agent that starts."""
    told = text(os.path.join(os.path.dirname(HERE), project.WORKFLOW))
    if told:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": told}}))
    return 0


def deny(why):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}))
    return 0


def queue_refusal(cmd, cwd):
    """Why a command breaks "one build at a time, one branch at a time", "" when it does not."""
    around = build_turn.goes_around(cmd, cwd)
    if around:
        return (f"One build at a time on this machine ({project.WORKFLOW}): \"{around}\" goes around the queue. "
                f"Run it as `python -I <checkout>/{os.path.basename(HERE)}/build_turn.py <the command>`, or put that in the script.")
    return one_branch.refusal(cmd, cwd) or landing.refusal(cmd, cwd)


def main():
    call = json.load(sys.stdin)
    event, session = call.get("hook_event_name", ""), "-".join(filter(None, [call.get("session_id"), call.get("agent_id")]))
    if event in ("PostCompact", "SessionStart"):
        # a summary is not the rule: what was read before it counts no longer
        if event == "PostCompact" or call.get("source") in ("startup", "clear", "compact"):
            forget(session)
        return tell(event) if event == "SessionStart" else 0
    if event == "SubagentStart":
        return tell(event)
    if event == "PostToolUse":
        saw(call, session)
        return 0
    inp, cwd, adding = call.get("tool_input") or {}, call.get("cwd") or os.getcwd(), 0
    if call.get("tool_name") in ("Bash", "PowerShell"):
        why = queue_refusal(str(inp.get("command", "")), cwd)
        if why:
            return deny(why)
        cmd = str(inp.get("command", ""))
        if "build_turn.py" in cmd and root_of(cwd):
            left = unplanned(root_of(cwd))
            if left:
                return deny(f"No build of code without its design ({project.RULES_FOLDER}/design-review.md); it was changed without the lock seeing it.\n"
                            + "\n".join(f"{project.short(rel(root_of(cwd), p))} ({needs}): {why}." for p, needs, why in left))
        files = shell_files(cmd, cwd)
    else:
        p = os.path.abspath(os.path.join(cwd, str(inp.get("file_path") or inp.get("notebook_path") or ""))).replace("\\", "/")
        files = [p] if guarded(p) else None
        adding = max(0, str(inp.get("new_string", "")).count("\n") - str(inp.get("old_string", "")).count("\n"))
    if not files:
        return 0
    root = root_of(os.path.dirname(files[0]))
    why = refusal(root, session, files, adding) if root else []
    if why:
        return deny(f"The code is locked ({project.RULES_FOLDER}/design-review.md).\n" + "\n".join(why))
    return 0


if __name__ == "__main__":
    sys.exit(main())
