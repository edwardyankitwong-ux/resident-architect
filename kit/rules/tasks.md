# The task list

- Every task the user asks for goes into the project's task file when it is asked for, and stays there until it is done and checked. Then it is ticked with the date and the commit. Never just dropped.
- A paused task stays open, with why and since when.
- Progress is reported from this file, not from memory.
- The list is worked through to its end. When one task is done the next starts; a delivery, a report or an answer is no reason to stop. A turn ends only with something running that wakes the session again.
- A line that cannot go on says why in its own text, in these words only: `WAITS: user, <the question>`, `WAITS: <YYYY-MM-DD>, <what comes then>` (a time of day may follow the date), `WAITS: the next change of <what>` or `ON HOLD (<the user's words>)`.
  When the user asks for a pause, their words go into the list as a line that begins with `PAUSED: `, and come off when they say go on. Where the project switched it on, a check reads these marks and refuses an idle end (`keep_going.py`).
- A question holds only the step it decides. Questions are collected into one list, each with the recommended choice, and given with the answer to the user's next message.
- Carrying on never replaces a permission: a push, deleting data, spending money, a server, and work on hold wait for the user's own yes.
