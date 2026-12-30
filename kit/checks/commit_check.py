"""Before a commit: a new source file needs its checked design, a change of a check its tests, and the project's own quick check has to pass.

Called by the git hook pre-commit; by hand: python -I <this folder>/commit_check.py. What it runs stands in project.py (CHECK).
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_turn  # noqa: E402
import design_gate  # noqa: E402
import project  # noqa: E402


def git(root, *a):
    return subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=root).stdout


def checks_tested(root, files):
    here = os.path.relpath(HERE, root).replace("\\", "/")
    if not any(f.startswith(here + "/") and f.endswith(".py") for f in files):
        return True
    # (the hook's own git variables would point the tests' throwaway repositories at this one)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    tests = sorted(n for n in os.listdir(HERE) if re.match(r"test_\w+\.py$", n))
    runs = [(n, subprocess.Popen([sys.executable, "-I", os.path.join(HERE, n)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, env=env, cwd=root)) for n in tests]
    ok = True
    for n, r in runs:
        said = r.communicate()[1]
        if r.returncode:
            ok = False
            sys.stderr.write(f"{here}/{n} fails:\n{said[-3000:]}\n")
    return ok


def run(root, commands, what):
    """Runs the project's commands in the machine's one build turn; the first that fails ends it."""
    with build_turn.turn(what):
        for c in commands:
            r = subprocess.run(c, shell=True, cwd=root)
            if r.returncode:
                sys.stderr.write(f"\nRefused: `{c}` fails.\n")
                return r.returncode
    return 0


def main():
    root = git(os.getcwd(), "rev-parse", "--show-toplevel").strip()
    files = [l for l in git(root, "diff", "--cached", "--name-only", "--diff-filter=ACMR").splitlines() if l]
    left = design_gate.main(root)
    if left:
        sys.stderr.write("\nNew code without a checked design:\n" + "".join(f"  {u}\n" for u in left))
        return 1
    if not checks_tested(root, files):
        return 1
    source = [f for f in files if project.is_source(f)]
    branch = git(root, "symbolic-ref", "-q", "--short", "HEAD").strip()
    merging = os.path.exists(os.path.join(root, git(root, "rev-parse", "--git-path", "MERGE_HEAD").strip()))
    if source and branch == project.MAIN and not merging and git(root, "rev-parse", "-q", "--verify", "HEAD").strip():
        sys.stderr.write(f"Source code is committed on a branch and lands on {project.MAIN} through landing.py, which runs the whole suite.\n")
        return 1
    return run(root, project.CHECK, "the check before a commit") if source else 0


if __name__ == "__main__":
    sys.exit(main())
