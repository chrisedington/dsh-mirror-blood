# Contributing

Bug reports, ideas and pull requests are welcome. Please be kind; see the [code of conduct](CODE_OF_CONDUCT.md).

## Two rules

- **The mirror only mirrors.** It shows what DSH does and passes prompts on. It runs no model and no tools, and it stores nothing.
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

| File | What it holds |
| --- | --- |
| `main.blood` | Options, and the screen with its tasks beside it |
| `host.blood` | Starts `dsh web`, reads its address and stops it again |
| `net.blood` | One task for the live WebSocket, one for the calls |
| `link_state.blood` | The states of the connection, and every allowed move between them |
| `wire.blood`, `target.blood`, `ids.blood` | DSH's messages, addresses and IDs |
| `timeline.blood` | Turns DSH's events into a transcript |
| `app.blood` | What the program knows and how it reacts, without a terminal or a network |
| `transcript.blood`, `markdown.blood`, `lines.blood` | Lay the transcript out as lines |
| `screen.blood`, `sidebar.blood`, `states.blood`, `palette.blood` | Draw it |
| `demo/host.py`, `demo/check.py` | A stand-in for DSH, and the checks that use it |

`app.blood` leaves its orders in an outbox instead of carrying them out, so most behaviour can be tested without a terminal or a network. A new state of the connection goes into the table in `link_state.blood`, with its way out.

DSH may add events and fields at any time. Ignore the ones you don't know; they must never break the mirror.

## Pictures

The pictures in `docs/` are real screens of the demo:

```sh
tmux new-session -d -s mirror -x 124 -y 36 "env COLORTERM=truecolor DSH_MIRROR_URL='…' ./dsh-mirror-blood"
tmux capture-pane -e -p -N -t mirror | docs/render.py "DSH Mirror" > docs/preview.svg
```

## Releases

Change `VERSION` in `main.blood`, describe the release in [CHANGELOG.md](CHANGELOG.md), and push a tag such as `v0.2.0`. CI builds, checks and publishes it.
