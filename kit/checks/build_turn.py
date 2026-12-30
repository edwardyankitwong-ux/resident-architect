"""One build at a time on this machine: builds of several sessions or branches side by side are slower than one after the other.

    python -I build_turn.py <the build command>

waits for the build that runs now, whichever session or worktree started it, then runs the command and gives back its exit code. The turn is a
lock on one file, held by this process: the system frees it when the process ends, however it ends, so a build that was stopped never blocks the
next, and on Windows what the command started ends with it (`_end_together`), so a stopped build never runs on beside the next. A command inside a turn (a
build that starts another) runs at once. code_lock.py refuses a build command that does not go through here (`goes_around`). What counts as a build and the
turn's name stand in project.py.

    python -I build_turn.py first <the build command>

goes before everything that waits (not before what runs): a small fix does not stand behind a long check.
"""
import contextlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project  # noqa: E402

# the temp folder is one for all users where the system is not Windows
OF_USER = "" if os.name == "nt" else f"-{os.getuid()}"
HELD = project.TURN.upper() + "_BUILD_TURN"
BUILDS = project.BUILDS
SCRIPT = re.compile(r"(?:(?<![\w.])(?:ba)?sh\s+|\bcmd(?:\.exe)?\s+/+c\s+|-File\s+|(?:^|[;&|\n(])\s*&?\s*)[\"']?([\w./\\:~-]+\.(?:sh|cmd|bat|ps1))\b", re.I)


def place():
    return os.environ.get(HELD + "_FILE") or os.path.join(tempfile.gettempdir(), project.TURN + "-build-turn.lock" + OF_USER)


def _take(f):
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _give(f):
    if os.name == "nt":
        import msvcrt
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(f, fcntl.LOCK_UN)


_lanes = set()


def _stand(lane, first):
    """Whether this one may take the turn: one of the first lane keeps the lane's lock until it has it; the others only while nobody does."""
    if first and lane in _lanes:
        return True
    if not _take(lane):
        return False
    if first:
        _lanes.add(lane)
    else:
        _give(lane)
    return True


def _holder():
    try:
        with open(place() + ".who", encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return "another build"


@contextlib.contextmanager
def turn(what, say=lambda s: print(s, file=sys.stderr, flush=True), first=False):
    """Holds the machine's one build turn; waits for it first. `first`: before the others that wait (they stand back while the lane's own lock is held)."""
    if os.environ.get(HELD):
        yield
        return
    with open(place(), "a+b") as f, open(place() + ".first", "a+b") as lane:
        began, told = time.time(), 0
        while not (_stand(lane, first) and _take(f)):
            if time.time() - told > 60:
                told = time.time()
                say(f"[build turn] waiting {int(told - began)} s for: {_holder()}")
            time.sleep(0.5)
        if first:
            _give(lane)
        with open(place() + ".who", "w", encoding="utf-8") as w:
            w.write(f"{what[:160]} (in {os.getcwd()}, since {time.strftime('%H:%M:%S')} on this machine)")
        os.environ[HELD] = "1"
        try:
            yield
        finally:
            os.environ.pop(HELD, None)


def path_at(p, base):
    """A path as a shell command gives it, seen from a folder. Git Bash writes C:/ as /c/."""
    p = re.sub(r"^/([a-zA-Z])/", r"\1:/", p) if os.name == "nt" else p
    return os.path.abspath(os.path.join(base, p)).replace("\\", "/")


def start_of(cmd, cwd):
    """The folder a command works in: the one it goes to first, or the one it starts in."""
    m = re.match(r"\s*cd\s+(?:\"([^\"]+)\"|'([^']+)'|((?:\\ |[^\s;&|\"'])+))", cmd)
    return path_at(m.group(1) or m.group(2) or m.group(3).replace("\\ ", " "), cwd) if m else cwd


def goes_around(cmd, cwd):
    """The build a shell command starts without a turn, "" when it starts none: the build itself, or a script that calls it."""
    if "build_turn" in cmd:
        return ""
    # (what stands in quotes or in a here-document is text: a commit message, a search)
    bare = re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?^\s*\1\s*$", "", cmd, flags=re.S | re.M)
    m = re.search(BUILDS, re.sub(r"'[^']*'|\"[^\"]*\"", " ", bare))
    if m:
        return m.group(0)
    base = start_of(cmd, cwd)
    for s in SCRIPT.findall(bare):
        p = path_at(s, base)
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                text = "\n".join(l for l in f.read().splitlines() if not re.match(r"\s*(#|rem\b|::)", l, re.I))
        except OSError:
            continue
        if re.search(BUILDS, text) and "build_turn" not in text:
            return s
    return ""


def _end_together():
    """Everything started from here ends when this process does: Windows leaves a stopped program's children running otherwise."""
    if os.name != "nt":
        return
    import ctypes
    from ctypes import wintypes as w

    class Basic(ctypes.Structure):
        _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("flags", w.DWORD), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", w.DWORD),
                    ("f", ctypes.c_size_t), ("g", w.DWORD), ("h", w.DWORD)]

    class Extended(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("mem", ctypes.c_size_t * 4)]

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = k.GetCurrentProcess.restype = w.HANDLE
    k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    job, info = k.CreateJobObjectW(None, None), Extended()
    info.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE; the handle is this process's and closes with it
    if not (job and k.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)) and k.AssignProcessToJobObject(job, k.GetCurrentProcess())):
        print("[build turn] a stopped build may run on: " + str(ctypes.WinError(ctypes.get_last_error())), file=sys.stderr)


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    first = argv[0] == "first"
    argv = argv[first:]
    with turn(" ".join(argv), first=first):
        _end_together()
        # (Windows starts npm and gradle, which are .cmd files, by their whole name only)
        whole = shutil.which(argv[0]) or ""
        run = [whole if whole.lower().endswith((".cmd", ".bat")) else argv[0], *argv[1:]]
        return subprocess.run(run, env=project.build_env(argv, dict(os.environ))).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
