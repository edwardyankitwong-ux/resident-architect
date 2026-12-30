"""Puts the guardrails into a project: the checks, the rules and the hooks. Shows what it would do; writes with --write.

    python -I setup.py <project folder> [--folders src,lib] --endings .py,.ts [--main main] --check "ruff check ." --everything "pytest" [--no-code-yet] [--always "/payments/|/migrations/"] [--builds "cargo|make"] [--keep-going] [--tasks docs/TASKS.md] [--git-hook] [--write]

Nothing that is there is written over: a rule, a value file or a hook of the project's own stays, and is named in the list. The checks themselves are renewed each time, and a value
they have come to need is added below the project's own. To renew them, the project folder alone is enough.
"""
import argparse
import ast
import json
import os
import re
import subprocess
import sys

KIT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "kit")
CHECKS = "_guardrails"
PLACES = ("PreToolUse", "PostToolUse", "PostCompact", "SessionStart", "SubagentStart")


def folders(names):
    """The folders as git names them: from the root, with /, without ./ and a / at the end. "." is the whole project."""
    out = [re.sub(r"^(\./)+|/+$", "", w.strip().replace("\\", "/")) or "." for w in names.split(",") if w.strip()]
    return ["."] if "." in out else out


def task_file(name):
    """The task list as a path from the root. One outside the project would be somebody's other file, and the checks' own tests write and delete theirs by this name."""
    path = re.sub(r"^(\./)+", "", name.strip().replace("\\", "/"))
    if not path or path[0] in "/~" or path[-1] == "/" or ":" in path or ".." in path.split("/"):
        sys.exit(f"--tasks {name!r}: the task list is a file inside the project, such as docs/TASKS.md")
    return path


def read(text):
    """What a value file says."""
    space = {"__file__": "project.py"}
    exec(compile(text, "project.py", "exec"), space)
    return space


def source(root, space):
    """The files of the project that a value file calls source code."""
    listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True, text=True, encoding="utf-8", cwd=root).stdout
    return [f for f in listed.split("\0") if f and space["is_source"](f)]


def values(text, a):
    """The project's value file from the example."""
    words = lambda s: [w.strip() for w in s.split(",") if w.strip()]
    for name, value in [("FOLDERS", folders(a.folders or "src")), ("ENDINGS", ["." + w.lstrip(".") for w in words(a.endings or "")]), ("MAIN", a.main or "main"), ("CHECK", a.check),
                        ("EVERYTHING", a.everything), ("TASKS", task_file("docs/TASKS.md" if a.tasks is None else a.tasks))]:
        text = re.sub(rf"^{name} = .*$", lambda _: f"{name} = {value!r}", text, flags=re.M)
    if a.always:
        re.compile(a.always)
        text = re.sub(r"^ALWAYS = .*$", lambda _: f"ALWAYS = re.compile({a.always!r})", text, flags=re.M)
    if a.builds:
        re.compile(a.builds)
        text = re.sub(r"^BUILD_COMMANDS = .*$", lambda _: f"BUILD_COMMANDS = {a.builds!r}", text, flags=re.M)
    return text


def lacking(own, example):
    """What the example has and a project's own value file does not: (its names, the lines to add, each with its comment)."""
    have, lines, names, out = set(read(own)), example.split("\n"), [], []
    for part in ast.parse(example).body:
        name = part.name if isinstance(part, ast.FunctionDef) else part.targets[0].id if isinstance(part, ast.Assign) else ""
        if not name or name in have:
            continue
        first = part.lineno - 1
        while first and lines[first - 1].startswith("#"):
            first -= 1
        names.append(name)
        out.append("\n".join(lines[first:part.end_lineno]))
    return names, "\n".join(out)


def differing(own, example, a):
    """The answers given now that a project's own value file has otherwise: (name, what the file says)."""
    given = {"FOLDERS": a.folders, "ENDINGS": a.endings, "MAIN": a.main, "ALWAYS": a.always, "BUILD_COMMANDS": a.builds, "CHECK": a.check, "EVERYTHING": a.everything, "TASKS": a.tasks}
    plain = lambda v: getattr(v, "pattern", v)
    return [(n, plain(own.get(n))) for n, said in given.items() if said and plain(own.get(n)) != plain(example[n])]


def by_python(what, code):
    """The shell line that runs a check with the Python the machine has: the hooks are shared, and a name may be missing, old, or Windows' link to its shop."""
    old = "import sys; sys.exit(sys.version_info < (3, 10))"
    return f'for p in python3 python py ""; do [ -z "$p" ] || "$p" -c "{old}" 2>/dev/null && break; done; "${{p:-python3}}" -I "{what}" || exit {code}'


def with_hooks(settings, command, places=PLACES):
    """The project's settings with a check's hooks; the ones that are there stay. Unchanged when the check is there already."""
    out = json.loads(json.dumps(settings))
    hooks = out.setdefault("hooks", {})
    for place in places:
        rows = hooks.setdefault(place, [])
        if any(CHECKS in h.get("command", "") for r in rows for h in r.get("hooks", [])):
            continue
        hook = {"type": "command", "command": command, "timeout": 20}
        row = {"hooks": [hook]}
        if place == "PreToolUse":
            row["matcher"] = "Edit|Write|NotebookEdit|Bash|PowerShell"
            hook |= {"onFailure": "block", "statusMessage": "Checking the guardrails"}
        elif place == "PostToolUse":
            row["matcher"] = "Read|Bash|PowerShell"
        rows.append(row)
    return out


def settings_of(root):
    """The project's settings for Claude Code; {} where it has none."""
    place = os.path.join(root, ".claude", "settings.json")
    if not os.path.exists(place):
        return {}
    try:
        with open(place, encoding="utf-8-sig") as f:
            return json.load(f)
    except ValueError as e:
        sys.exit(f".claude/settings.json is no plain JSON ({e}); a comment in it, perhaps. Nothing was written.")


def text_of(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def plan(root, a):
    """What there is to do: (path from the root, new text or None when it stays, why it stays)."""
    out = []
    for n in sorted(os.listdir(os.path.join(KIT, "checks"))):
        if n.endswith(".py") and n != "project.example.py":
            out.append((f"{CHECKS}/{n}", text_of(os.path.join(KIT, "checks", n)), ""))
    out.append((f"{CHECKS}/.gitignore", "__pycache__/\n", ""))
    out.append((f"{CHECKS}/LICENSE", text_of(os.path.join(os.path.dirname(KIT), "LICENSE")), ""))
    example, mine = values(text_of(os.path.join(KIT, "checks", "project.example.py")), a), os.path.join(root, CHECKS, "project.py")
    names, more = lacking(text_of(mine), example) if os.path.exists(mine) else ([], "")
    if names:
        out.append((f"{CHECKS}/project.py", f"{text_of(mine)}\n{more}\n", f"adds {', '.join(names)}; the project's own answers stay"))
    own = [] if names else [(f"{CHECKS}/project.py", example)]
    own += [(f"docs/rules/{n}", text_of(os.path.join(KIT, "rules", n))) for n in sorted(os.listdir(os.path.join(KIT, "rules")))]
    if a.keep_going:
        own.append((task_file(read(text_of(mine) + "\n" + more if os.path.exists(mine) else example)["TASKS"]), "# Open tasks\n\nOne line for each task the user asked for, ticked when it is done.\n"))
    for path, text in own:
        there = os.path.exists(os.path.join(root, path))
        out.append((path, None if there else text, "the project's own stays" if there else ""))
    now = settings_of(root)
    then = with_hooks(now, by_python(f"$CLAUDE_PROJECT_DIR/{CHECKS}/code_lock.py", 2))
    if a.keep_going:
        then = with_hooks(then, by_python(f"$CLAUDE_PROJECT_DIR/{CHECKS}/keep_going.py", 0), ("Stop",))
    out.append((".claude/settings.json", None if then == now else json.dumps(then, indent=2, ensure_ascii=False) + "\n", "the hooks are there" if then == now else ""))
    return out


def git_hook(root):
    """(path, text) of the git hook to write; (None, the line to add by hand) where the project has one or a hook manager."""
    line = by_python(f"$(git rev-parse --show-toplevel)/{CHECKS}/commit_check.py", 1)
    git = lambda *q: subprocess.run(["git", *q], capture_output=True, text=True, cwd=root).stdout.strip()
    folder = git("rev-parse", "--git-path", "hooks")
    managed = git("config", "core.hooksPath") or any(os.path.exists(os.path.join(root, n)) for n in (".husky", "lefthook.yml", "lefthook.yaml", ".lefthook.yml", ".pre-commit-config.yaml"))
    path = os.path.join(root, folder, "pre-commit")
    if not folder or managed or os.path.exists(path):
        return None, line
    return path, f"#!/bin/sh\n{line}\n"


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project")
    p.add_argument("--folders", help="src where none is given")
    p.add_argument("--endings", help="needed the first time")
    p.add_argument("--main", help="main where none is given")
    p.add_argument("--always", default="")
    p.add_argument("--builds", default="")
    p.add_argument("--check", action="append", default=[])
    p.add_argument("--everything", action="append", default=[])
    p.add_argument("--keep-going", action="store_true")
    p.add_argument("--tasks", help="docs/TASKS.md where none is given")
    p.add_argument("--git-hook", action="store_true")
    p.add_argument("--no-code-yet", action="store_true")
    p.add_argument("--write", action="store_true")
    a = p.parse_args(argv)
    root = os.path.abspath(a.project)
    if not os.path.exists(os.path.join(root, ".git")):
        sys.exit(f"{root} is not the root of a git repository")
    mine = os.path.join(root, CHECKS, "project.py")
    if not os.path.exists(mine) and not a.endings:
        sys.exit("--endings: which files are source code, such as .py or .ts,.tsx?")
    todo = plan(root, a)
    if os.path.isdir(os.path.join(root, task_file(a.tasks or "docs/TASKS.md"))):
        sys.exit(f"--tasks {a.tasks!r} is a folder; the task list is a file")
    if os.path.exists(mine):
        added = next((why for path, _, why in todo if path == f"{CHECKS}/project.py"), "")
        for name, value in differing(read(text_of(mine)), read(values(text_of(os.path.join(KIT, "checks", "project.example.py")), a)), a):
            if name + "," in added or name + ";" in added:
                continue
            said = f"{CHECKS}/project.py says {name} = {value!r}; change it there"
            if name == "TASKS":
                sys.exit(said + " first. Nothing was written.")
            print(said)
    now = next(text for path, text, _ in todo if path == f"{CHECKS}/project.py") or text_of(os.path.join(root, CHECKS, "project.py"))
    now = read(now)
    held = source(root, now)
    print(f"{len(held)} files count as source code" + (f": {', '.join(held[:3])}{' ...' if len(held) > 3 else ''}" if held else ""))
    if not held and not a.no_code_yet:
        sys.exit("The lock would hold nothing: look at --folders and --endings (or say --no-code-yet).")
    if not now["EVERYTHING"]:
        print("No command tests everything (--everything): nothing can land through landing.py until project.py names one.")
    for path, text, why in todo:
        print(f"{'stays ' if text is None else 'writes'}  {path}{'  (' + why + ')' if why else ''}")
        if a.write and text is not None:
            full = os.path.join(root, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
    if not a.keep_going:
        print("no-stopping check: " + ("is on" if f"{CHECKS}/keep_going.py" in json.dumps(settings_of(root)) else "not asked for (--keep-going)"))
    path, text = git_hook(root)
    if path is None:
        print(f"git hook: there is one, or a hook manager. Add this line to it by hand:\n    {text}")
    elif a.git_hook:
        print("writes  the git hook pre-commit")
        if a.write:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            os.chmod(path, 0o755)
    else:
        print("git hook: not asked for (--git-hook)")
    if not a.write:
        print("\nNothing was written. Run it again with --write.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
