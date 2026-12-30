"""The way onto the main branch: everything committed, the main branch merged in, the project's whole suite passed on exactly that code.

    python -I <this folder>/landing.py        in the branch's own worktree or checkout

What passed is remembered by the code's content (in the repository's git folder), so a repeat runs nothing twice. A merge by hand of code that has not passed is
refused by the lock (`refusal`).
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_turn  # noqa: E402
import project  # noqa: E402


def git(cwd, *args):
    return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd)


def said(cwd, *args):
    return git(cwd, *args).stdout.strip()


def notes(cwd):
    return os.path.join(said(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir"), "guardrails-passed.txt")


def passed(cwd, ref):
    try:
        with open(notes(cwd), encoding="utf-8") as f:
            return said(cwd, "rev-parse", ref + "^{tree}") in f.read().split()
    except OSError:
        return False


def not_ready(cwd):
    if said(cwd, "status", "--porcelain", "-uno"):
        return "commit everything first: what is tested is what is committed"
    if git(cwd, "merge-base", "--is-ancestor", project.MAIN, "HEAD").returncode:
        return f"merge {project.MAIN} into this branch first: the suite runs on what {project.MAIN} will be"
    return ""


def place_of_main(cwd):
    path = ""
    for line in said(cwd, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            path = line[9:]
        if line == f"branch refs/heads/{project.MAIN}":
            return path
    return ""


def refusal(cmd, cwd):
    """Why a command may not merge into the main branch, "" when it may (or merges nothing there)."""
    parts = [[]]
    for w in re.findall(r"\"[^\"]*\"|'[^']*'|&&|\|\||[;\n|]|[^\s;|&\"']+", cmd):
        if w in ("&&", "||", ";", "\n", "|"):
            parts.append([])
        else:
            parts[-1].append(w.strip("\"'"))
    for words in parts:
        if words[:1] == ["cd"] and len(words) > 1:
            cwd = build_turn.path_at(words[1], cwd)
        if words[:1] != ["git"] or "merge" not in words or {"--abort", "--continue", "--quit"} & set(words):
            continue
        here = build_turn.path_at(words[words.index("-C") + 1], cwd) if "-C" in words[:-1] else cwd
        if not os.path.isdir(here) or said(here, "rev-parse", "--abbrev-ref", "HEAD") != project.MAIN:
            continue
        for ref in [w for w in words[words.index("merge") + 1:] if not w.startswith("-")]:
            if git(here, "rev-parse", "-q", "--verify", ref + "^{commit}").returncode == 0 and not passed(here, ref):
                return f"The whole suite has not passed on {ref}'s code. Land it from its own branch: python -I {os.path.join(HERE, 'landing.py')}"
    return ""


def main():
    import commit_check
    cwd = said(os.getcwd(), "rev-parse", "--show-toplevel")
    why = not_ready(cwd)
    if not why and said(cwd, "symbolic-ref", "-q", "--short", "HEAD") == project.MAIN:
        why = f"this is {project.MAIN} itself: land a branch"
    if not why and not project.EVERYTHING:
        why = "no command tests everything yet: name it in EVERYTHING in project.py. Nothing lands untested"
    if why:
        print(why, file=sys.stderr)
        return 1
    if not passed(cwd, "HEAD"):
        code = commit_check.run(cwd, project.EVERYTHING, "a landing")
        if code:
            return code
        why = not_ready(cwd)  # (nothing may have moved meanwhile)
        if why:
            print(why, file=sys.stderr)
            return 1
        with open(notes(cwd), "a", encoding="utf-8") as f:
            f.write(said(cwd, "rev-parse", "HEAD^{tree}") + "\n")
    head, there = said(cwd, "rev-parse", "HEAD"), place_of_main(cwd)
    r = git(there, "merge", "--ff-only", head) if there else git(cwd, "branch", "-f", project.MAIN, head)
    print(f"Landed on {project.MAIN}: {head[:10]}" if r.returncode == 0 else r.stderr)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
