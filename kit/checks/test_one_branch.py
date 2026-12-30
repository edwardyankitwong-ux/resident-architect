"""One branch at a time: `python -I <this folder>/test_one_branch.py`."""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import one_branch as g  # noqa: E402


class Branches(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = os.path.join(self.dir.name, "main")
        os.makedirs(self.root)
        self.git("init", "-q", "-b", g.MAIN)
        self.commit(self.root, "a")

    def tearDown(self):
        self.dir.cleanup()

    def git(self, *a, cwd=None):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", *a], cwd=cwd or self.root, check=True, capture_output=True)

    def commit(self, cwd, name):
        open(os.path.join(cwd, name), "w").close()
        self.git("add", name, cwd=cwd)
        self.git("commit", "-q", "-m", name, cwd=cwd)

    def tree(self, name):
        p = os.path.join(self.dir.name, name)
        self.git("worktree", "add", "-q", "-b", name, p)
        return p

    def test_a_third_unfinished_branch_is_refused(self):
        add = "cd x && git worktree add -b c ../c"
        self.commit(self.tree("one"), "b")
        self.tree("merged")
        self.assertEqual(g.refusal(add, self.root), "")
        two = self.tree("two")
        with open(os.path.join(two, "a"), "w") as f:
            f.write("not committed")
        self.assertIn("one, two", g.refusal(add, self.root))
        self.assertEqual(g.refusal("git worktree list", self.root), "")
        # merged: finished
        self.git("merge", "-q", "one")
        self.assertEqual(g.refusal(add, self.root), "")

    def test_parked_work_does_not_count(self):
        for n in ("one", "two"):
            p = self.tree(n)
            self.commit(p, "b" + n)
            index = os.path.join(self.root, ".git", "worktrees", n, "index")
            os.utime(index, (1, 1))
        self.assertEqual(g.unfinished(self.root), [])


if __name__ == "__main__":
    unittest.main()
