# How work is done

Told to every session and every agent when it starts. What holds each step is named at its end; what nothing holds is a promise, and is said to be one.

1. **Read the rules** in full before code is changed: each session and each agent for itself, and again after the conversation was summarized. (the lock)
2. **Design first** for a new file, a feature, or anything on the project's list of files that are never a small fix: a document that answers the nine questions of [design-review.md](design-review.md), checked by someone who did not write it.
   What it leaves out is said to the user before building. A change that gives other numbers is measured on real, recorded data before it is designed, everywhere the number is used. (the lock, the commit check)
3. **One branch at a time.** A further worktree is refused while two are unfinished. (the lock)
4. **One build at a time on the machine**, through the queue. (the lock)
5. **A failing test first,** then the code, then the quick check that only finds compile or type errors, then the tests the change touches. The whole suite runs when the branch lands. (the landing)
6. **Someone else reviews the whole task once,** when all its parts are done and before it lands: the finished code and what the user will see, in one pass. (a promise)
7. **Finished pieces land one by one; the user gets one release a day,** or one whenever they ask. A fault in what they are using is told at once. (a promise)
8. **Clear up in the same turn** the work is done: build folders, test windows, the task's line. (a promise)
9. **Say what is done and what is not.** A line is ticked when the thing exists and its test passes. A turn ends only with something running that starts the session again while open work is left. (a promise; the no-stopping check where the project switched it on)
