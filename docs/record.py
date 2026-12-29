#!/usr/bin/env python3
"""Makes the pictures in the README from the real program and the demo host. Needs tmux.

    docs/record.py ./dsh-mirror-blood
"""
import subprocess
import sys
import threading
import time
from pathlib import Path

DOCS = Path(__file__).resolve().parent
sys.path[:0] = [str(DOCS), str(DOCS.parent / "demo")]
from host import Host  # noqa: E402
from render import moving, still  # noqa: E402

TITLE = "DSH Mirror"
EVERY = 0.15


class Stage:
    """The program in a tmux of its own."""

    def __init__(self, program, name, cols, rows, **options):
        host = Host(**options)
        threading.Thread(target=host.serve_forever, daemon=True).start()
        self.tmux = ["tmux", "-L", f"record-{name}", "-f", "/dev/null"]
        command = f"env TERM=xterm-256color COLORTERM=truecolor DSH_MIRROR_URL='{host.url}' '{program}'"
        subprocess.run([*self.tmux, "new-session", "-d", "-s", "m", "-x", str(cols), "-y", str(rows), command], check=True)
        time.sleep(1)

    def screen(self):
        done = subprocess.run([*self.tmux, "capture-pane", "-e", "-p", "-N", "-t", "m"], capture_output=True, text=True, check=True)
        return done.stdout

    def press(self, *keys):
        for key in keys:
            subprocess.run([*self.tmux, "send-keys", "-t", "m", key], check=True)

    def type(self, text):
        for char in text:
            subprocess.run([*self.tmux, "send-keys", "-t", "m", "-l", char], check=True)
            time.sleep(0.045)

    def sees(self, text):
        end = time.time() + 30
        while text not in self.screen():
            assert time.time() < end, f"never showed {text!r}"
            time.sleep(0.1)

    def close(self):
        subprocess.run([*self.tmux, "kill-server"], check=False)


def act(stage, marks):
    """What happens in the moving picture."""
    time.sleep(1.8)
    stage.type("Does it hold for all 2M rows?")
    time.sleep(0.4)
    stage.press("Enter")
    stage.sees("Allow once")
    time.sleep(1.8)
    marks["poster"] = time.time()
    stage.press("Enter")
    stage.sees("I removed it")
    time.sleep(2.6)
    stage.press("BTab")
    time.sleep(1.6)
    stage.press("Escape")
    time.sleep(0.4)
    stage.press("C-p")
    time.sleep(0.9)
    stage.type("new")
    time.sleep(0.7)
    stage.press("Enter")
    time.sleep(1.6)
    stage.press("Up")
    time.sleep(1.8)
    marks["end"] = time.time()


def record(program):
    stage, marks, screens = Stage(program, "main", 124, 36, pause=0.045), {}, []
    actor = threading.Thread(target=act, args=(stage, marks))
    start = time.time()
    actor.start()
    while actor.is_alive():
        at = time.time()
        screens.append((at - start, stage.screen()))
        time.sleep(max(0, at + EVERY - time.time()))
    stage.close()
    poster = max(i for i, (at, _) in enumerate(screens) if start + at <= marks["poster"])
    (DOCS / "preview.svg").write_text(moving(screens, round(marks["end"] - start, 2), poster, TITLE))


def shoot(program, name, *keys):
    stage = Stage(program, name, 50, 34, busy=True)
    stage.press(*keys)
    time.sleep(0.5)
    (DOCS / f"{name}.svg").write_text(still(stage.screen(), TITLE))
    stage.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    built = str(Path(sys.argv[1]).resolve())
    jobs = [threading.Thread(target=job, args=args) for job, args in
            ((record, (built,)), (shoot, (built, "phone")), (shoot, (built, "phone-sessions", "C-b")))]
    for job in jobs:
        job.start()
    for job in jobs:
        job.join()
