"""The lock, on a made-up checkout with one source file: `python -I <this folder>/test_code_lock.py`. It holds for any project.py; what one project's
own values mean is tested beside them."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import code_lock as g  # noqa: E402
import project  # noqa: E402

# the folder the made-up source files lie in, and how they end
END = project.ENDINGS[0]
SRC = "/".join(p for p in (project.FOLDERS[0].strip("./"), "app/tools") if p)
CHECKS = os.path.basename(HERE)


class Checkout(unittest.TestCase):
    NAME = ""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = os.path.realpath(self.dir.name).replace("\\", "/") + self.NAME
        for r in g.RULES:
            self.put(f"{project.RULES_FOLDER}/{r}", "rule")
        self.code = f"{self.root}/{SRC}/first{END}"
        self.put(f"{SRC}/first{END}", "a line\n")
        for c in [["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"]]:
            subprocess.run(["git", "-c", "core.hooksPath=none", *c], cwd=self.root, check=True, capture_output=True)
        self.session = "test-" + os.path.basename(self.root)

    def tearDown(self):
        self.dir.cleanup()
        shutil.rmtree(g.seen_dir(self.session), ignore_errors=True)

    def put(self, rel, text):
        os.makedirs(os.path.dirname(f"{self.root}/{rel}"), exist_ok=True)
        with open(f"{self.root}/{rel}", "w", encoding="utf-8") as f:
            f.write(text)

    def call(self, event, tool="", agent=None, **inp):
        """The refusal's text, "" when the call goes through."""
        p = {"hook_event_name": event, "session_id": self.session, "cwd": self.root, "tool_name": tool, "tool_input": inp} | ({"agent_id": agent} if agent else {})
        r = subprocess.run([sys.executable, "-I", f"{HERE}/code_lock.py"], input=json.dumps(p), capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecisionReason"] if r.stdout.strip() else ""

    def read_all(self):
        for r in g.RULES:
            self.call("PostToolUse", "Read", file_path=f"{self.root}/{project.RULES_FOLDER}/{r}")

    def design(self, name="first", **other):
        rows = {q: "answered in a full sentence here" for q in g.QUESTIONS} | {k.replace("_", " "): v for k, v in other.items()}
        self.put(f"{project.DESIGNS}/2025-01-01-x-design.md", f"# X\n`{SRC}/{name}{END}`\n\n## Design review\n\n| Q | A |\n|---|---|\n" + "".join(f"| {q} | {a} |\n" for q, a in rows.items()))

    def edit(self, old="a", new="b", path=None):
        return self.call("PreToolUse", "Edit", file_path=path or self.code, old_string=old, new_string=new)

    def write(self, name):
        return self.call("PreToolUse", "Write", file_path=self.code.replace("first", name), content="x")

    def shell(self, cmd):
        return self.call("PreToolUse", "Bash", command=cmd)


class Lock(Checkout):
    def test_a_small_fix_needs_the_rules_read_and_nothing_else(self):
        self.assertIn(g.RULES[0], self.edit())
        self.read_all()
        self.assertEqual(self.edit(), "")

    def test_a_new_file_needs_a_checked_design_that_names_it(self):
        self.read_all()
        self.assertIn("no design document names " + project.short(f"{SRC}/other{END}"), self.write("other"))
        self.design(name="other")
        self.assertEqual(self.write("other"), "")
        self.assertIn("no design document names " + project.short(f"{SRC}/third{END}"), self.write("third"))
        for left in ["checked_by", "cleanest_way", "framework"]:
            self.design(name="other", **{left: "no"})
            self.assertIn(left.replace("_", " "), self.write("other"))
        # new until it is committed, not only until it exists
        self.put(f"{SRC}/third{END}", "a line")
        self.assertIn("(a new file)", self.edit(path=self.code.replace("first", "third")))

    def test_a_design_says_where_else_it_applies_and_what_it_leaves_out(self):
        self.read_all()
        self.design(name="other", what_else="")
        self.assertIn("what else", self.write("other"))
        self.design(name="other", what_else="the same in the server; left out, and the user was told")
        self.assertEqual(self.write("other"), "")

    def test_a_feature_in_an_old_file_is_a_feature(self):
        self.read_all()
        self.assertEqual(self.edit(new="x\n" * project.BIG), "")
        self.assertIn("a feature, not a fix", self.edit(new="x\n" * (project.BIG + 1)))
        # built up in small steps too
        self.put(f"{SRC}/first{END}", "a line\n" * (project.BIG + 5))
        self.assertIn("a feature, not a fix", self.edit())
        self.design()
        self.assertEqual(self.edit(), "")

    def test_code_a_script_wrote_unseen_is_found_before_the_next_build(self):
        build = lambda: self.shell(f"python -I {CHECKS}/build_turn.py cargo test")
        self.assertEqual(self.shell("python -I C:/temp/step3.py"), "", "the command names no file")
        self.put(f"{SRC}/first{END}", "a line\na small fix\n")
        self.put(f"{SRC}/tests/new{END}", "x\n" * 200)
        self.assertEqual(build(), "")
        self.put(f"{SRC}/first{END}", "a line\n" * (project.BIG + 5))
        self.put(f"{SRC}/other{END}", "a line\n")
        why = build()
        # added to git, not yet committed: still new
        subprocess.run(["git", "add", f"{SRC}/other{END}"], cwd=self.root, check=True, capture_output=True)
        self.assertEqual(build(), why)
        self.assertIn(f"other{END} (a new file)", why)
        self.assertIn(f"first{END}", why)
        self.design()
        self.assertNotIn(f"first{END}", build())
        self.design(name="other")
        self.assertIn(f"first{END}", build(), "the design names another file now")

    def test_a_summary_locks_it_again(self):
        self.read_all()
        self.call("PostCompact")
        self.assertIn("Read these in full", self.edit())

    def test_rules_read_at_the_same_moment_all_count(self):
        """Each read has a hook of its own, and they all write the one list."""
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda r: self.call("PostToolUse", "Read", file_path=f"{self.root}/{project.RULES_FOLDER}/{r}"), g.RULES))
        self.assertEqual(self.edit(), "")

    def test_an_agent_reads_the_rules_itself(self):
        self.read_all()
        self.assertEqual(self.edit(), "")
        self.assertIn(g.RULES[0], self.call("PreToolUse", "Edit", agent="a1", file_path=self.code, old_string="a", new_string="b"))
        for r in g.RULES:
            self.call("PostToolUse", "Read", agent="a1", file_path=f"{self.root}/{project.RULES_FOLDER}/{r}")
        self.assertEqual(self.call("PreToolUse", "Edit", agent="a1", file_path=self.code, old_string="a", new_string="b"), "")

    def test_a_session_and_an_agent_are_told_how_work_is_done(self):
        for event in ("SessionStart", "SubagentStart"):
            r = subprocess.run([sys.executable, "-I", f"{HERE}/code_lock.py"], input=json.dumps({"hook_event_name": event, "session_id": self.session, "source": "startup"}),
                               capture_output=True, text=True, encoding="utf-8")
            told = json.loads(r.stdout)["hookSpecificOutput"]
            self.assertEqual(told["hookEventName"], event)
            self.assertEqual(told["additionalContext"], g.text(os.path.join(os.path.dirname(HERE), project.WORKFLOW)))

    def test_a_part_of_a_rule_file_does_not_count(self):
        folder, (one, two) = project.RULES_FOLDER, g.RULES[:2]
        self.call("PostToolUse", "Read", file_path=f"{self.root}/{folder}/{two}", limit=10)
        for cmd in [f"cat {folder}/{one} | head -5", f"cat {folder}/{one} > /dev/null"]:
            self.call("PostToolUse", "Bash", command=cmd)
        self.assertEqual(g.read_rules(self.session), set())
        self.call("PostToolUse", "Bash", command=f"cd x; cat {folder}/{one} {folder}/{two}")
        self.assertEqual(g.read_rules(self.session), {one, two})

    def test_a_rule_that_is_listed_and_missing_locks(self):
        for r in g.RULES[1:]:
            self.call("PostToolUse", "Read", file_path=f"{self.root}/{project.RULES_FOLDER}/{r}")
        os.remove(f"{self.root}/{project.RULES_FOLDER}/{g.RULES[0]}")
        self.assertIn(g.RULES[0], self.edit())

    def test_the_shell_is_locked_too(self):
        for cmd in [f"cd {SRC} && sed -i 's/a/b/' first{END}", f"cat > {SRC}/new{END} <<'E'\nx\nE", f"python - <<'E'\nopen('{SRC}/first{END}','w').write('x')\nE"]:
            self.assertIn("locked", self.shell(cmd), cmd)
        for cmd in [f"grep -n fn {SRC}/first{END}", f"python -I {CHECKS}/build_turn.py cargo test > a.log", "sed -i 's/a/b/' README.md"]:
            self.assertEqual(self.shell(cmd), "", cmd)

    def test_a_helper_a_joined_path_and_a_script_are_seen(self):
        """A change made with a helper whose name the lock does not know, or by a saved script, is a change."""
        self.put("step.py", f"from helper import ed\ned('{SRC}/first{END}', [])\n")
        for cmd in [f"python - <<'E'\nfrom helper import ed\ned('{SRC}/first{END}', [('a','b')])\nE", f"python - <<'E'\nO='{SRC}/'\ned(O+'first{END}', [('a','b')])\nE",
                    f"O={SRC}; node -e \"put('$O/first{END}')\"", "python step.py", f"python other.py {SRC}/first{END}", f"S={self.root}; python -I $S/step.py"]:
            self.assertIn("locked", self.shell(cmd), cmd)
        for cmd in [f"python -I {CHECKS}/build_turn.py bash -c 'x' # {SRC}/first{END}", "python - <<'E'\nprint(open('README.md').read())\nE", f"O={SRC}; grep -n fn $O/first{END}"]:
            self.assertEqual(self.shell(cmd), "", cmd)
        self.read_all()
        self.assertEqual(self.shell("python step.py"), "")

    def test_what_is_only_run_or_tested_is_no_change(self):
        """A project whose source is itself Python or JavaScript runs its files all day."""
        run = f"{SRC}/first{END}" if END in (".py", ".js", ".mjs") else "run.py"
        self.put(run, "print('hello')\n")
        for cmd in [f"python {run} --port 80", f"python -u {run}", f"python -m pytest {SRC}/first{END} -q", f"python -X dev -m unittest {SRC}/first{END}"]:
            self.assertEqual(self.shell(cmd), "", cmd)
        self.assertIn("locked", self.shell(f"python -m pytest x && sed -i 's/a/b/' {SRC}/first{END}"))

    def test_a_program_named_by_its_path_and_a_script_under_a_test_runner(self):
        said = g.RULES[0]
        self.put("fix_it.py", f"open('{SRC}/first{END}', 'w').write('x')\n")
        for cmd in [f".venv/bin/python -c \"open('{SRC}/first{END}','w')\"", "python fix_it.py", "python -m pytest fix_it.py", "python -m unittest fix_it.py", "python -m coverage run fix_it.py", "node fix_it.py"]:
            self.assertIn(said, self.shell(cmd), cmd)
        self.put(f"{SRC}/tests/test_first.py", f"SUBJECT = '{SRC}/first{END}'\n")
        self.assertEqual(self.shell(f"python -m pytest {SRC}/tests/test_first.py"), "")

    def test_git_is_asked_once_for_all_files(self):
        """Asked twice per file, a command that named many ran into the hook's 20 seconds while a build was running."""
        from unittest import mock
        names = [f"{self.root}/{SRC}/{n}{END}" for n in ["first", *"abcdefgh"]]
        for n in names[1:]:
            self.put(os.path.relpath(n, self.root).replace("\\", "/"), "a line\n")
        self.read_all()
        with mock.patch.object(g.subprocess, "Popen", wraps=subprocess.Popen) as asked:
            out = g.refusal(self.root, self.session, names, 0)
        self.assertEqual(len(out), 8, "the eight new files")
        self.assertTrue(all("(a new file)" in o for o in out))
        self.assertEqual(asked.call_count, 2)

    def test_documents_and_tests_are_never_locked(self):
        for f in [f"{project.RULES_FOLDER}/{g.RULES[0]}", "README.md", f"{SRC}/tests/x{END}"]:
            self.assertEqual(self.call("PreToolUse", "Write", file_path=f"{self.root}/{f}", content="x"), "", f)


class Spaces(Checkout):
    NAME = "/my shop"

    def test_a_project_in_a_folder_with_a_space_is_locked_too(self):
        inside = f"{SRC}/first{END}"
        for cmd in [f'cd "{self.root}" && sed -i s/a/b/ {inside}', f"cd '{self.root}' && sed -i s/a/b/ {inside}", f'sed -i s/a/b/ "{self.code}"',
                    f"python -c \"open('{self.code}','w')\"", f"python - <<'E'\nopen('{self.code}', 'w')\nE", f'echo x > "{self.code}"']:
            self.assertIn(g.RULES[0], self.shell(cmd), cmd)
        self.assertEqual(self.shell(f'cat "{self.code}"'), "")


if __name__ == "__main__":
    unittest.main()
