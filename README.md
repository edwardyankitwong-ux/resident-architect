# Resident Architect

Software engineering rules for AI coding agents, and the checks that hold them. A plugin for Claude Code.

On a building site the resident architect is the one who stays there and sees that the work follows the agreed design. A rule in a text file is read once and forgotten; here some of them are held by checks: a change is refused until the rule was
followed. The checks it puts into your project are called the guardrails.

| Rule | Held by |
|---|---|
| The rules are read in full before source code is changed, by each session and each agent, and again after the conversation was summarized | a hook refuses the change |
| A new file, a feature (more than 80 lines) or a file on your list needs a design with ten questions answered | the hook; for new files the commit check too |
| One build at a time on the machine | the hook refuses a build that goes around the queue |
| No third unfinished worktree | the hook |
| Code lands on the main branch only after everything passed on it | the hook refuses the merge; `landing.py` runs your tests, and lands nothing while you have named none |
| No stop while a task on the list can go on and nothing runs in the background | a hook refuses the end of the turn. Your choice, off unless you ask for it: Claude then works on by itself and uses more of your allowance |
| SOLID, design patterns where a problem calls for one, encapsulation, decoupling, one home per fact (DRY) | the hook refuses a design that leaves one of them unanswered. It cannot tell whether the answer is good: that is for whoever reviews |
| Small units, a failing test first | whoever reviews |

## Install

1. In Claude Code: `/plugin marketplace add edwardyankitwong-ux/resident-architect` (a folder with these files works too), then `/plugin install resident-architect@resident-architect`.
2. Open your project and ask: "set up the guardrails". Claude asks where the source code lies, which files are never a small fix, which branch is the main one, which commands check and test it, and
   whether you want the no-stopping check. It shows what it will write, and writes after your yes.

What it writes belongs to the project: `_guardrails/` (the checks, and `project.py` with your answers), `docs/rules/` (the rules, yours to change) and the hooks in
`.claude/settings.json`. Commit them, and everybody who works on the project has them. The git hook is the exception: git does not share hooks, so each person
switches it on for themselves (setup again with `--git-hook`). Without it, nothing checks a commit. The plugin is only needed to set up or to renew: running the setup again renews the checks and leaves
your answers, rules and hooks as they are; a value the checks have come to need is added below your answers.

Set up with version 1.1 or earlier? Your rules and your nine questions stay as they are. For the tenth, renew first, then take
`solid and patterns` from `kit/checks/project.example.py` into `QUESTIONS` in `_guardrails/project.py` and give it today's date in `SINCE` there, so that the designs you have stay whole. Take the new parts of `design-review.md`,
`structure.md` and `workflow.md` from `kit/rules/` into `docs/rules/`.

Needs Python 3.10 or later, git (on Windows with its Git Bash), and Claude Code 2.1.295 or later (older ones let a change through when the hook itself fails).

## Plugin or skill?

A skill is one page of instructions that Claude reads when a task calls for it. A plugin is a package that can bring several skills and more. This one brings two skills, `setup` and `design-review`; the setup then writes the rules, the checks and the
hooks into your project. Claude can overlook a skill; a hook runs every time.

## What it does not do

- The no-stopping check reads the marks in your task list, not whether the work is worth doing. A line that waits for you says `WAITS: user, <the question>`; `PAUSED: <your words>` at the start of a line stops everything. It leaves alone a session that never
  committed or built anything, and Claude Code lets a turn end after eight refusals in a row. Anything that
  runs in the background lets it end too, a server that never finishes included.
- It cannot tell who "checked by" was, or whether what was read was understood.
- It does not stop somebody who means to get past it: an agent can change the checks. A commit that does so runs their tests, nothing more. Look at changes in `_guardrails/`.
- A file written by an MCP tool, or by a program that does not name it, is found at the next build through the queue, not when it is written. The commit check finds it only if it is new.
  A project whose builds are not named (`BUILD_COMMANDS` in `project.py`) has only the commit check.
- Merging through a pull request goes past `landing.py`, and a branch that was squashed counts as unfinished for two days.
- On macOS and Linux (not tried yet) a build whose place in the queue was stopped may run on.
- Other agents than Claude Code can read the rules, but have no hooks here.
- "The count of what is still old may only fall" is a rule in the text. A check for it depends on your language and is not included.

## Licence

MIT, see [LICENSE](LICENSE). The setup puts a copy beside the checks in your project.

## Take it out

In this order: with the folder gone and the hooks still there, Claude Code refuses every change.

1. Delete the hooks that name `_guardrails` from `.claude/settings.json`, and the line in the git hook `pre-commit`.
2. Start a new session.
3. Delete the folder `_guardrails/`, and `guardrails-passed.txt` in the `.git` folder.

`docs/rules/`, the task list and your design documents stay: they are yours.
