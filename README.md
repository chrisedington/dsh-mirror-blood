<div align="center">

<img src="docs/logo.svg" width="150" alt="DSH, standing on its own reflection">

# DSH Mirror in Blood

**Your [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) sessions in the terminal: live, in colour, in one 3 MB program.**

[![CI](https://github.com/chrisedington/dsh-mirror-blood/actions/workflows/ci.yml/badge.svg)](https://github.com/chrisedington/dsh-mirror-blood/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/chrisedington/dsh-mirror-blood?color=ff4d67)](https://github.com/chrisedington/dsh-mirror-blood/releases/latest)
[![Written in Blood](https://img.shields.io/badge/written_in-Blood-ff4d67)](https://blood-lang.org/)
[![MIT](https://img.shields.io/badge/license-MIT-8b7f93)](LICENSE)

</div>

![A session with a highlighted code block, a table and a checklist. Beside it are the session list, todos, the goal and how full the context is.](docs/preview.svg)

## Start

```sh
curl -fsSL https://raw.githubusercontent.com/chrisedington/dsh-mirror-blood/main/install.sh | sh
```

Then, in your project's folder:

```sh
dsh-mirror-blood
```

It starts DSH for you, opens your newest session and stops DSH when you quit. Your sessions are kept. DSH itself needs [Node.js](https://nodejs.org), and its first start downloads it.

The program runs on Macs with Apple silicon and on Linux (x64 and arm64, with glibc 2.36 or newer: Debian 12, Ubuntu 24.04, Fedora 37 and later). The installer checks the download and puts it in `~/.local/bin`. You can also take it from the [releases](https://github.com/chrisedington/dsh-mirror-blood/releases/latest) yourself.

## What you get

- **The session as it happens.** Prompts, answers, reasoning and tool calls stream in while DSH works.
- **Markdown that looks like Markdown.** Highlighted code, diffs, tables, nested lists and checklists, drawn while they're still being written.
- **A way to join in.** Send a prompt, queue it behind the running turn, steer that turn, or stop it.
- **All your sessions.** Type to search them. Subagents stand under the session that started them.
- **The whole story.** Older messages load when you scroll up to them.
- **The state of things.** Todos, the goal, the model and how full its context is.
- **Any size.** On a narrow screen, such as a phone, the sessions and the chat take turns.
- **It comes back.** After a lost connection it connects again by itself and keeps what you were typing.

<p align="center">
  <img src="docs/phone.svg" width="44%" alt="The same session on a screen of 50 columns">
  &nbsp;
  <img src="docs/phone-sessions.svg" width="44%" alt="The session list on the same screen, with a search field">
</p>

DSH stays the only agent. The mirror shows what DSH does and passes your prompts on. It runs no model, keeps no copy of your sessions and writes no files.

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
| Enter | Send the prompt |
| Alt+Enter | Start a new line. Shift+Enter does too, in terminals that tell it apart from Enter |
| Ctrl+C | Stop the turn; twice quits |
| Ctrl+S | Switch between queueing prompts and steering the running turn |
| Ctrl+B, Tab | Find and open a session |
| Ctrl+L | Copy DSH's address, to open it in a browser |
| Ctrl+R | Refresh the list and the session |
| PgUp, PgDn, wheel | Scroll |
| Ctrl+G | Jump to the end |
| Ctrl+O | Load older messages |
| Ctrl+T | Show or hide reasoning |
| Ctrl+E | Open or close tool calls |
| F1 | Show the keys |

## Two mirrors

[`dsh-tui-mirror`](https://github.com/chrisedington/dsh-tui-mirror) does the same job in TypeScript. Pick the one that suits you:

| | This one | `dsh-tui-mirror` |
| --- | --- | --- |
| Install | One program | `npx dsh-tui-mirror`, with Node.js 26.4 or newer |
| Until a session shows | 8 ms | 149 ms |
| Memory | 5 MB | 148 MB |
| Only there | | A command palette, a light theme, copying a reply, opening in a [Rex](https://www.superlogical.com/rex/docs/) tab |

The figures are the middle one of five runs with the [demo host](demo/host.py) on a Mac with Apple silicon.

## Security

- The token gives full use of your DSH, so it is never shown, logged or saved. It leaves the program in two ways: to DSH, and to your clipboard when you press Ctrl+L.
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
