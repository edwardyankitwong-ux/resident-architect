"""No turn ends idle (the rule: project.TASKS_RULE). Claude Code runs this when a session wants to end its turn (the Stop hook of .claude/settings.json).

The end is refused while the task list (project.TASKS) has a line that can be done and nothing runs in the background that starts the session again.
A line that cannot go on says so itself, with whom or what it waits for:

    WAITS: user, <the question>          until the user has answered
    WAITS: <YYYY-MM-DD>, <what comes>    until that day (or <YYYY-MM-DD HH:MM>, the PC's clock)
    WAITS: the next change of <what>     done when that is changed anyway
    ON HOLD (...)                        the user put it aside

Any other wording hides nothing. A part waits with its whole; a whole waits when all its open parts do. `PAUSED: <the user's words>` at the start of a line stops everything, in the
session's own list or the main checkout's.
A wake-up at a set time does not count as something that runs: until then the other lines can be done.

Left alone: a session that never committed or built anything (one opened for a question; editing alone does not count). Where this check cannot know, the turn ends; it says so.
Claude Code itself lets a turn end after eight refusals in a row without a tool call between them.
"""
import datetime
import json
import mmap
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import code_lock  # noqa: E402
import project  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ITEM = re.compile(r"^(\s*)(?:[-*+]|\d+[.)]) \[([ xX])\] ?(.*)$")
PAUSED = re.compile(r"^PAUSED: \S", re.M)
WAITS = re.compile(r"\bWAITS: (?:(\d{4}-\d\d-\d\d(?: \d\d:\d\d)?)\b|user\b|the next change of \w)|\bON HOLD \(")
# what a session does that has work of its own: it runs one of these, naming them in a search or a text is none
# (a transcript writes a quote as \" and a backslash as two)
QUOTED = rb'\\"(?:[^"\\]|\\\\)*'
WORKED = re.compile(rb'"command":\s*"(?:(?:[^"\\]|\\.)*?(?:&&|;|\||\\n)\s*)?(?:\w+=[^\s"]* )*(?:git (?:-[cC] (?:' + QUOTED + rb'\\"|[^\s"]+) )*commit\b|(?:python[\d.]*|py) (?:-[\w.]+ )*(?:'
                    + QUOTED + rb'[/\\]|[\w./:~$\\-]*)(?:build_turn|' + project.LANDING.encode() + rb')\.py\b)')
OVER = {"completed", "failed", "killed", "stopped", "cancelled", "canceled", "done", "error"}


def waits(text, now):
    m = WAITS.search(text)
    return bool(m) and not (m.group(1) and m.group(1) <= now)


def can_go_on(text, now=None):
    """The open lines of the task list that wait for nobody, top first; of a whole with open parts, those parts."""
    now = now or datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    if PAUSED.search(text):
        return []
    items, last = [], None
    for line in text.splitlines():
        m = ITEM.match(line)
        if m:
            last = {"in": len(m.group(1)), "open": m.group(2) == " ", "text": m.group(3), "parts": False, "waits": False}
            items.append(last)
        elif not line.strip() or line.startswith("#"):
            last = None
        elif last:
            last["text"] += " " + line.strip()
    above = []
    for i in items:
        while above and above[-1]["in"] >= i["in"]:
            above.pop()
        i["waits"] = waits(i["text"], now) or any(a["waits"] for a in above)
        if i["open"]:
            for a in above:
                a["parts"] = True
        above.append(i)
    return [re.sub(r"\*\*|~~", "", i["text"]) for i in items if i["open"] and not i["waits"] and not i["parts"]]


def worked(transcript):
    """Whether this session committed, built or landed anything (the first such command ends the look)."""
    with open(transcript, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
        return WORKED.search(m) is not None


def unseen(what):
    return {"systemMessage": f"The no-stopping check could not see {what}; it let this turn end."}


def main_list(root):
    """The main checkout's task list: a pause written there holds for every worktree."""
    git = subprocess.run(["git", "-C", root, "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True).stdout.strip()
    return code_lock.text(os.path.join(os.path.dirname(git), project.TASKS)) if git else ""


def judge(call):
    """What Claude Code is told: {} lets the turn end."""
    root = code_lock.root_of(call.get("cwd") or os.getcwd())
    if not root:
        return {}
    if not os.path.exists(call.get("transcript_path") or ""):
        return unseen("what this session has done")
    if not worked(call["transcript_path"]):
        return {}
    tasks = code_lock.text(os.path.join(root, project.TASKS))
    if not tasks:
        return unseen(project.TASKS)
    todo = can_go_on(tasks)
    if not todo or PAUSED.search(main_list(root)):
        return {}
    running = call.get("background_tasks")
    if running is None:
        return unseen("what runs in the background")
    if any(str(t.get("status", "")).lower() not in OVER for t in running):
        return {}
    first = "\n".join(f"- {t[:160]}" for t in todo[:3])
    return {"decision": "block", "reason": (
        f"Nothing is running that would start this session again, and {len(todo)} open lines of {project.TASKS} wait for nobody ({project.RULES_FOLDER}/{project.TASKS_RULE}). "
        f"Go on with the next one now; do not write to the user only because of this note. The top ones:\n{first}\n"
        "A line that cannot go on without the user or before a day gets `WAITS: user, <question>` or `WAITS: <YYYY-MM-DD>, <what>` in the list; "
        "whatever needs the user's own yes (a push, deleting, spending, anything live) still waits for it. If the user asked for a pause, their words go there as `PAUSED: ...`.")}


def main():
    try:
        said = judge(json.load(sys.stdin))
    except Exception as e:  # a fault in the check must never hold a session
        said = {"systemMessage": f"The no-stopping check failed and let this turn end: {type(e).__name__}"}
    if said:
        print(json.dumps(said))
    return 0


if __name__ == "__main__":
    sys.exit(main())
