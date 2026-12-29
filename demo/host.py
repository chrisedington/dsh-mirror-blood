#!/usr/bin/env python3
"""A stand-in for `dsh web` with made-up sessions, to try the mirror or test it without DSH.

    demo/host.py            prints the address to follow
    demo/host.py --busy     the first session's turn is still running
    demo/host.py --ask      and it waits for permission to run a command

It needs Python 3.9 or newer and nothing else.
"""
import base64
import hashlib
import json
import socket
import struct
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

TOKEN, COOKIE = "demo-token", "demo=1"
FOLDER = "/home/sam/ledger"
PRESETS = ["read-only", "workspace-write", "danger-full-access"]
MODEL = "deepseek-flash"
MINUTE = 60_000
ANSWER = """Found it. `Export` loads **every row into memory** before it writes the first one. Streaming them keeps memory flat:

```go
rows, err := db.QueryContext(ctx, query)
if err != nil {
    return fmt.Errorf("export: %w", err)
}
defer rows.Close() // one row in memory at a time
```

| Rows | Before | After |
| --- | ---: | ---: |
| 200k | 36 s | **4 s** |
| 2M | 6 min 1 s | **41 s** |

- [x] The output is identical, byte for byte
- [ ] Memory on the full 2M rows is still being checked"""

PROOF_THOUGHT = "The change is in, but I still owe the proof for all 2M rows. I will run the full export and watch its memory."
PROOF = """It holds. All 2M rows take **41 seconds**, and memory never passes **38 MB**:

```diff
-rows := loadAll(ctx, query)        // 2.1 GB
+rows, err := db.QueryContext(ctx, query)
```

1. The checksum matches last night's file
2. The runbook now says what to do when it's slow

Nothing else calls `loadAll`, so I removed it."""


def now():
    return int(time.time() * 1000)


class Session:
    def __init__(self, key, title, ago=0, parent="", running=False, **values):
        self.key, self.parent, self.running, self.turn = key, parent, running, None
        self.updated = now() - ago
        self.values = {"title": title, "modelSelection": {"lastUsed": {"model": MODEL}}, "permissions": {"currentValue": "workspace-write"}, "goal": None, **values}
        self.records, self.window, self.watchers = [], 0, []

    def add(self, kind, data):
        event = {"type": kind, "seq": len(self.records) + 1, "time": now(), "data": data}
        self.records.append({"type": "event", "event": event})
        return self.records[-1]

    def ask(self, text, request=""):
        return self.add("user/message", {"source": {"kind": "user", "rpcId": request}, "content": [{"type": "text", "text": text}]})

    def say(self, *content):
        parts = [{"type": kind, "text": text} for kind, text in content]
        return self.add("assistant/message", {"message": {"content": parts, "source": {"model": MODEL}}})

    def tool(self, name, arguments, result):
        """The records of a call and of its result."""
        call = f"call-{len(self.records)}"
        yield self.add("tool/call", {"callId": call, "name": name, "arguments": json.dumps(arguments)})
        yield self.result(call, result)

    def result(self, call, text, failed=False):
        return self.add("tool/result", {"message": {"toolCallId": call, "isError": failed, "content": [{"type": "text", "text": text}]}})

    def listed(self):
        origin = {"origin": "subagent", "parentSessionId": self.parent} if self.parent else {}
        return {"sessionId": self.key, "cwd": FOLDER, "updatedAt": self.updated, "running": self.running,
                "blank": not any(r["event"]["type"] == "user/message" for r in self.records), "projections": {"values": {"title": self.values["title"]}}, **origin}

    def snapshot(self):
        return {"type": "snapshot", "header": {"id": self.key, "cwd": FOLDER}, "hasMore": self.window > 0,
                "projections": {"values": self.values}, "records": self.records[self.window:]}


def goal(objective, phase="active", rounds=0):
    return {"goal": {"id": "goal-1", "objective": objective, "phase": phase, "maxGoalRounds": 256}, "roundsStarted": rounds}


def demo_sessions(busy):
    main = Session("export-1", "Speed up the export job", 5_000, running=busy, goal=goal("Export 2 million rows in under a minute", rounds=3),
                   contextPressure={"pressureTokens": 42_800, "contextWindow": 128_000},
                   todos=[{"content": "Measure the current run", "status": "completed"},
                          {"content": "Stream rows instead of loading", "status": "completed"},
                          {"content": "Check memory on 2M rows", "status": "in_progress"},
                          {"content": "Update the runbook", "status": "pending"}])
    main.add("turn/start", {"turn": 1})
    main.ask("Which jobs run at night?")
    main.say(("text", "Three: the **export**, the backup and the index rebuild."))
    main.add("turn/end", {"turn": 1, "reason": {"kind": "completed"}})
    main.window = len(main.records)
    main.add("turn/start", {"turn": 2})
    main.ask("The nightly export takes 6 minutes. Find out why and fix it.")
    main.say(("reasoning", "The query returns every row at once, so most of the time may go to memory. I will measure first."))
    list(main.tool("read", {"path": "internal/export/writer.go"}, "package export"))
    list(main.tool("bash", {"command": "go test ./internal/export -bench . -benchmem"}, "BenchmarkExport-10   1   361204118 ns/op   2.1 GB/op"))
    main.say(("text", ANSWER))
    if not busy:
        main.add("turn/end", {"turn": 2, "reason": {"kind": "completed"}})
    sessions = [main, Session("profile-2", "Profile the CSV writer", 2 * MINUTE, parent="export-1", running=busy)]
    for key, title, ago, answer in [
        ("billing-3", "Rename the billing tables", 47, "Done, in **two migrations**, so that nothing has to stop."),
        ("flake-4", "Why does the login test flake?", 190, "It reads the clock **twice**. When midnight falls in between, the two dates differ:\n\n"
         "```python\ntoday = date.today()\nlogin(user)\nassert user.last_login == today  # not at 23:59:59\n```\n\nFreeze the clock in the fixture, and it can't happen."),
        ("notes-5", "Draft the 2.4 release notes", 1_600, "Here is a draft with **three** highlights."),
        ("retry-6", "Explain the retry queue", 4_500, "A job that fails waits, twice as long each time."),
    ]:
        session = Session(key, title, ago * MINUTE)
        session.ask(title)
        session.say(("text", answer))
        sessions.append(session)
    sessions[1].ask("Profile the CSV writer")
    sessions[1].say(("text", "Most of its time goes to `strconv`."))
    return {session.key: session for session in sessions}


class Host(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, busy=False, pause=0.05, port=0):
        super().__init__(("127.0.0.1", port), Handler)
        self.streams = set()
        self.sessions, self.pause, self.prompts, self.cancels = demo_sessions(busy), pause, [], []
        # What waits for a person, who gets to hear of it, and what they said.
        self.requests, self.answerers, self.answers = {}, [], []
        # How long /compact takes, in seconds.
        self.compacting = 0.5
        self.url = f"http://127.0.0.1:{self.server_port}/?token={TOKEN}"

    def handle_error(self, request, client_address):
        pass  # A mirror that quits drops its connections.

    def stop(self):
        """Goes away the way a DSH that crashed does, open connections included."""
        self.shutdown()
        self.server_close()
        for stream in list(self.streams):
            stream.shutdown(socket.SHUT_RDWR)

    def send(self, session, value):
        self.tell(session.watchers, value)

    def tell(self, watchers, value):
        for watcher in list(watchers):
            try:
                watcher(value)
            except OSError:
                watchers.remove(watcher)

    def ask(self, session, event, request):
        """Asks every mirror for a decision. The first answer counts, and the others hear that it is over."""
        key = str(uuid.uuid4())
        frame = {"type": "waterfall", "event": event, "eventId": key, "agentId": session.key, "request": request}
        self.requests[key] = frame
        self.tell(self.answerers, frame)
        return key

    def withdraw(self, key):
        """The request got its answer, or nobody needs one any more."""
        if self.requests.pop(key, None):
            self.tell(self.answerers, {"type": "cancel", "eventId": key})

    def ask_permission(self, session, command="go test ./internal/export -run TwoMillionRows", why="The full export writes 2.1 GB outside the project"):
        call = f"call-{len(session.records)}"
        self.send(session, session.add("tool/call", {"callId": call, "name": "bash", "arguments": json.dumps({"command": command})}))
        return call, self.ask(session, "approval/request", {"toolName": "bash", "callId": call, "reason": "escalate", "displayReason": {"en": why}})

    def run_if_allowed(self, session, output):
        """Waits for a person to allow the command. Says whether they did."""
        turn = session.turn
        call, request = self.ask_permission(session)
        while request in self.requests:
            time.sleep(0.02)
        if session.turn is not turn:
            return False
        allowed = bool(self.answers) and self.answers[-1].get("value") == "allowed-once"
        time.sleep(self.pause * 12)
        self.send(session, session.result(call, output if allowed else "The person said no.", not allowed))
        return allowed

    def answer(self, args):
        self.answers.append(args["outcome"])
        self.withdraw(args["eventId"])

    def command(self, session, line):
        """Runs a slash command. Without a result, the line is a prompt like any other."""
        name, _, rest = line[1:].partition(" ")
        run = f"cmd-{len(session.records)}"
        if name == "permission":
            kind, text = ("success", f"preset {rest}") if rest in PRESETS else ("error", f"unknown preset {rest}")
            change = ("permission/preset", {"preset": rest})
            session.values["permissions"] = {"currentValue": rest}
        elif name == "goal":
            old = session.values["goal"]
            if rest == "clear":
                new, change = None, ("goal/change", {"operation": "clear", "cleared": {"id": "goal-1"}})
            else:
                phase = {"pause": "paused", "resume": "active"}.get(rest)
                new = goal(old["goal"]["objective"], phase, old["roundsStarted"]) if phase else goal(rest)
                change = ("goal/change", {"operation": rest, **new})
            session.values["goal"] = new
            kind, text = "success", f"Goal {'cleared' if new is None else new['goal']['phase']}"
        elif name == "compact":
            time.sleep(self.compacting)
            kind, text, change = "success", "Compacted 11 history items (~4674 tokens).", None
        else:
            return {}
        self.send(session, session.add("command/run", {"commandId": run, "name": name, "args": rest}))
        if kind == "success" and change:
            self.send(session, session.add(*change))
        self.send(session, session.add("command/done", {"commandId": run, "kind": kind, "text": text}))
        return {"value": {"commandId": run, "result": {"kind": kind, "text": text}}}

    def stream(self, session, attempt, **parts):
        """Sends an answer word by word, and then as a record, the way DSH does."""
        def frame(kind, **more):
            self.send(session, {"type": "assistant-stream", "frame": {"type": kind, "attemptId": attempt, **more}})

        frame("start", revision=1)
        for block, (kind, text) in enumerate(parts.items()):
            frame("chunk", chunk={"type": "block-start", "index": block, "blockType": kind})
            for word in text.split(" "):
                time.sleep(self.pause)
                frame("chunk", chunk={"type": f"{kind}-delta", "index": block, "text": word + " "})
        frame("end", outcome={"kind": "committed"})
        self.send(session, session.say(*parts.items()))

    def reply(self, session, text, request):
        session.running, session.updated = True, now()
        # A turn that is stopped says no more, also when the next one has begun.
        turn = session.turn = object()
        self.send(session, session.add("turn/start", {"turn": 3}))
        self.send(session, session.ask(text, request))
        if "2M" in text:
            self.stream(session, request, reasoning=PROOF_THOUGHT)
            if self.run_if_allowed(session, "ok   ledger/internal/export   41.3s"):
                session.values["todos"] = [{**todo, "status": "completed"} for todo in session.values["todos"]]
                self.send(session, session.add("todo/write", {"todos": session.values["todos"]}))
                self.stream(session, request + "-2", text=PROOF)
                session.values["goal"] = goal(session.values["goal"]["goal"]["objective"], "complete", 3)
                self.send(session, session.add("goal/change", session.values["goal"]))
            elif session.turn is turn:
                self.stream(session, request + "-2", text="Then I leave it at the short test.")
        else:
            self.stream(session, request, reasoning="This is the demo, so I only repeat the prompt.", text=f"You said: {text}")
        if session.turn is turn:
            session.running, session.updated = False, now()
            self.send(session, session.add("turn/end", {"turn": 3, "reason": {"kind": "completed"}}))

    def call(self, method, args):
        """The fields of the reply. DSH leaves out `value` when a method has nothing to say."""
        if method == "$events/result":
            return self.answer(args) or {}
        if method == "commands/execute":
            return self.command(self.sessions[args["agentId"]], args["line"])
        return {"value": self.about(method, args.get("request", {}))}

    def about(self, method, request):
        if method == "session/list":
            return {"items": [session.listed() for session in self.sessions.values()]}
        if method == "session/create":
            session = Session(f"session-{uuid.uuid4()}", None)
            self.sessions[session.key] = session
            return {"sessionId": session.key, "agentPreset": "standard"}
        address = request.get("address", request)
        session = self.sessions[address.get("childSessionId") or address["sessionId"]]
        if method == "session/projections":
            return {"values": session.values}
        if method == "session/events":
            older = [r for r in session.records[: session.window] if r["event"]["seq"] < request["beforeSeq"]]
            return {"records": older, "hasMore": False}
        if method == "session/cancel":
            self.cancels.append(session.key)
            session.running, session.turn = False, None
            for key in [key for key, frame in self.requests.items() if frame["agentId"] == session.key]:
                self.withdraw(key)
            self.send(session, session.add("turn/end", {"turn": 2, "reason": {"kind": "cancelled"}}))
            return {"accepted": True}
        if method == "session/prompt":
            text = request["content"][0]["text"]
            self.prompts.append((session.key, request["mode"], text))
            threading.Thread(target=self.reply, args=(session, text, request["requestId"]), daemon=True).start()
            return {"accepted": True}
        raise KeyError(method)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def answer(self, status, body=b"", **headers):
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.headers.get("Cookie") != COOKIE:
            return self.answer(401)
        args = body["payload"]["args"]
        try:
            result = {"ok": True, **self.server.call(body["method"], args)}
        except KeyError as missing:
            result = {"ok": False, "error": {"code": "demo/unknown", "message": f"The demo doesn't have {missing}"}}
        reply = {"type": "server-response", "rpcId": body["rpcId"], "result": result}
        self.answer(200, json.dumps(reply).encode(), Content_Type="application/json")

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/connect":
            if parse_qs(url.query).get("token") != [TOKEN]:
                return self.answer(401)
            return self.answer(303, Location="/", Set_Cookie=f"{COOKIE}; HttpOnly")
        if url.path != "/api/remote.mux" or self.headers.get("Cookie") != COOKIE:
            return self.answer(404)
        key = self.headers["Sec-WebSocket-Key"] + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
        self.send_response(101)
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", base64.b64encode(hashlib.sha1(key.encode()).digest()).decode())
        self.end_headers()
        self.close_connection = True
        self.server.streams.add(self.connection)
        self.lock, self.watching = threading.Lock(), {}
        try:
            self.stream()
        finally:
            self.server.streams.discard(self.connection)
            for stream in list(self.watching):
                self.forget(stream)

    def forget(self, stream):
        watchers, watcher = self.watching.pop(stream, ([], None))
        if watcher in watchers:
            watchers.remove(watcher)

    def write_frame(self, opcode, data):
        size = len(data)
        head = bytes([size]) if size < 126 else b"\x7e" + struct.pack(">H", size) if size < 65536 else b"\x7f" + struct.pack(">Q", size)
        with self.lock:
            self.wfile.write(bytes([0x80 | opcode]) + head + data)

    def stream(self):
        """Serves the WebSocket until the mirror closes it. Its messages are short, so each is one frame."""
        while True:
            head = self.rfile.read(2)
            if len(head) < 2:
                return
            size = head[1] & 0x7F
            if size == 126:
                size = struct.unpack(">H", self.rfile.read(2))[0]
            mask = self.rfile.read(4)
            data = bytes(b ^ mask[i % 4] for i, b in enumerate(self.rfile.read(size)))
            if head[0] & 0xF == 8:
                return self.write_frame(8, data)
            if head[0] & 0xF == 9:
                self.write_frame(10, data)
            if head[0] & 0xF != 1:
                continue
            message = json.loads(data)
            stream = message["streamId"]
            if message["type"] == "cancel":
                self.forget(stream)
            if message["type"] == "open":
                def watcher(value, stream=stream):
                    self.write_frame(1, json.dumps({"type": "item", "streamId": stream, "value": value}).encode())

                if message["endpoint"] == "$events":
                    self.watching[stream] = (self.server.answerers, watcher)
                    watcher({"type": "ready", "clientId": str(uuid.uuid4()), "host": {"home": "/home/sam"}})
                    for request in list(self.server.requests.values()):
                        watcher(request)
                    self.server.answerers.append(watcher)
                    continue
                address = message["payload"]["args"]["request"]["address"]
                session = self.server.sessions[address.get("childSessionId") or address["sessionId"]]

                self.watching[stream] = (session.watchers, watcher)
                watcher(session.snapshot())
                session.watchers.append(watcher)


if __name__ == "__main__":
    host = Host(busy="--busy" in sys.argv or "--ask" in sys.argv)
    if "--ask" in sys.argv:
        host.ask_permission(host.sessions["export-1"])
    print(f"dsh web: {host.url}", flush=True)
    try:
        host.serve_forever()
    except KeyboardInterrupt:
        pass
