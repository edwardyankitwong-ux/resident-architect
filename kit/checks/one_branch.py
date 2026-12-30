"""One branch at a time: every worktree compiles everything again in its own folder, and unfinished branches drift apart.

Refuses `git worktree add` while MOST branches are unfinished: worktrees worked on in the last DAYS days that hold uncommitted changes or
commits that are not on the main branch. MOST is two, one for each of two sessions; older ones are parked work and do not count.
"""
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project  # noqa: E402

MAIN, MOST, DAYS = project.MAIN, 2, 2


def git(cwd, *args):
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=cwd)


def unfinished(root):
    """The worktrees beside the main one that are being worked on: their folder names."""
    out = []
    paths = [l[9:] for l in git(root, "worktree", "list", "--porcelain").stdout.splitlines() if l.startswith("worktree ")]
    for p in paths[1:]:
        where = git(p, "rev-parse", "--absolute-git-dir").stdout.strip()
        index = os.path.join(where, "index")
        if not where or not os.path.exists(index) or time.time() - os.path.getmtime(index) > DAYS * 86400:
            continue
        if git(p, "merge-base", "--is-ancestor", "HEAD", MAIN).returncode or git(p, "--no-optional-locks", "status", "--porcelain", "-uno").stdout.strip():
            out.append(os.path.basename(p))
    return out


def refusal(cmd, cwd):
    """Why a command may not open another worktree now, "" when it may (or opens none)."""
    if not re.search(r"\bgit\b[^|;&\n]*\bworktree\s+add\b", re.sub(r"'[^']*'", " ", cmd)):
        return ""
    left = unfinished(cwd)
    if len(left) < MOST:
        return ""
    return f"Finish a branch first (one at a time, {project.WORKFLOW}): {', '.join(left)} are not merged into {MAIN} or hold uncommitted changes."
