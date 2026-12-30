"""The build queue: `python -I <this folder>/test_build_turn.py`."""
import os
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_turn as g  # noqa: E402

TOOL = os.path.join(HERE, "build_turn.py")
NOTE = "import sys,time; f=open(sys.argv[1],'a'); f.write('in '+sys.argv[2]+'\\n'); f.flush(); time.sleep(float(sys.argv[3])); f.write('out '+sys.argv[2]+'\\n')"


class Turn(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.log = os.path.join(self.dir.name, "log")
        self.env = {k: v for k, v in os.environ.items() if k != g.HELD} | {g.HELD + "_FILE": os.path.join(self.dir.name, "turn")}

    def tearDown(self):
        self.dir.cleanup()

    def start(self, name, secs, *lane):
        return subprocess.Popen([sys.executable, "-I", TOOL, *lane, sys.executable, "-c", NOTE, self.log, name, str(secs)], env=self.env, stderr=subprocess.DEVNULL)

    def lines(self):
        return open(self.log).read().split("\n")[:-1] if os.path.exists(self.log) else []

    def until_in(self, name):
        while f"in {name}" not in self.lines():
            time.sleep(0.05)

    def test_two_builds_never_run_together(self):
        a = self.start("a", 1.5)
        self.until_in("a")
        b = self.start("b", 0)
        self.assertEqual((a.wait(30), b.wait(30)), (0, 0))
        self.assertEqual(self.lines(), ["in a", "out a", "in b", "out b"])

    def test_a_small_fix_goes_before_what_waits(self):
        a = self.start("a", 4)
        self.until_in("a")
        b, c = self.start("b", 0), None
        time.sleep(1)
        c = self.start("c", 0, "first")
        self.assertEqual([p.wait(30) for p in (a, b, c)], [0, 0, 0])
        self.assertEqual(self.lines(), ["in a", "out a", "in c", "out c", "in b", "out b"])

    def test_a_stopped_build_frees_the_turn_and_does_not_run_on(self):
        a = self.start("a", 3)
        self.until_in("a")
        a.kill()
        self.assertEqual(self.start("b", 4).wait(30), 0)
        self.assertEqual(self.lines(), ["in a", "in b", "out b"])

    def test_a_build_inside_a_turn_runs_and_the_exit_code_comes_back(self):
        r = subprocess.run([sys.executable, "-I", TOOL, sys.executable, "-I", TOOL, sys.executable, "-c", "import sys; sys.exit(7)"], env=self.env, timeout=30)
        self.assertEqual(r.returncode, 7)


class Paths(unittest.TestCase):
    def test_the_folder_a_command_goes_to_may_have_a_space(self):
        base = os.path.abspath("x").replace("\\", "/")
        for cmd in ['cd "my shop" && make', "cd 'my shop' && make", "cd my\\ shop && make"]:
            self.assertEqual(g.start_of(cmd, base), base + "/my shop", cmd)
        self.assertEqual(g.start_of("make", base), base)

    @unittest.skipUnless(os.name == "nt", "only Windows has .cmd files")
    def test_a_cmd_file_is_started_by_its_short_name(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "buildit.cmd"), "w") as f:
                f.write("@exit /b 5\n")
            env = {k: v for k, v in os.environ.items() if k != g.HELD} | {g.HELD + "_FILE": os.path.join(d, "turn"), "PATH": d + os.pathsep + os.environ["PATH"]}
            self.assertEqual(subprocess.run([sys.executable, "-I", TOOL, "buildit"], env=env, stderr=subprocess.DEVNULL).returncode, 5)


if __name__ == "__main__":
    unittest.main()
