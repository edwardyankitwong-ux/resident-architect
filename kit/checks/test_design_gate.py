"""The design check at a commit: `python -I <this folder>/test_design_gate.py`."""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_gate as g  # noqa: E402
import project  # noqa: E402

FILE = "/".join(p for p in (project.FOLDERS[0].strip("./"), "app/parts/first" + project.ENDINGS[0]) if p)
ANSWER = "answered in a full sentence here"


def review(**other):
    rows = {q: ANSWER for q in g.QUESTIONS} | {k.replace("_", " "): v for k, v in other.items()}
    return "# X\n\nParts: `" + FILE + "`\n\n## Design review\n\n| Question | Answer |\n|---|---|\n" + "".join(f"| {q.capitalize()} | {a} |\n" for q, a in rows.items()) + "\n## Tests\n"


class DesignGate(unittest.TestCase):
    def test_a_new_file_needs_a_document_that_names_it(self):
        self.assertIn("no design document names it", g.judge([FILE], {"a-design.md": "# other"}, "")[0])
        self.assertEqual(g.judge([FILE], {"a-design.md": review()}, ""), [])

    def test_a_document_without_a_review_does_not_count(self):
        said = g.judge([FILE], {"a-design.md": "# X\n`" + FILE + "`\n| C | cleanest end state | rewrites much |\n"}, "")
        self.assertIn("cleanest way", said[0])
        self.assertIn("data source", said[0])

    def test_an_empty_or_one_word_answer_is_none(self):
        self.assertEqual(g.missing_answers(review(data_source="")), ["data source"])
        self.assertEqual(g.missing_answers(review(cleanest_way="no")), ["cleanest way"])
        self.assertEqual(g.missing_answers(review()), [])

    def test_a_question_added_later_is_not_asked_of_the_designs_before_it(self):
        """Every design is read again when its file is changed: a new question would leave all of them open, and the files that are never a small fix locked."""
        with mock.patch.object(project, "SINCE", {"encapsulation": "2025-06-01"}):
            for name, left in [("2025-05-31-a-design.md", []), ("2025-06-01-a-design.md", ["encapsulation"]), ("a-design.md", ["encapsulation"])]:
                self.assertEqual(g.missing_answers(review(encapsulation=""), name), left, name)
                self.assertEqual(len(g.judge([FILE], {f"{project.DESIGNS}/{name}": review(encapsulation="")}, "")), len(left), name)
            self.assertEqual(g.missing_answers(review(encapsulation="", decoupling=""), "2025-05-31-a-design.md"), ["decoupling"])

    def test_the_first_commit_brings_in_what_was_there(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            def put(name):
                os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
                with open(os.path.join(d, name), "w") as f:
                    f.write("x\n")
                git("add", "-A")

            def git(*a):
                env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
                subprocess.run(["git", "-c", "core.hooksPath=none", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=d, check=True, capture_output=True, env=env)
            git("init", "-q")
            put(FILE)
            self.assertEqual(g.main(d), [])
            git("commit", "-q", "-m", "first")
            put(FILE.replace("first", "second"))
            self.assertEqual(len(g.main(d)), 1)


if __name__ == "__main__":
    unittest.main()
