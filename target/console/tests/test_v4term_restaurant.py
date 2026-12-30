#!/usr/bin/env python3
# Copyright (c) 2025 Martin R. Raumann
# SPDX-License-Identifier: BSD-3-Clause
"""
Restaurant's Act II on the console's V4 terminal player, on a pseudo-terminal, looking at the screen.

A script run flattens the story's upper window into the transcript, so none of the screen opcodes
Act II uses (split_window, set_window, erase_window, erase_line, set_cursor, get_cursor,
set_text_style, output_stream 3, read_char, ...) changes what the script tests see. Here the player's
bytes go through a small VT100 model and the screen itself is checked:

  * a title card: title and subtitle centred (a title measured through output stream 3, placed
    with set_cursor and get_cursor), bold and underlined, on an otherwise clear screen, which waits
    for a key (read_char);
  * after the key: a two-row status area (reverse-video status row, a second row under it),
    and the second row redrawn without leftovers when its text gets shorter (erase_line);
  * a later screen with a seven-row upper window that the lower text scrolls under.

What the story prints is a spoiler, so it is kept in games/scripts/restaurant-expect.spoiler, and a
failing check does not print it (ZVIBE_TEST_SPOILERS=1 does).

The story is played to just before each place with the script runner (the save file is the same for
both players), restored in the terminal player, and the last step is played live: a story that
splits the screen itself must be the one to do it, not a restore.

Needs a console binary built with ZVIBE_ENABLE_V4=1 (make test-v4term does that).
Usage: test_v4term_restaurant.py [path/to/zvibe_console]
"""
import fcntl
import os
import re
import select
import shutil
import struct
import subprocess
import sys
import tempfile
import termios
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "build_v4", "bin", "zvibe_console")
GAMES = os.path.join(HERE, "..", "..", "..", "games")
sys.path.insert(0, os.path.join(GAMES, "scripts"))
import spoiler   # the Restaurant scripts are stored wrapped (NAME.spoiler)

# The text the story prints is a spoiler, so it lives in a wrapped fixture, and a failing check says
# what was being checked without printing it, unless ZVIBE_TEST_SPOILERS=1.
EXPECT = spoiler.read_json(os.path.join(GAMES, "scripts", "restaurant-expect.json"))
SHOW_SPOILERS = os.environ.get("ZVIBE_TEST_SPOILERS") == "1"
STORY = os.path.join(GAMES, "catalog", "restaurant.z4")

ROWS, COLS = 24, 80
BOLD, UNDERLINE, REVERSE = 1, 2, 4

checks = failed = 0


def check(cond, what, detail=""):
    global checks, failed
    checks += 1
    if not cond:
        failed += 1
        print("FAIL:", what + (f" -- {detail}" if detail and SHOW_SPOILERS else ""))


class Screen:
    """The part of a VT100 that the screen layer uses: cursor addressing, scroll region, erase, SGR, wrap."""

    def __init__(self, rows=ROWS, cols=COLS):
        self.rows, self.cols = rows, cols
        self.cells = [[(" ", 0)] * cols for _ in range(rows)]
        self.r = self.c = 0
        self.top, self.bot = 0, rows - 1
        self.attr = 0
        self.wrap = True
        self.origin = False
        self.pending = False
        self.held = b""

    def _linefeed(self):
        if self.r == self.bot:
            del self.cells[self.top]
            self.cells.insert(self.bot, [(" ", 0)] * self.cols)
        elif self.r < self.rows - 1:
            self.r += 1

    def _put(self, ch):
        if self.pending:
            self.c, self.pending = 0, False
            self._linefeed()
        self.cells[self.r][self.c] = (ch, self.attr)
        if self.c == self.cols - 1:
            self.pending = self.wrap
        else:
            self.c += 1

    def feed(self, data):
        data, self.held, i = self.held + data, b"", 0
        csi = re.compile(rb"\x1b\[([0-9;?]*)([A-Za-z])")
        while i < len(data):
            b = data[i]
            i += 1
            if b == 0x1b:
                m = csi.match(data, i - 1)
                if m:
                    self._csi(m.group(1).decode(), m.group(2).decode())
                    i = m.end()
                elif i < len(data) and data[i] in b"()":
                    i += 2                                   # character set selection
                elif i >= len(data) or data[i] == 0x5b:
                    self.held = data[i - 1:]                 # a sequence cut short: wait for the rest
                    return
                else:
                    i += 1
            elif b == 13:
                self.c, self.pending = 0, False
            elif b == 10:
                self._linefeed()
            elif b == 8:
                self.c, self.pending = max(0, self.c - 1), False
            elif 32 <= b < 127:
                self._put(chr(b))

    def _csi(self, params, final):
        private = params.startswith("?")
        n = [int(x) if x else 0 for x in params.lstrip("?").split(";")] if params.lstrip("?") else []
        if final in "hl":
            for x in n:
                if private and x == 7:
                    self.wrap = final == "h"
                if private and x == 6:
                    self.origin = final == "h"
        elif final in "Hf":
            row = (n[0] if n and n[0] else 1) - 1 + (self.top if self.origin else 0)
            col = (n[1] if len(n) > 1 and n[1] else 1) - 1
            self.r, self.c, self.pending = min(max(row, 0), self.rows - 1), min(max(col, 0), self.cols - 1), False
        elif final == "r":
            if len(n) > 1 and n[0] and n[1] and n[0] < n[1]:
                self.top, self.bot = n[0] - 1, min(n[1], self.rows) - 1
            else:
                self.top, self.bot = 0, self.rows - 1
            self.r, self.c, self.pending = (self.top if self.origin else 0), 0, False
        elif final == "K":
            k = n[0] if n else 0
            span = range(self.c, self.cols) if k == 0 else range(0, self.c + 1) if k == 1 else range(self.cols)
            for x in span:
                self.cells[self.r][x] = (" ", 0)
        elif final == "J" and (n[0] if n else 0) == 2:
            self.cells = [[(" ", 0)] * self.cols for _ in range(self.rows)]
        elif final == "m":
            for x in n or [0]:
                if x == 0:
                    self.attr = 0
                elif x in (1, 4, 7):
                    self.attr |= {1: BOLD, 4: UNDERLINE, 7: REVERSE}[x]

    def row(self, r):
        return "".join(ch for ch, _ in self.cells[r]).rstrip()

    def text(self):
        return "\n".join(f"{r:2}|{self.row(r)}" for r in range(self.rows))

    def styled(self, r, flag):
        """Every non-blank character of row r has the style flag."""
        cells = [a for ch, a in self.cells[r] if ch != " "]
        return bool(cells) and all(a & flag for a in cells)

    def centre(self, r):
        text = self.row(r).lstrip()
        start = len(self.row(r)) - len(text)
        return start + len(text) / 2


class Player:
    """The V4 terminal player on a pseudo-terminal, with its output kept as a screen."""

    def __init__(self, directory):
        self.screen = Screen()
        self.master, self.slave = os.openpty()
        fcntl.ioctl(self.slave, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))

        def child():
            os.setsid()
            fcntl.ioctl(0, termios.TIOCSCTTY, 0)

        self.proc = subprocess.Popen([BIN, "-r", "1", os.path.join(directory, "restaurant.z4")], stdin=self.slave,
                                     stdout=self.slave, stderr=self.slave, preexec_fn=child, cwd=directory)

    def settle(self, quiet=0.4, limit=6.0):
        """Read until the player has been silent for `quiet` seconds."""
        end, last = time.time() + limit, time.time()
        while time.time() < end and time.time() - last < quiet:
            r, _, _ = select.select([self.master], [], [], 0.05)
            if r:
                try:
                    data = os.read(self.master, 4096)
                except OSError:
                    return
                if not data:
                    return
                self.screen.feed(data)
                last = time.time()

    def send(self, data):
        os.write(self.master, data)
        self.settle()

    def command(self, text):
        self.send(text.encode() + b"\r")

    def close(self):
        try:
            self.proc.kill()
        except OSError:
            pass
        self.settle(0.2, 1.0)
        self.proc.wait()
        os.close(self.master)
        os.close(self.slave)


def lines_of(path):
    return spoiler.read_text(path)


def checkpoint(directory, act_one_lines, act_two_lines):
    """Play Act I (all of it, or all but its last command) and some of Act II with the script runner, then save."""
    act_one = lines_of(os.path.join(GAMES, "scripts", "restaurant-script.txt")).replace("{panel_code}", EXPECT["door_code"])
    act_one = "".join(line + "\n" for line in act_one.split("\n") if line == "." or (line and not line.startswith("@")))
    commands = [l for l in act_one.split("\n") if l not in ("", ".")]
    if act_one_lines is not None:
        act_one = ".\n" + "\n.\n".join(commands[:act_one_lines]) + "\n.\n"
    act_two = "".join(l + "\n" for l in lines_of(os.path.join(GAMES, "scripts", "restaurant-act2-script.txt")).split("\n")[:act_two_lines])
    script = os.path.join(directory, "checkpoint.txt")
    with open(script, "w") as f:
        f.write(act_one + act_two + "save\nquit\ny\n")
    subprocess.run([BIN, "-r", "1", "-s", script, os.path.join(directory, "restaurant.z4")],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    return os.path.exists(os.path.join(directory, "restaurant.z4.sav"))


def start_from_save(directory):
    p = Player(directory)
    p.settle()
    p.command("restore")
    return p


def test_chapter_card_and_panel(directory):
    X = EXPECT["card"]
    # All of Act I but its last command, which starts Act II.
    act_one = lines_of(os.path.join(GAMES, "scripts", "restaurant-script.txt"))
    count = len([l for l in act_one.split("\n") if l not in ("", ".") and not l.startswith("@")])
    ok = checkpoint(directory, count - 1, 0)
    check(ok, "a save of Act I, just before Act II, can be made")
    if not ok:
        return
    p = start_from_save(directory)
    check(X["start_place"] in p.screen.row(0) and X["start_score"] in p.screen.row(0), "the save restores")
    p.command(X["command"])
    for _ in range(8):                                    # the "[Press ENTER to continue.]" pauses
        if "Press ENTER" not in p.screen.text():
            break
        p.send(b"\r")
    s = p.screen
    check("[Press any key.]" in s.row(23), "the title card waits for a key", s.text())
    title, subtitle = X["title"], X["subtitle"]
    check(s.row(1).strip() == title, "the card's title is on row 1", s.row(1))
    check(s.row(3).strip() == subtitle, "the subtitle is on row 3, under the title", s.row(3))
    check(abs(s.centre(1) - COLS / 2) <= 1.5, f"the title is centred (middle at column {s.centre(1)})")
    check(abs(s.centre(3) - COLS / 2) <= 1.5, f"the subtitle is centred (middle at column {s.centre(3)})")
    check(s.styled(1, BOLD), "the title is bold")
    check(s.styled(3, UNDERLINE), "the subtitle is in italics (shown as underline)")
    check(all(s.row(r) == "" for r in (0, 2, 4, 10, 19)), "the rest of the card's window is clear")
    before = s.text()
    p.settle(1.0)
    check(s.text() == before, "the card stays until a key is pressed")
    p.send(b"x")                                          # any key
    m = re.search(re.escape(X["score"]) + r"\s+Moves: (\d+)$", s.row(0))
    check(s.row(0).strip().startswith(X["place"]) and m is not None,
          "the status row shows the new place, score and moves", s.row(0))
    moves = int(m.group(1)) if m else 0
    check(all(a & REVERSE for _, a in s.cells[0]), "the status row is in reverse video")
    check(s.row(1) == X["panel"], "the panel is the second row of the status area", s.row(1))
    check(title not in s.text().split(X["place"], 1)[0], "the card is gone")
    check(s.row(4) == X["place"], "the story text starts under the status area")
    # The lower window word-wraps (buffer_mode on): lines break between words, not at the 80th column.
    check(s.row(5) == X["wrap1"] and s.row(6) == X["wrap2"], "the story's text is word-wrapped", f"{s.row(5)!r} {s.row(6)!r}")
    # The panel's text gets shorter later: the redraw must clear the old tail.
    for _ in range(9):
        p.command("wait")
    check(s.row(1) == X["panel_later"], "the redrawn panel has no leftovers", s.row(1))
    check(s.row(0).endswith(f"Moves: {moves + 9}"), "the status row follows the turns", s.row(0))
    p.close()


def test_registry_form(directory):
    X = EXPECT["form"]
    # Act II up to the walk to the place with the form; the form is handed over in the live run.
    act_two = lines_of(os.path.join(GAMES, "scripts", "restaurant-act2-script.txt")).split("\n")
    if X["command"] not in act_two:
        check(False, "the Act II script contains the fixture's form command")
        return
    k = act_two.index(X["command"])
    ok = checkpoint(directory, None, k)
    check(ok, "a save before the form can be made")
    if not ok:
        return
    p = start_from_save(directory)
    s = p.screen
    p.command(X["command"])
    form = X["lines"]
    check(s.row(0).strip().startswith(X["place"]) and all(a & REVERSE for _, a in s.cells[0]),
          "the status row names the place, in reverse video", s.row(0))
    check([s.row(r) for r in range(2, 7)] == form, "the form is drawn in the upper window", s.text())
    check(s.row(1) == "", "a blank row separates the status row from the form")
    check(X["reply"] in s.text().split(form[-1].strip(), 1)[-1], "the reply is under the form")
    for _ in range(12):                                   # plenty of lower-window output: it must scroll under the form
        p.command("look")
    check([s.row(r) for r in range(2, 7)] == form, "the form stays put while the text below scrolls", s.text())
    check(s.row(0).strip().startswith(X["place"]), "and so does the status row")
    p.close()


if __name__ == "__main__":
    if not os.path.exists(BIN):
        print("no V4 console at", BIN, "(build with: make BUILD_DIR=build_v4 EXTRA_CFLAGS=-DZVIBE_ENABLE_V4=1)")
        sys.exit(1)
    if not os.path.exists(STORY):
        print("no", STORY)
        sys.exit(1)
    scratch = tempfile.mkdtemp(prefix="zvibe-restaurant-term-")
    try:
        for test in (test_chapter_card_and_panel, test_registry_form):
            directory = tempfile.mkdtemp(dir=scratch)
            shutil.copy(STORY, directory)                 # the save files are written beside the story
            test(directory)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    print(f"{checks - failed}/{checks} checks passed")
    sys.exit(1 if failed else 0)
