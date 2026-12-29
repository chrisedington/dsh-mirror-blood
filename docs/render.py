#!/usr/bin/env python3
"""Turns a terminal screen into an SVG.

    tmux capture-pane -e -p -N -t mirror | docs/render.py "DSH Mirror" > docs/preview.svg

Lines and blocks are drawn as shapes, so they meet whatever font the reader has.
"""
import re
import sys
import unicodedata
from html import escape

CELL_W, CELL_H, FONT = 9, 21, 15
PAD, BAR = 14, 38
INK, GROUND, EDGE = "#d8d1dc", "#110e14", "#37303d"
FONTS = "ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono','Liberation Mono',monospace"
# How far each block reaches from the left, or from the top or bottom, in eighths of a cell.
LEFT = {c: 8 - i for i, c in enumerate("█▉▊▋▌▍▎▏")}
# Which halves of a cell a line character reaches: left, right, up, down.
LINES = {"─": "lr", "│": "ud", "┼": "lrud", "├": "rud", "┤": "lud", "┬": "lrd", "┴": "lru"}
HEAVY, DOTTED = {"━": "lr"}, {"┊": "ud"}
CORNERS = {"╭": (1, 1), "╮": (-1, 1), "╰": (1, -1), "╯": (-1, -1)}


def width(char):
    if unicodedata.combining(char):
        return 0
    return 2 if unicodedata.east_asian_width(char) in "WF" else 1


def parse(text):
    """Rows of (character, foreground, background, attributes)."""
    fg, bg, attrs, rows = INK, GROUND, set(), []
    for line in text.rstrip("\n").split("\n"):
        row = []
        for code, char in re.findall(r"\x1b\[([\d;:]*)m|([^\x1b])", line):
            if char:
                row.append((char, fg, bg, frozenset(attrs)))
                continue
            parts = [int(p or 0) for p in re.split("[;:]", code)] if code else [0]
            while parts:
                p = parts.pop(0)
                if p == 0:
                    fg, bg, attrs = INK, GROUND, set()
                elif p in (38, 48) and parts[:1] == [2]:
                    color = "#%02x%02x%02x" % tuple(parts[1:4])
                    fg, bg = (color, bg) if p == 38 else (fg, color)
                    parts = parts[4:]
                elif p == 39:
                    fg = INK
                elif p == 49:
                    bg = GROUND
                elif p in (1, 3, 4, 9):
                    attrs.add(p)
                elif p in (22, 23, 24, 29):
                    attrs.discard({22: 1, 23: 3, 24: 4, 29: 9}[p])
        rows.append(row)
    return rows


def shape(char, x, y, color):
    """The SVG for a block or line character, or None for ordinary text."""
    mid_x, mid_y = x + CELL_W / 2, y + CELL_H / 2
    if char in LEFT:
        return f'<rect x="{x}" y="{y}" width="{CELL_W * LEFT[char] / 8:g}" height="{CELL_H}" fill="{color}"/>'
    if char in "▀▄":
        return f'<rect x="{x}" y="{y if char == "▀" else mid_y:g}" width="{CELL_W}" height="{CELL_H / 2:g}" fill="{color}"/>'
    style = ' stroke-width="3"' if char in HEAVY else ' stroke-dasharray="3 4"' if char in DOTTED else ""
    sides = {**LINES, **HEAVY, **DOTTED}.get(char)
    if sides:
        ends = {"l": (x, mid_y), "r": (x + CELL_W, mid_y), "u": (mid_x, y), "d": (mid_x, y + CELL_H)}
        path = "".join(f"M{mid_x:g} {mid_y:g}L{ends[e][0]:g} {ends[e][1]:g}" for e in sides)
    elif char in CORNERS:
        dx, dy = CORNERS[char]
        path = f"M{mid_x + dx * CELL_W / 2:g} {mid_y:g}Q{mid_x:g} {mid_y:g} {mid_x:g} {mid_y + dy * CELL_H / 2:g}"
    else:
        return None
    return f'<path d="{path}" stroke="{color}" fill="none"{style}/>'


def render(rows, title):
    cols = max(sum(width(c[0]) for c in row) for row in rows)
    wide, tall = cols * CELL_W + 2 * PAD, len(rows) * CELL_H + BAR + PAD
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} {tall}" width="{wide}" height="{tall}" role="img" aria-label="{escape(title)}">',
        f'<rect x=".5" y=".5" width="{wide - 1}" height="{tall - 1}" rx="12" fill="{GROUND}" stroke="{EDGE}"/>',
        *(f'<circle cx="{22 + i * 20}" cy="19" r="6" fill="{EDGE}"/>' for i in range(3)),
        f'<g font-family="{FONTS}" font-size="{FONT}" xml:space="preserve">',
        f'<text x="{wide / 2:g}" y="24" text-anchor="middle" font-size="13" fill="#a398aa">{escape(title)}</text>',
    ]
    for r, row in enumerate(rows):
        y, x, grounds, marks, runs = BAR + r * CELL_H, PAD, [], [], []
        for char, fg, bg, attrs in row:
            cells = width(char) * CELL_W
            if bg != GROUND:
                if grounds and grounds[-1][2] == bg and grounds[-1][0] + grounds[-1][1] == x:
                    grounds[-1][1] += cells
                else:
                    grounds.append([x, cells, bg])
            drawn = shape(char, x, y, fg)
            if drawn:
                marks.append(drawn)
            elif char != " ":
                # One element for each word: every viewer then puts it in the right cell.
                if runs and runs[-1][0] == (fg, attrs) and runs[-1][3] == x:
                    runs[-1][1] += char
                    runs[-1][3] += cells
                else:
                    runs.append([(fg, attrs), char, x, x + cells])
            x += cells
        out += [f'<rect x="{gx}" y="{y}" width="{gw}" height="{CELL_H}" fill="{color}"/>' for gx, gw, color in grounds]
        out += marks
        for (fg, attrs), word, start, end in runs:
            extra = ' font-weight="700"' * (1 in attrs) + ' font-style="italic"' * (3 in attrs)
            lines = " ".join(name for code, name in ((4, "underline"), (9, "line-through")) if code in attrs)
            extra += f' text-decoration="{lines}"' if lines else ""
            out.append(f'<text x="{start}" y="{y + 15}" textLength="{end - start}" fill="{fg}"{extra}>{escape(word)}</text>')
    return "\n".join([*out, "</g>", "</svg>", ""])


if __name__ == "__main__":
    sys.stdout.write(render(parse(sys.stdin.read()), sys.argv[1] if len(sys.argv) > 1 else "DSH Mirror"))
