"""No idle end of a turn: `python -I <this folder>/test_keep_going.py`."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import keep_going as k  # noqa: E402

LIST = """# Open tasks

- [x] done
- [ ] **First thing** (user: "do it"): more
      words about it.
- [ ] second. WAITS: user, which colour
- [ ] ON HOLD (user) third
- [ ] **A round of three**
      - [x] one
      - [ ] two. WAITS: 2032-01-05, the answer
- [ ] WAITS: user, whether at all: a parent
      - [ ] its part
"""


def inside(name):
    """These tests write and delete the task list of a throwaway project: a name that leads out of it would be somebody's real list."""
    return not (os.path.isabs(name) or name.startswith("/") or ":" in name or ".." in name.replace("\\", "/").split("/"))


class OpenTasks(unittest.TestCase):
    def test_any_kind_of_list_is_read(self):
        for sign in ("-", "*", "+", "1.", "12)"):
            self.assertEqual(k.can_go_on(f"{sign} [x] a\n{sign} [ ] b\n"), ["b"], sign)

    def test_what_waits_is_not_open_and_a_part_waits_with_its_whole(self):
        self.assertEqual(k.can_go_on(LIST), ['First thing (user: "do it"): more words about it.'])

    def test_a_whole_is_open_while_one_part_is(self):
        self.assertEqual(k.can_go_on(LIST.replace("two. WAITS: 2032-01-05, the answer", "two")), ['First thing (user: "do it"): more words about it.', "two"])

    def test_the_mark_on_a_later_line_of_the_task_counts(self):
        self.assertEqual(k.can_go_on("- [ ] a\n      more\n      WAITS: user, yes or no\n- [ ] b\n"), ["b"])

    def test_a_date_that_has_come_waits_no_longer(self):
        text = "- [ ] a. WAITS: 2031-12-30, the reply\n"
        self.assertEqual((k.can_go_on(text, "2031-12-29"), len(k.can_go_on(text, "2031-12-30"))), ([], 1))

    def test_a_time_of_day_may_follow_the_date(self):
        text = "- [ ] a. WAITS: 2031-12-29 15:30, the call\n"
        self.assertEqual([len(k.can_go_on(text, now)) for now in ("2031-12-29 12:00", "2031-12-29 15:30", "2031-12-30 01:00")], [0, 1, 1])

    def test_a_mark_that_says_nobody_and_no_day_hides_nothing(self):
        for odd in ("WAITS: later", "WAITS: 30 December, x", "WAITS: 2031-1-5, x", "the parts that were ON HOLD are built", "WAITS: users"):
            self.assertEqual(len(k.can_go_on(f"- [ ] a. {odd}\n")), 1, odd)
        self.assertEqual(k.can_go_on("- [ ] a. WAITS: the next change of Style\n"), [])

    def test_a_pause_the_user_asked_for_stops_everything(self):
        self.assertEqual(k.can_go_on('PAUSED: "pause everything"\n' + LIST), [])


class Turns(unittest.TestCase):
    def setUp(self):
        self.assertTrue(inside(k.project.TASKS), "TASKS in project.py has to lie in the project")
        self.dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = self.dir.name
        os.makedirs(os.path.join(self.root, ".git"))
        os.makedirs(os.path.join(self.root, os.path.dirname(k.project.TASKS)), exist_ok=True)
        os.makedirs(os.path.join(self.root, k.project.RULES_FOLDER), exist_ok=True)
        self.write(k.project.TASKS, LIST)
        self.write("t.jsonl", '{"input":{"command":"cd x && git commit -q -F -"}}\n')

    def tearDown(self):
        self.dir.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.root, name), "w", encoding="utf-8") as f:
            f.write(text)

    def end(self, **more):
        call = {"hook_event_name": "Stop", "cwd": self.root, "transcript_path": os.path.join(self.root, "t.jsonl"), "background_tasks": [], "session_crons": [], **more}
        r = subprocess.run([sys.executable, "-I", os.path.join(k.HERE, "keep_going.py")], input=json.dumps(call), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        return json.loads(r.stdout) if r.stdout.strip() else {}

    def test_an_idle_end_is_refused_and_names_the_next_task(self):
        said = self.end()
        self.assertEqual(said["decision"], "block")
        self.assertIn("First thing", said["reason"])
        self.assertNotIn("second", said["reason"])

    def test_something_that_runs_lets_it_end(self):
        self.assertEqual(self.end(background_tasks=[{"id": "b1", "type": "shell", "status": "running", "description": "tests"}]), {})
        self.assertEqual(self.end(background_tasks=[{"id": "b1", "type": "shell", "status": "completed", "description": "tests"}])["decision"], "block")

    def test_a_wake_up_later_is_no_work(self):
        self.assertEqual(self.end(session_crons=[{"id": "c", "schedule": "0 9 * * *", "recurring": False, "prompt": "look"}])["decision"], "block")

    def test_when_everything_left_waits_it_ends(self):
        self.write(k.project.TASKS, "- [x] a\n- [ ] b. WAITS: user, which one\n")
        self.assertEqual(self.end(), {})

    def test_a_session_that_only_talks_is_left_alone(self):
        self.write("t.jsonl", '{"text":"python -I checks/build_turn.py cargo test, git commit"}\n{"input":{"command":"git log"}}\n')
        self.assertEqual(self.end(), {})

    def test_what_counts_as_work_is_a_command_that_runs_it(self):
        def held(command):
            self.write("t.jsonl", json.dumps({"input": {"command": command}}, separators=(",", ":")) + "\n")
            return "decision" in self.end()
        for c in ("git commit -m x", "cd a && git -C C:/b commit -q", "ls\npython -I checks/build_turn.py cargo test", "cd x; python -I C:/r/" + k.project.LANDING + ".py",
                  'python -I "C:/my shop/checks/build_turn.py" make', "git -c user.name=t commit -m x", 'git -c "user.name=a b" -C x commit', "py -3 checks/build_turn.py make", "A=1 git commit -m x",
                  "python3 checks\\build_turn.py make"):
            self.assertTrue(held(c), c)
        for c in ("grep -rn build_turn.py docs/rules", "sed -n 1,50p " + k.project.LANDING + ".py", 'git log --grep "git commit"', "python -I checks/other.py"):
            self.assertFalse(held(c), c)

    def test_a_pause_in_the_main_checkout_counts_in_a_worktree(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            main, tree = os.path.join(d, "main"), os.path.join(d, "tree")
            git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", "-C", main, *a], check=True, capture_output=True)
            for f in (k.project.TASKS, k.project.RULES_FOLDER + "/a.md"):
                os.makedirs(os.path.dirname(os.path.join(main, f)), exist_ok=True)
                with open(os.path.join(main, f), "w", encoding="utf-8") as o:
                    o.write(LIST)
            git("init", "-q"), git("add", "."), git("commit", "-q", "-m", "a"), git("worktree", "add", "-q", tree)
            self.assertIn("decision", self.end(cwd=tree))
            with open(os.path.join(main, k.project.TASKS), "a", encoding="utf-8") as o:
                o.write('\nPAUSED: "wait"\n')
            self.assertEqual(self.end(cwd=tree), {})

    def test_what_it_cannot_know_is_said_and_never_locks_a_session_in(self):
        for gone in ({"background_tasks": None}, {"transcript_path": os.path.join(self.root, "none")}, {"cwd": self.dir.name + "x"}):
            said = self.end(**gone)
            self.assertNotIn("decision", said, gone)
        self.assertIn("systemMessage", self.end(background_tasks=None))
        self.assertIn("systemMessage", self.end(transcript_path=os.path.join(self.root, "none")))
        os.remove(os.path.join(self.root, k.project.TASKS))
        self.assertIn("systemMessage", self.end())


if __name__ == "__main__":
    unittest.main()
