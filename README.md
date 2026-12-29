# DSH Mirror in Blood

An unofficial terminal client for [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (DSH), written in [Blood](https://blood-lang.org/). It follows a session that DSH is running and sends your prompts to it. DSH stays the only agent: this program runs no model and writes no files.

> **This is an experiment.** Blood is a young language that changes between versions without staying compatible. To just use a mirror, install [`dsh-tui-mirror`](https://github.com/chrisedington/dsh-tui-mirror), which does more: `npx dsh-tui-mirror`.

```text
 DSH Mirror  Release readiness                                                              ● live
 Sessions                         ▌ You
   Release readiness              ▌ Show me the release checklist.
   Refactor auth flow
 ↳ Inspect dependencies           ┊ I should inspect the repository files before answering.

                                    Here is the current **release checklist**:

                                    - [x] Version bumped
                                    - [ ] Publish notes

                                  ✓ read  CHECKLIST.md
╭──────────────────────────────────────────────────────────────────────────────────────────────────╮
│ Type a prompt. Alt+Enter starts a new line.                                                      │
╰──────────────────────────────────────────────────────────────────────────────────────────────────╯
 Enter send  Ctrl+B sessions  Ctrl+C quit  F1 all keys  Ctrl+E tools  Ctrl+T reasoning
```

## Build and run

It's tested on macOS with Blood 0.0.26. The [Blood site](https://blood-lang.org/) says how to install it. Then:

```sh
git clone https://github.com/chrisedington/dsh-mirror-blood
cd dsh-mirror-blood
blood build -o dsh-mirror-blood
```

Start DSH, and copy the whole URL from its `dsh web:` line, with `?token=…` in it:

```sh
npx @deepseek-ai/dsh web
```

In another terminal:

```sh
./dsh-mirror-blood --url 'http://127.0.0.1:3080/?token=…'
```

The token gives full use of your DSH, and other users of the computer can see a program's arguments. Set `DSH_MIRROR_URL` instead of `--url` to keep it out of them. `--session ID` opens one session, by its ID or the start of it.

## What it does

- Follows a session live: prompts, answers, reasoning, tool calls and failures.
- Sends prompts, and stops a running turn.
- Lists your sessions and switches between them. Subagents' sessions can be watched, not prompted.
- Connects again by itself after a lost connection. If DSH restarted, it says that you need the new URL.

It doesn't do these yet; `dsh-tui-mirror` does:

- Start DSH for you.
- Load messages from before the most recent ones.
- Draw Markdown. You see the text as the model wrote it.
- Steer a running turn, search sessions, copy to the clipboard, or show todos and goals.

## Keys

| Key | What it does |
| --- | --- |
| Enter | Send the prompt |
| Alt+Enter | Start a new line. Shift+Enter does too, in terminals that tell it apart from Enter |
| Ctrl+B, Tab | Go to the session list and back |
| Ctrl+R | Refresh the list and the session |
| Ctrl+T | Show or hide reasoning |
| Ctrl+E | Open or close tool calls |
| PgUp, PgDn, wheel | Scroll |
| Ctrl+G | Jump to the end |
| Ctrl+C | Stop the turn; twice quits |
| F1 | Show the keys |

## Security

- The token is never printed, logged or saved, and error messages leave the URL out.
- Text from a session can't send control sequences to your terminal.
- Use it with a DSH on your own computer. Over plain `http://` to another machine, anyone on the way can read the token. Blood's TLS, which `https://` would use, hasn't been audited.

## How it's built

| File | What it holds |
| --- | --- |
| `main.blood` | Options, and the screen with two network tasks beside it |
| `net.blood` | One task for the live WebSocket, one for the calls |
| `link_state.blood` | The states of the connection, and every allowed move between them |
| `wire.blood`, `target.blood` | DSH's messages and addresses |
| `timeline.blood` | Turns DSH's events into a transcript |
| `app.blood` | What the program knows and how it reacts, without a terminal or a network |
| `lines.blood`, `screen.blood` | Layout and drawing |

```sh
blood check
blood test
```

To try it without DSH, run the mock host from [`dsh-tui-mirror`](https://github.com/chrisedington/dsh-tui-mirror): `bun install`, then `bun scripts/mock-dsh.ts`.

## License

[MIT](LICENSE). Not affiliated with DeepSeek.
