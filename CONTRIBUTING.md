# Contributing

Bug reports, ideas and pull requests are welcome. Please be kind; see the [code of conduct](CODE_OF_CONDUCT.md).

## Two rules

- **The mirror only mirrors.** It shows what DSH does and passes prompts and answers on. It runs no model and no tools, and it stores nothing.
- **Never share a real DSH address or token**, in code, issues or pictures. The demo host has made-up sessions for all of that.

## Checks

```sh
blood check
blood test
blood build -o dsh-mirror-blood
demo/check.py ./dsh-mirror-blood
```

The last one drives the built program in a terminal of its own and reads its screen. It takes a few seconds and needs Python 3.9 or newer. CI runs all four on macOS and Linux.

## Where things are

The program is in `src/`, with its tests beside it in `*_tests.blood`.

| File | What it holds |
| --- | --- |
| `main.blood` | Options, and the screen with its tasks beside it |
| `host.blood` | Starts `dsh web`, reads its address and stops it again |
| `net.blood` | One task for the live WebSocket, one for prompts and commands, and one for the other calls |
| `web.blood` | Opens the browser |
| `link_state.blood` | The states of the connection, and every allowed move between them |
| `wire.blood`, `target.blood`, `ids.blood` | DSH's messages, addresses and IDs |
| `timeline.blood`, `goal.blood`, `todo.blood` | Turn DSH's events into a transcript, with the goal and the todos beside it |
| `app.blood` | What the program knows and how it reacts, without a terminal or a network |
| `action.blood`, `permission.blood` | Every command in one table, which the keys, the menu and the help share, and the permissions |
| `keys.blood`, `history.blood`, `picker.blood` | Who gets a key, earlier prompts, and lists that a person picks from |
| `ask.blood`, `requests.blood` | What DSH asks, the states of a request, and how it gets its answer |
| `transcript.blood`, `markdown.blood`, `lines.blood` | Lay the transcript out as lines |
| `screen.blood`, `sidebar.blood`, `dock.blood`, `panels.blood`, `states.blood`, `palette.blood` | Draw it: `dock.blood` has what stands around the prompt, and `panels.blood` the boxes that open over it |
| `demo/host.py`, `demo/check.py` | A stand-in for DSH, and the checks that use it |
| `docs/record.py`, `docs/render.py` | Make the pictures |

`app.blood` leaves its orders in an outbox instead of carrying them out, so most behaviour can be tested without a terminal or a network. A new state of the connection goes into the table in `link_state.blood`, with its way out. A new command goes into `ENTRIES` in `action.blood`.

DSH may add events and fields at any time. Ignore the ones you don't know; they must never break the mirror.

## Pictures

The pictures in the README are recordings of the real program with the demo host. After a visible change, make them again. It takes about 20 seconds and needs tmux:

```sh
docs/record.py ./dsh-mirror-blood
```

## Releases

Change `VERSION` in `src/main.blood` and `version` in `package.blood`, describe the release in [CHANGELOG.md](CHANGELOG.md), and push a tag such as `v0.2.0`. CI builds, checks and publishes it.
