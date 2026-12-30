"""No new source file without a written, checked design review.

A commit that adds a source file is refused unless a design document names it and answers every question of its "## Design review" table. A file that only
moved is listed in the project's list of moves (project.MOVES) and passes. Called by the check before a commit; code_lock.py refuses the same thing while the
code is written. The questions stand in project.py.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project  # noqa: E402
from code_lock import missing_answers  # noqa: E402
from project import QUESTIONS  # noqa: E402


def judge(added, docs, moves):
    """What is wrong with a commit that adds `added`: `docs` is {name: text}, `moves` the text of the list of moves."""
    moved = {l.split("<-")[0].strip() for l in moves.splitlines() if "<-" in l and not l.startswith("#")}
    out = []
    for f in filter(project.is_source, added):
        if moved and project.key(f) in moved:
            continue
        naming = [d for d, t in docs.items() if project.names(t, f)]
        if not naming:
            out.append(f"{f}: no design document names it. Write {project.DESIGNS}/<date>-<name>-design.md with a \"## Design review\" and name {project.short(f)} there.")
        elif all(missing_answers(docs[d], d) for d in naming):
            gaps = "; ".join(f"{q} ({QUESTIONS[q]})" for q in missing_answers(docs[naming[0]], naming[0]))
            out.append(f"{f}: the design review in {naming[0]} does not answer: {gaps}")
    return out


def main(root):
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=root).stdout
    added = [l.strip() for l in git("diff", "--cached", "-M", "--name-only", "--diff-filter=A").splitlines() if l.strip()]
    if not git("rev-parse", "-q", "--verify", "HEAD").strip():
        return []  # (the first commit of a repository brings in what was there before)
    if os.path.exists(git("rev-parse", "--git-path", "MERGE_HEAD").strip() or "-") or not any(map(project.is_source, added)):
        return []  # (a merge brings in files that were judged when they were committed)
    names = [n.strip() for n in git("ls-files", f"{project.DESIGNS}/*-design.md").splitlines()]
    # what the commit holds, not what lies in the folder
    return judge(added, {n: git("show", f":{n}") for n in names}, git("show", f":{project.MOVES}") if project.MOVES else "")
