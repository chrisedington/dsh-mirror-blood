#!/usr/bin/env python3
"""A stand-in for `dsh web` with made-up sessions, to try the mirror or test it without DSH.

    demo/host.py            prints the address to follow
    demo/host.py --busy     the first session's turn is still running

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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

TOKEN, COOKIE = "demo-token", "demo=1"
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
        self.key, self.parent, self.running = key, parent, running
        self.updated = now() - ago
        self.values = {"title": title, "modelSelection": {"lastUsed": {"model": MODEL}}, **values}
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
        yield self.add("tool/result", {"message": {"toolCallId": call, "isError": False, "content": [{"type": "text", "text": result}]}})

    def listed(self):
        origin = {"origin": "subagent", "parentSessionId": self.parent} if self.parent else {}
        return {"sessionId": self.key, "cwd": "/home/sam/ledger", "updatedAt": self.updated, "running": self.running,
                "blank": False, "projections": {"values": {"title": self.values["title"]}}, **origin}

    def snapshot(self):
        return {"type": "snapshot", "header": {"id": self.key, "cwd": "/home/sam/ledger"}, "hasMore": self.window > 0,
                "projections": {"values": self.values}, "records": self.records[self.window:]}


def demo_sessions(busy):
    main = Session("export-1", "Speed up the export job", 5_000, running=busy, goal={"goal": {"objective": "Export 2 million rows in under a minute"}},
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
        for watcher in list(session.watchers):
            try:
                watcher(value)
            except OSError:
                session.watchers.remove(watcher)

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
        self.send(session, session.add("turn/start", {"turn": 3}))
        self.send(session, session.ask(text, request))
        if "2M" in text:
            self.stream(session, request, reasoning=PROOF_THOUGHT)
            for record in session.tool("bash", {"command": "go test ./internal/export -run TwoMillionRows"}, "ok   ledger/internal/export   41.3s"):
                self.send(session, record)
                time.sleep(self.pause * 12)
            session.values["todos"] = [{**todo, "status": "completed"} for todo in session.values["todos"]]
            self.send(session, session.add("todo/write", {"todos": session.values["todos"]}))
            self.stream(session, request + "-2", text=PROOF)
        else:
            self.stream(session, request, reasoning="This is the demo, so I only repeat the prompt.", text=f"You said: {text}")
        session.running, session.updated = False, now()
        self.send(session, session.add("turn/end", {"turn": 3, "reason": {"kind": "completed"}}))

    def call(self, method, request):
        if method == "session/list":
            return {"items": [session.listed() for session in self.sessions.values()]}
        address = request.get("address", request)
        session = self.sessions[address.get("childSessionId") or address["sessionId"]]
        if method == "session/projections":
            return {"values": session.values}
        if method == "session/events":
            older = [r for r in session.records[: session.window] if r["event"]["seq"] < request["beforeSeq"]]
            return {"records": older, "hasMore": False}
        if method == "session/cancel":
            self.cancels.append(session.key)
            session.running = False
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
            result = {"ok": True, "value": self.server.call(body["method"], args.get("request", {}))}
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
        try:
            self.stream()
        finally:
            self.server.streams.discard(self.connection)

    def write_frame(self, opcode, data):
        size = len(data)
        head = bytes([size]) if size < 126 else b"\x7e" + struct.pack(">H", size) if size < 65536 else b"\x7f" + struct.pack(">Q", size)
        with self.lock:
            self.wfile.write(bytes([0x80 | opcode]) + head + data)

    def stream(self):
        """Serves the WebSocket until the mirror closes it. Its messages are short, so each is one frame."""
        self.lock, streams = threading.Lock(), {}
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
            if message["type"] == "cancel" and stream in streams:
                session, watcher = streams.pop(stream)
                if watcher in session.watchers:
                    session.watchers.remove(watcher)
            if message["type"] == "open":
                address = message["payload"]["args"]["request"]["address"]
                session = self.server.sessions[address.get("childSessionId") or address["sessionId"]]

                def watcher(value, stream=stream):
                    self.write_frame(1, json.dumps({"type": "item", "streamId": stream, "value": value}).encode())

                streams[stream] = (session, watcher)
                watcher(session.snapshot())
                session.watchers.append(watcher)


if __name__ == "__main__":
    host = Host(busy="--busy" in sys.argv)
    print(f"dsh web: {host.url}", flush=True)
    try:
        host.serve_forever()
    except KeyboardInterrupt:
        pass
