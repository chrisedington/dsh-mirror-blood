# Changelog

## 0.3.0

- Brings back earlier prompts with Up and Down, and keeps what you were typing.
- Starts new sessions (Ctrl+N). With no session open, the first prompt starts one.
- Opens DSH in the browser (Ctrl+O).
- Changes a session's permissions (Shift+Tab): Read Only, Workspace Write or Full Access.
- Shows DSH's requests and questions, and sends your answers.
- Shows the goal in a bar, with its round and state.
- Finds every command in one menu (Ctrl+P), and passes slash commands on to DSH.
- Copies the last answer, from the menu.

Ctrl+O used to load older messages. They now load when you scroll to the top, or from the menu.

## 0.2.0

The first release with ready-made programs, for Macs with Apple silicon and for Linux.

- Starts DSH by itself and stops it again. `--port` picks the port.
- Draws Markdown: highlighted code, diffs, tables, lists, checklists, quotes and links.
- Has a look of its own, with a first screen that says what is going on.
- Finds sessions as you type, and keeps the list up to date by itself.
- Loads older messages when you scroll up to them.
- Steers a running turn (Ctrl+S), copies DSH's address (Ctrl+L) and can only watch (`--read-only`).
- Shows todos, the goal, the project and how full the model's context is.

## 0.1.0

- Follows a session, sends prompts, stops turns and switches between sessions.
