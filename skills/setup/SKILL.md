---
name: setup
description: Use when the user wants Resident Architect or its guardrails (engineering rules held by hooks) set up, renewed or changed in a project.
---

# Set up the guardrails in this project

1. **Look first.** Find the folders the source code lies in, its file endings, the main branch, and the commands the project uses to check quickly (types, lint) and to test everything (README, package
   files, CI). Without a git repository, stop and say so.
2. **Ask the user,** one question at a time, with what you found as the suggestion:
   - Is this the source code, and are these its endings?
   - Which files are never a small fix, however small the change: money, security, migrations, saved data?
   - Is this the main branch?
   - Which command checks quickly (before a commit), and which tests everything (before a branch lands)?
   - Which commands build it, or are too heavy to run twice at once (`npm run build`, `cargo build`, `make`)? These wait in the queue, and there the lock looks for files that were
     written unseen. Give them as `--builds "npm run build|cargo (?:build|test)"`.
   - Should Claude be kept from stopping while a line of the task list can go on and nothing runs in the background? Say that it then works on by itself and uses more of the allowance. Off unless they want it: `--keep-going`, and `--tasks <file>` where
     their list is not `docs/TASKS.md`.
   - Should the git check before a commit be switched on? It also keeps source code from being committed straight onto the main branch.
3. **Show it.** Run `setup.py`, which stands beside this file, without `--write`, and show the list:

   ```
   python -I <this folder>/setup.py <project> --folders src,lib --endings .py --main main --check "ruff check ." --everything "pytest" --always "/payments/|/migrations/" --git-hook
   ```

   Use `python3` where there is no `python`. Add `--keep-going` when they chose it. Leave out what the user does not want. It says how many files count as source code: the number should fit the project. In a project
   without code yet, add `--no-code-yet`.
4. **After the user's yes** run it again with `--write`. Then run the checks' own tests: every `_guardrails/test_*.py`, side by side. Report what failed; never change a check to make it pass.
5. **Tell the user:** the lock begins with the next session. The rules in `docs/rules/` are theirs to change, and `_guardrails/project.py` holds their answers. With `--keep-going`: a line that waits for them says `WAITS: user, <the question>`, and a pause is `PAUSED: <their words>` at the start of a line in the list. Nothing was committed.

To renew, run it with the project folder alone (and `--write`). Answers live in `_guardrails/project.py`: setup says where one given now differs, and the user changes it there.

Never write over a rule, a value file or a hook the project has: `setup.py` leaves them and says so. Where it prints a line for an existing git hook, the user adds it or asks you to.
