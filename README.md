<div align="center">

<img src="docs/logo.svg" width="160" alt="DSH, standing on its own reflection">

<h1>DSH Mirror in Blood</h1>

**Watch [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) work, and join in, from your terminal.**<br>
One small native program, written in [Blood](https://blood-lang.org/).

[![CI](https://github.com/chrisedington/dsh-mirror-blood/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/chrisedington/dsh-mirror-blood/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/chrisedington/dsh-mirror-blood?color=ff4d67)](https://github.com/chrisedington/dsh-mirror-blood/releases/latest)
[![Written in Blood](https://img.shields.io/badge/written_in-Blood-ff4d67)](https://blood-lang.org/)
[![MIT](https://img.shields.io/badge/license-MIT-8b7f93)](LICENSE)

[Install](#install) · [What you get](#what-you-get) · [Keys](#keys) · [Two mirrors](#two-mirrors) · [Security](#security) · [Contribute](CONTRIBUTING.md)

</div>

![A prompt is typed. DSH thinks, runs a test and streams its answer, with a highlighted diff, while the todos beside it tick off. Then a search opens another session.](docs/preview.svg)

<div align="center">

| 8 ms | 5 MB | 3 MB | 0 |
| :---: | :---: | :---: | :---: |
| from start to your session | of memory | on disk | files written |

</div>

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/chrisedington/dsh-mirror-blood/main/install.sh | sh
```

Then, in your project's folder:

```sh
dsh-mirror-blood
```

That's all. It starts DSH for you, opens your newest session and stops DSH when you quit. Your sessions are kept.

<details>
<summary>What it needs, and other ways to install it</summary>

<br>

- A Mac with Apple silicon, or Linux on x64 or arm64 with glibc 2.36 or newer: Debian 12, Ubuntu 24.04, Fedora 37 and later.
- [Node.js](https://nodejs.org), because DSH needs it. The first start downloads DSH, which can take a minute.

The installer checks the download against its checksum and puts the program in `~/.local/bin`. `BIN=/some/folder` changes the place. You can also take the program from the [releases](https://github.com/chrisedington/dsh-mirror-blood/releases/latest), or [build it yourself](#build-it-yourself).

</details>

## What you get

- **The session as it happens.** Prompts, answers, reasoning and tool calls stream in while DSH works.
- **Markdown, drawn properly.** Highlighted code, diffs, tables, nested lists and checklists, even while they're still being written.
- **A way to join in.** Send a prompt, queue it behind the running turn, steer that turn, or stop it.
- **All your sessions.** Type to search them. Subagents stand under the session that started them.
- **The whole story.** Older messages load when you scroll up to them.
- **The state of things.** Todos, the goal, the model and how full its context is.
- **A connection that comes back.** It reconnects by itself and keeps what you were typing.
- **Room for your phone.** On a narrow screen, the sessions and the chat take turns:

<p align="center">
  <img src="docs/phone.svg" width="44%" alt="The same session on a screen of 50 columns">
  &nbsp;
  <img src="docs/phone-sessions.svg" width="44%" alt="The session list on the same screen, with a search field">
</p>

DSH stays the only agent. The mirror shows what DSH does and passes your prompts on. It runs no model and keeps no copy of your sessions.

## Follow a DSH that is already running

Copy the whole address from its `dsh web:` line, with `?token=…` in it:

```sh
dsh-mirror-blood --url 'http://127.0.0.1:3080/?token=…'
```

That DSH keeps running when you quit.

| Option | What it does |
| --- | --- |
| `-u`, `--url URL` | Follow the DSH at this address. `DSH_MIRROR_URL` does the same, and keeps the token out of `ps` |
| `-p`, `--port PORT` | The port for the DSH it starts; `0` takes any that is free |
| `-s`, `--session ID` | Open this session, by its ID or the start of it |
| `-r`, `--read-only` | Only watch: no prompts, and no stopping a turn |

## Keys

| Key | What it does |
| --- | --- |
| <kbd>Enter</kbd> | Send the prompt |
| <kbd>Alt</kbd>+<kbd>Enter</kbd> | Start a new line. <kbd>Shift</kbd>+<kbd>Enter</kbd> does too, in terminals that tell it apart from <kbd>Enter</kbd> |
| <kbd>Ctrl</kbd>+<kbd>C</kbd> | Stop the turn; twice quits |
| <kbd>Ctrl</kbd>+<kbd>S</kbd> | Switch between queueing prompts and steering the running turn |
| <kbd>Ctrl</kbd>+<kbd>B</kbd> or <kbd>Tab</kbd> | Find and open a session |
| <kbd>Ctrl</kbd>+<kbd>L</kbd> | Copy DSH's address, to open it in a browser |
| <kbd>Ctrl</kbd>+<kbd>R</kbd> | Refresh the list and the session |
| <kbd>PgUp</kbd>, <kbd>PgDn</kbd> or the wheel | Scroll |
| <kbd>Ctrl</kbd>+<kbd>G</kbd> | Jump to the end |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | Load older messages |
| <kbd>Ctrl</kbd>+<kbd>T</kbd> | Show or hide reasoning |
| <kbd>Ctrl</kbd>+<kbd>E</kbd> | Open or close tool calls |
| <kbd>F1</kbd> | Show the keys |

## Two mirrors

[`dsh-tui-mirror`](https://github.com/chrisedington/dsh-tui-mirror) does the same job in TypeScript. Pick the one that suits you:

| | This one | `dsh-tui-mirror` |
| --- | --- | --- |
| Install | One program | `npx dsh-tui-mirror`, with Node.js 26.4 or newer |
| From start to a session | 8 ms | 149 ms |
| Memory | 5 MB | 148 MB |
| Only there | | A command palette, a light theme, copying a reply, opening in a [Rex](https://www.superlogical.com/rex/docs/) tab |

Each figure is the middle one of five runs on a Mac with Apple silicon, following the [demo host](demo/host.py). Starting DSH itself takes a few seconds more with either.

## Why Blood?

In Blood, a function says in its signature what it may reach. Only one function here can start a program, and this is how it begins:

```rust
pub fn run_host(options: HostOptions, stop: Channel<u8>, …)
    needs { std.sys.Process, std.sys.Clock, terminal.TermWakeSys } {
```

The code that reads and draws your sessions doesn't ask for `Process` or for the network, so the compiler rejects any attempt to use them there. For a program that shows text from an AI agent, that's a good property to have.

The connection is a small [state machine](src/link_state.blood) in one table, and a test goes through every state and event.

## Security

- The token gives full use of your DSH, so it is never shown, logged or saved. It leaves the program in two ways: to DSH, and to your clipboard when you press <kbd>Ctrl</kbd>+<kbd>L</kbd>.
- Text from a session can't send control sequences to your terminal.
- DSH is started from your home folder, so a project can't slip in a fake one.
- Follow a DSH on your own computer. Over plain `http://` to another machine, anyone on the way can read the token. Blood's TLS, which `https://` would use, hasn't been audited.

[SECURITY.md](SECURITY.md) says how to report a problem.

## Build it yourself

You need [Blood](https://blood-lang.org/) 0.0.26 and, on Linux, Clang 16 or newer. Blood is young and changes between versions without staying compatible, so use exactly that one:

```sh
curl -fsSL https://blood-lang.org/install.sh | sh -s -- --version 0.0.26
git clone https://github.com/chrisedington/dsh-mirror-blood
cd dsh-mirror-blood
blood build -o dsh-mirror-blood
```

To try it without DSH, start the demo host, which has made-up sessions, and follow the address that it prints:

```sh
demo/host.py --busy
```

[CONTRIBUTING.md](CONTRIBUTING.md) has the checks and a map of the code.

## License

[MIT](LICENSE). This is an unofficial project, not affiliated with DeepSeek.
