#!/usr/bin/env python3
"""Drives the built program in a terminal of its own, against the demo host.

    demo/check.py ./dsh-mirror-blood

It reads the screen the way a terminal would, so it checks what a person sees.
"""
import codecs
import fcntl
import os
import pty
import re
import select
import signal
import struct
import sys
import tempfile
import termios
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from host import Host  # noqa: E402

WAIT = 15
UP, DOWN, ESCAPE, TAB, SHIFT_TAB, PAGE_UP = "\x1b[A", "\x1b[B", "\x1b", "\t", "\x1b[Z", "\x1b[5~"
CTRL = lambda letter: chr(ord(letter) - 96)  # noqa: E731
SEQUENCE = re.compile(r"\x1b\[([?<>=]?)([\d;:]*)[ -/]*([@-~])|\x1b[\]P_^X].*?(?:\x07|\x1b\\)|\x1b[()][A-Z0-9]|\x1b[^\[\]P_^X()]|([^\x1b])", re.S)


class Mirror:
    """The program, and the screen it draws."""

    def __init__(self, program, *args, cols=120, rows=40, **env):
        self.cols, self.rows, self.margins = cols, rows, (0, rows - 1)
        # No check may open a real browser, so the programs that do it only write down the address here.
        self.folder = tempfile.TemporaryDirectory()
        self.opened = Path(self.folder.name, "opened")
        for name in ("osascript", "xdg-open"):
            script(self.folder.name, name, f'{{ echo "$@"; cat; }} >> {self.opened}')
        env = {"SSH_CONNECTION": "", "DISPLAY": ":0", **env}
        env["PATH"] = f"{self.folder.name}:{env.get('PATH', os.environ['PATH'])}"
        self.cells, self.at, self.rest, self.status = {}, [0, 0], "", None
        # A character can arrive in two parts.
        self.decoder = codecs.getincrementaldecoder("utf-8")("ignore")
        self.pid, self.terminal = pty.fork()
        if self.pid == 0:
            try:
                os.execve(program, [program, *args], {**os.environ, "TERM": "xterm-256color", "COLORTERM": "truecolor", **env})
            finally:
                os._exit(127)
        fcntl.ioctl(self.terminal, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        os.kill(self.pid, signal.SIGWINCH)

    def read(self, seconds=0.05):
        if not select.select([self.terminal], [], [], seconds)[0]:
            return True
        try:
            data = os.read(self.terminal, 65536)
        except OSError:  # Linux says this when the program has ended.
            return False
        self.draw(self.rest + self.decoder.decode(data))
        return bool(data)

    def draw(self, text):
        # Keep a sequence that isn't complete for the next read.
        cut = text.rfind("\x1b")
        whole = cut < 0 or SEQUENCE.match(text, cut)
        self.rest = "" if whole else text[cut:]
        for private, numbers, final, char in SEQUENCE.findall(text if whole else text[:cut]):
            n = [int(p or 0) for p in re.split("[;:]", numbers)] if numbers else [0]
            step = max(n[0], 1)
            if not char or char < " ":
                # After the last column, the cursor stays on it until the next character.
                self.at[1] = min(self.at[1], self.cols - 1)
            if char == "\r":
                self.at[1] = 0
            elif char == "\b":
                self.at[1] = max(self.at[1] - 1, 0)
            elif char == "\n":
                if self.at[0] == self.margins[1]:
                    self.scroll(1)
                else:
                    self.at[0] += 1
            elif char and char >= " ":
                self.put(char)
            elif private or not final:
                continue
            elif final in "Hf":
                self.at = [step - 1, max(n[1] if len(n) > 1 else 1, 1) - 1]
            elif final in "ABCD":
                axis, sign = {"A": (0, -1), "B": (0, 1), "C": (1, 1), "D": (1, -1)}[final]
                self.at[axis] += sign * step
            elif final == "G":
                self.at[1] = step - 1
            elif final == "d":
                self.at[0] = step - 1
            elif final == "r":
                self.margins, self.at = (step - 1, (n[1] if len(n) > 1 and n[1] else self.rows) - 1), [0, 0]
            elif final in "ST":
                self.scroll(step if final == "S" else -step)
            elif final == "b":
                for _ in range(step):
                    self.put(self.last)
            elif final == "J":
                self.cells = {} if n[0] >= 2 else {k: v for k, v in self.cells.items() if k < tuple(self.at)}
            elif final in "KX":
                end = self.cols if final == "K" else self.at[1] + step
                for col in range(self.at[1], end):
                    self.cells.pop((self.at[0], col), None)

    def scroll(self, lines):
        top, bottom = self.margins
        moved = {(r - lines, c): char for (r, c), char in self.cells.items() if top <= r <= bottom and top <= r - lines <= bottom}
        self.cells = {**{k: v for k, v in self.cells.items() if not top <= k[0] <= bottom}, **moved}

    def put(self, char):
        self.last = char
        self.cells[tuple(self.at)] = char
        self.at[1] += 1

    def screen(self):
        return "\n".join("".join(self.cells.get((r, c), " ") for c in range(self.cols)).rstrip() for r in range(self.rows))

    def until(self, what, test):
        end = time.time() + WAIT
        while time.time() < end:
            if test():
                return
            if not self.read() or self.ended():
                break
        raise AssertionError(f"{what}\n{self.screen()}")

    def ended(self):
        if self.status is None:
            pid, status = os.waitpid(self.pid, os.WNOHANG)
            if pid:
                self.status = os.waitstatus_to_exitcode(status)
        return self.status is not None

    def sees(self, *texts):
        for text in texts:
            self.until(f"never showed {text!r}", lambda: text in self.screen())

    def loses(self, text):
        self.until(f"still shows {text!r}", lambda: text not in self.screen())

    def settles(self):
        """Outlasts the moment in which a new request ignores Enter. Reads on, or the program couldn't draw."""
        end = time.time() + 0.7
        while time.time() < end:
            self.read()

    def press(self, *keys):
        for key in keys:
            os.write(self.terminal, key.encode())
            # An escape key on its own is told from a sequence by the pause after it.
            end = time.time() + 0.12
            while time.time() < end:
                self.read(0.02)

    def quits(self):
        os.write(self.terminal, (CTRL("c") * 2).encode())
        end = time.time() + WAIT
        while time.time() < end:
            self.read()
            if self.ended():
                assert self.status == 0, f"ended with {self.status}"
                return
        raise AssertionError(f"didn't quit\n{self.screen()}")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.status is None:
            os.kill(self.pid, signal.SIGKILL)
        # Close first: a program can't end while its terminal still holds output that nobody reads.
        os.close(self.terminal)
        if self.status is None:
            os.waitpid(self.pid, 0)
        self.folder.cleanup()


def script(folder, name, text):
    """Puts a shell script of that name in the folder."""
    file = Path(folder, name)
    file.write_text(f"#!/bin/sh\n{text}\n")
    file.chmod(0o755)


def soon(what, test):
    end = time.time() + WAIT
    while not test():
        assert time.time() < end, what
        time.sleep(0.02)


def serve(**options):
    host = Host(**options)
    threading.Thread(target=host.serve_forever, daemon=True).start()
    return host


def shows_a_session(program):
    host = serve()
    with Mirror(program, DSH_MIRROR_URL=host.url) as mirror:
        mirror.sees("● live", "Speed up the export job", "TODOS", "◐ Check memory on 2M rows", "42.8k of 128k", "deepseek-flash")
        mirror.sees("loads every row into memory before", "200k │      36 s │   4 s", "✓ The output is identical")
        assert "**" not in mirror.screen() and "demo-token" not in mirror.screen()
        mirror.press("Is it **done**?", "\r")
        mirror.sees("working", "You said: Is it done?", "● live")
        assert host.prompts == [("export-1", "queue", "Is it **done**?")]
        mirror.quits()


def works_on_a_phone(program):
    host = serve()
    with Mirror(program, "--url", host.url, cols=54, rows=30) as mirror:
        mirror.sees("The output is identical")
        mirror.press(CTRL("b"))
        mirror.sees("Type to search", "Rename the billing tables")
        mirror.press("flake")
        mirror.loses("Rename the billing tables")
        mirror.press("\r")
        mirror.sees("It reads the clock twice.")
        mirror.press(CTRL("b"), "export", "\r")
        mirror.sees("The output is identical")
        # Older messages load at the top.
        for _ in range(8):
            mirror.press(PAGE_UP)
        mirror.sees("Which jobs run at night?")
        mirror.quits()


def steers_and_stops(program):
    host = serve(busy=True)
    with Mirror(program, "--url", host.url) as mirror:
        mirror.sees("working")
        mirror.press(CTRL("s"), "Shorter", "\r")
        mirror.sees("You said: Shorter")
        mirror.quits()
    assert host.prompts == [("export-1", "steer", "Shorter")]
    host = serve(busy=True)
    with Mirror(program, "--url", host.url) as mirror:
        mirror.sees("working")
        mirror.press(CTRL("c"))
        mirror.sees("● live", "again to quit")
        mirror.press(" ")
        assert host.cancels == ["export-1"]
        mirror.quits()


def only_watches(program):
    host = serve(busy=True)
    with Mirror(program, "--read-only", "--session", "bill", "--url", host.url) as mirror:
        mirror.sees("Rename the billing tables", "Watching only")
        mirror.press("hello", "\r")
        mirror.sees("only watches")
        mirror.quits()
    assert not host.prompts and not host.cancels


def goes_through_prompts(program):
    host = serve()
    with Mirror(program, "--url", host.url) as mirror:
        mirror.sees("● live", "The output is identical")
        mirror.press("Any news?", "\r")
        mirror.sees("You said: Any news?", "● live")
        mirror.press("draft", UP)
        mirror.sees("│ Any news?")
        mirror.press(UP)
        mirror.sees("│ The nightly export takes 6 minutes.")
        mirror.press(DOWN, DOWN)
        mirror.sees("│ draft")
        mirror.quits()


def starts_sessions(program):
    host = serve()
    with Mirror(program, "--url", host.url) as mirror:
        mirror.sees("The output is identical")
        mirror.press(CTRL("n"))
        mirror.sees("A fresh session", "▌  New session")
        mirror.press("First words", "\r")
        mirror.sees("You said: First words", "● live")
        key, mode, text = host.prompts[0]
        assert key.startswith("session-") and (mode, text) == ("queue", "First words")
        mirror.quits()
    host.sessions.clear()
    with Mirror(program, "--url", host.url) as mirror:
        mirror.sees("No sessions yet")
        mirror.press("Begin", "\r")
        mirror.sees("You said: Begin")
        assert len(host.sessions) == 1
        mirror.quits()


def changes_permissions_and_goals(program):
    host = serve()
    with Mirror(program, "--url", host.url) as mirror:
        mirror.sees("◈ Workspace Write", "GOAL  Export 2 million rows", "round 3 of 256")
        mirror.press(SHIFT_TAB, UP, "\r")
        mirror.sees("◇ Read Only")
        mirror.loses("Looks around")
        mirror.press(SHIFT_TAB, DOWN, DOWN, "\r")
        mirror.sees("Give DSH full access?")
        mirror.press("\r")
        mirror.sees("◇ Read Only")
        assert host.sessions["export-1"].values["permissions"] == {"currentValue": "read-only"}
        mirror.press(CTRL("p"), "pause", "\r")
        mirror.sees("paused")
        mirror.press("/goal clear", "\r")
        mirror.loses("GOAL")
        mirror.press("/home/sam is my folder", "\r")
        mirror.sees("You said: /home/sam is my folder")
        mirror.quits()


def answers_dsh(program):
    host = serve(busy=True)
    session = host.sessions["export-1"]
    host.ask_permission(session)
    # A mirror that starts later is asked as well, and the first answer counts for all.
    with Mirror(program, "--url", host.url) as first, Mirror(program, "--url", host.url, cols=54, rows=30) as second:
        for mirror in (first, second):
            mirror.sees("needs you", "DSH wants to run bash", "$ go test", "› Allow once")
        first.settles()
        first.press("\r")
        first.loses("Allow once")
        second.loses("Allow once")
        assert host.answers == [{"kind": "result", "value": "allowed-once"}]
        host.ask(session, "user-questions/request", {"questions": [
            {"id": "q1", "question": "Which database?", "header": "Database", "options": [{"label": "Postgres"}, {"label": "SQLite"}]},
            {"id": "q2", "question": "Anything else?"}]})
        first.sees("Database", "1 of 2", "Which database?")
        first.settles()
        first.press(DOWN, "\r")
        first.sees("Anything else?")
        first.press("Keep it small", "\r")
        first.loses("Anything else?")
        assert host.answers[1]["value"] == {"answers": [{"id": "q1", "selected": ["SQLite"]}, {"id": "q2", "selected": [], "custom": "Keep it small"}]}
        host.ask_permission(host.sessions["billing-3"])
        first.sees("“Rename the billing tables” waits for your answer", "◆ Rename the billing tables")
        first.quits()
        second.quits()
    # One that only watches never says that it can answer.
    soon("a mirror that quit is still asked", lambda: not host.answerers)
    with Mirror(program, "--read-only", "--url", host.url) as mirror:
        mirror.sees("● live", "Watching only")
        assert not host.answerers
        mirror.quits()


def allows_and_stops_a_command(program):
    host = serve()
    with Mirror(program, "--url", host.url) as mirror:
        mirror.sees("● live", "The output is identical")
        mirror.press("All 2M rows?", "\r")
        mirror.sees("DSH wants to run bash")
        mirror.press(CTRL("c"))
        mirror.loses("Allow once")
        mirror.sees("Turn ended", "● live")
        mirror.press("Now all 2M rows?", "\r")
        mirror.sees("DSH wants to run bash")
        mirror.settles()
        mirror.press("\r")
        mirror.sees("so I removed it", "reached", "4/4")
        mirror.quits()


def waits_for_slow_commands(program):
    """A slow command holds up the prompts behind it, and nothing else."""
    host = serve()
    host.compacting = 2.5
    with Mirror(program, "--url", host.url) as mirror:
        mirror.sees("● live", "The output is identical")
        mirror.press(CTRL("p"), "compact", "\r")
        mirror.sees("DSH is compacting")
        mirror.press("After that", "\r")
        mirror.sees("sending…")
        host.ask_permission(host.sessions["export-1"])
        mirror.sees("Allow once")
        mirror.settles()
        mirror.press("\r")
        mirror.loses("Allow once")
        assert host.answers and not host.prompts, "the answer waited for the command"
        mirror.sees("Compacted 11 history items", "You said: After that")
        mirror.quits()


def opens_the_browser(program):
    host = serve()
    with Mirror(program, "--url", host.url) as mirror:
        mirror.sees("● live")
        mirror.press(CTRL("o"))
        mirror.sees("Opening DSH in your browser")
        soon("no browser opened", lambda: mirror.opened.exists() and host.url in mirror.opened.read_text())
        assert "demo-token" not in mirror.screen()
        mirror.quits()
    with Mirror(program, "--url", host.url, SSH_CONNECTION="1.2.3.4 5 6.7.8.9 22") as mirror:
        mirror.sees("● live")
        mirror.press(CTRL("o"))
        mirror.sees("on another computer", "Ctrl+L copies")
        assert not mirror.opened.exists()
        mirror.quits()


def survives_trouble(program):
    host = serve()
    with Mirror(program, "--url", host.url.replace("demo", "old")) as mirror:
        mirror.sees("DSH refused the token")
        mirror.quits()
    with Mirror(program, "--url", host.url) as mirror:
        mirror.sees("● live", "The output is identical")
        host.stop()
        mirror.sees("reconnecting", "The output is identical")
        serve(port=host.server_port)
        mirror.sees("● live")
        mirror.quits()


def fake_npx(folder, text):
    """A PATH on which npx is the script `text`, so that nothing is downloaded."""
    script(folder, "npx", text)
    return f"{folder}:/usr/bin:/bin"


def ends(pid_file):
    pid, end = int(Path(pid_file).read_text()), time.time() + WAIT
    while time.time() < end:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        time.sleep(0.05)
    os.kill(pid, signal.SIGKILL)
    raise AssertionError("the DSH that the mirror started is still running")


def starts_and_stops_dsh(program):
    with tempfile.TemporaryDirectory() as folder:
        pid_file, host = f"{folder}/pid", Path(__file__).parent.resolve() / "host.py"
        path = fake_npx(folder, f"echo $$ > {pid_file}; exec {sys.executable} {host}")
        with Mirror(program, PATH=path, DSH_MIRROR_URL="") as mirror:
            mirror.sees("● live", "Speed up the export job")
            mirror.quits()
        ends(pid_file)
        # Even a mirror that is killed leaves nothing behind.
        with Mirror(program, PATH=path, DSH_MIRROR_URL="") as mirror:
            mirror.sees("● live")
        ends(pid_file)
        path = fake_npx(folder, "echo 'Error: listen EADDRINUSE: address already in use 127.0.0.1:3080' >&2; exit 1")
        with Mirror(program, PATH=path, DSH_MIRROR_URL="") as mirror:
            mirror.sees("DSH isn't running", "--port 0")
            mirror.quits()


CHECKS = [shows_a_session, works_on_a_phone, steers_and_stops, only_watches, goes_through_prompts, starts_sessions,
          changes_permissions_and_goals, answers_dsh, allows_and_stops_a_command,
          waits_for_slow_commands, opens_the_browser, survives_trouble, starts_and_stops_dsh]


def run(check, program):
    start = time.time()
    try:
        check(program)
    except Exception as failure:
        return f"FAIL {check.__name__}: {type(failure).__name__}: {failure}"
    return f"ok   {check.__name__} ({time.time() - start:.1f} s)"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    built = str(Path(sys.argv[1]).resolve())
    with ThreadPoolExecutor(len(CHECKS)) as pool:
        results = list(pool.map(lambda check: run(check, built), CHECKS))
    print("\n".join(results))
    sys.exit(any(result.startswith("FAIL") for result in results))
