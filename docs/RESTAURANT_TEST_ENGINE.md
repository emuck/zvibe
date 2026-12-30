# Restaurant as a ZVibe Test Engine

Restaurant is a Z-machine version 3 story (with a version 4 build that
continues into an Act II) built to be both a playable
interactive fiction game and a high-value regression target for ZVibe. It is
used as the default bundled story because it exercises interpreter behavior
that small opcode conformance tests do not cover well: sustained play, parser
ambiguity, object-tree changes, timed events, save/restore, and long-form text
output.

<img src="assets/restaurant-box.png" alt="Restaurant game box artwork" width="320">

## Background

Restaurant was built as a purpose-made test vehicle for ZVibe: a real, playable
fan game rich enough to stress the interpreter, with complete source visibility
for verification. It is also a devoted fan-made sequel to the original Infocom
_Hitchhiker's Guide to the Galaxy_ (1984), set in Douglas Adams' five-book
"trilogy", whose absurdist rules, improbable objects, and deadpan non-sequiturs
map naturally to parser-game logic and drive a wide variety of Z-machine
operations. The game draws on the original Infocom ZIL source for the
unreleased sequel, written primarily by Stu Galley.

ZVibe targets embedded systems where RAM, storage, and I/O behavior matter as
much as opcode correctness. A compact conformance suite can verify individual
instructions but cannot represent how a real game stresses the interpreter
across hundreds of turns. Restaurant fills that gap. It is intentionally small
enough for Z-machine v3 hardware constraints while large enough to surface bugs
in memory layout, command parsing, and platform I/O. It runs unchanged on
desktop, microcontroller, FPGA, and targets that execute story files from flash
or generated C arrays, and it exercises save/restore paths across EEPROM, flash,
and host-file backends.

The game has its own repository with full Inform 6 source, cover art, a
complete walkthrough, and development history. This document covers Restaurant
as a ZVibe regression target.

## What It Stresses

Restaurant is especially useful because it combines several independent sources
of interpreter pressure in one scripted playthrough:

| Area | Coverage Value |
|------|----------------|
| Dictionary and parser | Synonyms, invalid commands, topic lookup, command separators, and noun resolution |
| Object table | Moving objects, containers, inventory, scenery, and scope traversal |
| Dynamic memory | Score, flags, object locations, randomized puzzle state, and transient buffers |
| Stack and calls | Normal game routines plus explicit coverage hooks for uncommon opcodes |
| Text output | Long room descriptions, multi-paragraph responses, status updates, and character output |
| Randomness | A random puzzle code and random character behavior; the walkthrough needs no fixed seed |
| Save/restore | State capture across object movement, score changes, globals, and active game state |
| Embedded I/O | Scripted input, output matching, status-line behavior, and UART-friendly pacing |

## Opcode Checks in the Story

The story contains inline `@opcode` statements placed there to exercise the
interpreter. "Checked" means the restaurant tests fail if that one instruction misbehaves.
This was measured on Release 10 (serial 261221, the version 3 story as zVibe
ships it) by breaking each instruction in turn, at its own address only, in a
modified interpreter, and running the four scripts below on each. A broken
instruction gives a wrong result (`@random` another value in range, `@loadb`,
`@loadw`, `@not` and `@mod` one more than they should, `@print_char` the next
character, `@verify` a failed check) or does nothing (`@storeb`, `@push`,
`@pop`, `@sread`). `@show_status` and `@nop` have nothing to get wrong.
Release 12, which zVibe now ships, changed only the story's parsing and text, not
any of these opcode sites, so the table has not been measured again.

| Opcode | Where in the game | Restaurant tests | What they notice |
|--------|-------------------|------------------|------------------|
| `@random` (three calls) | The code chosen at the start | Checked, each call, by the stress test only | The code differs from the one seed 1 gives |
| `@storeb`, `@loadb`, `@print_char` | Writing the code to a byte buffer and printing it | Checked, by the walkthrough and the stress test | The printed code is wrong, so the puzzle cannot be solved |
| `@mod` (two calls) | Entering the code splits the number into digits | Checked, by the walkthrough and the stress test | The right code is refused |
| `@push` | Entering the code | Checked, by the walkthrough and the stress test | The stack is left unbalanced and play goes wrong |
| `@verify` | `verify` command | Checked, by the stress test only | "Story file integrity: PASSED" is missing |
| `@pop` | Entering the code, discards the pushed value | Run, not checked | A value left behind is discarded when the routine returns |
| `@not` | Entering the code | Run, not checked | The game ignores the result |
| `@loadw` (explicit) | Entering the code | Run, not checked | The game ignores the result |
| `@show_status` | Every score award | Run, not checked | zVibe draws the status line itself; the opcode does nothing |
| `@nop` | The routine that chooses the code | Run, not checked | No effect to observe |
| `@sread` | Two "press Enter" pauses | Run, not checked | A pause that skips its read changes nothing the scripts look for |

The walkthrough types back whatever code the story shows, so it cannot notice a
wrong `@random`; the stress test types the seed 1 code. The text check and the
save test run only the code chooser (`@nop`, `@random`), the pause and, once,
`@show_status`, and check none of them.

Czech checks the results of `push`, `pop`, `not` and `loadw`. Neither suite
checks anything for `show_status` or `nop`. The version 4 story is measured
in the next section.

The rest of the game's opcodes (object tree, arithmetic, calls, branches, text)
come from ordinary Inform and PunyInform code. A wrong result there shows up
only if it changes the text or the course of a scripted run.

The game repository's `ZMACHINE_COVERAGE.md` describes the checks from the
author's side. Parts of it predate Release 4: the parking-bay puzzle with its
`@mul` and fourth `@random` was replaced by another puzzle.

## Opcode Checks in the Version 4 Story

`restaurant.z4` continues into Act II, which is written partly to exercise the
opcodes that version 4 adds. They were measured as above, on Release 10, by
breaking them in the modified interpreter at the addresses where the story
uses them (found from the compiler's debug output), and running the version 4
Restaurant test (`make validate-v4`: Act I, then Act II to the 54-point ending,
with a save and restore) and, for the screen opcodes, the Act II screen test
(`test_v4term_restaurant.py`, which plays Act II in the full-screen player on a
pseudo-terminal and checks the screen). The Restaurant repository's own, larger version 4
check (`test_v4.py`, run on zVibe) caught nothing more. A broken `scan_table` finds
nothing, a broken `call_2s` answers the wrong way, a broken `call_1s` or
`call_vs2` calls address 0 (which returns 0), and `@read_char` stops waiting for
a key. Screen operations do nothing (and `@buffer_mode` is also tried never turning
word-wrap back on).

| Opcode | Where in Act II | Restaurant test | What it notices |
|--------|-----------------|-----------------|-----------------|
| `@call_vs2` | Validating a form near the end | Checked | The form is never accepted, so there is no win |
| `@scan_table` | A lookup in a table of names | Checked | A line that reports a successful lookup is missing |
| `@call_2s` (two sites) | The same lookup, called two ways | Checked | The line for a failed lookup or for a successful one is missing |
| `@call_1s` | Drawing the second status row | Checked, by the screen test | The panel row is empty |
| `@output_stream 3` | Measuring a title's width to centre it | Checked, by the screen test | The title and subtitle are run together, off centre |
| `@read_char` | "Press any key" on title cards and at one later point | Checked, by the screen test | The card does not wait for a key |
| `@split_window`, `@set_window` | Title cards, the status area, one more screen with a form | Checked, by the screen test | The card and the status area are missing |
| `@erase_window` | Clearing the screen before each card | Checked, by the screen test | The card is not drawn on a clear screen |
| `@erase_line` | Clearing a status line before it is redrawn | Checked, by the screen test | The tail of the old text shows through the new |
| `@set_cursor`, `@get_cursor` | Centring card titles and placing the subtitle under the title | Checked, by the screen test | The title or subtitle is in the wrong place |
| `@set_text_style` | Bold titles, underlined subtitles, reverse-video status rows | Checked, by the screen test | The styles are missing |
| `@buffer_mode` | Off while drawing the upper window and in one later scene | Checked in one direction, by the screen test | Word-wrap that never comes back on breaks the story text mid-word. Ignoring the opcode is not noticed: Act II only turns buffering off where it makes no visible difference |
| `@sound_effect` | Two sound cues | Run, not checked | zVibe plays no sound, so there is nothing to get wrong |

The Act I opcodes in the table above are in this story too, and are checked
the same way (`@not`, `@pop` and `@loadw` excepted). The test types the code
the story prints, runs `verify`, and checks the lookup lines, which
is what lets it notice them.

The screen and key opcodes are also checked by zVibe's version 4 unit tests: breaking any
of them, except `@sound_effect`, fails them, and `@read_char` also fails the terminal
and plain-console tests. Czech for version 4 does not notice any of them. A script run
flattens the story's upper window into the transcript, which is why the screen test exists:
it plays the story to just before each place with the script runner, restores the save in the
full-screen player, plays the last step live, and reads the screen back through a small
VT100 model. It covers one title card, the status area and its second row, and one
screen with a form; the other screens in Act II are not looked at.

Act II also asks for timed input (`@read` and `@read_char` with a time and a
routine). zVibe does not advertise timers in the header, so the story takes its
untimed paths and the timed ones are not exercised.

## Why It Complements Czech

The Czech test suite is the right tool for opcode-level conformance. Restaurant
is the right tool for integrated behavior. ZVibe uses both because they answer
different questions:

| Test | Primary Question |
|------|------------------|
| Czech | Does each Z-machine operation behave correctly in isolation? |
| Restaurant | Does the interpreter remain correct while running a real game from start to finish? |

This distinction matters on embedded targets. Bugs in split memory, flash reads,
status updates, line input, save slots, or UART transport may not appear in a
short conformance run, but they often show up during a longer scripted story.

## Regression Scripts

`make test-restaurant` runs four scripts, and a fifth on a build with version 4 (`make validate-v4`):

| Script | Purpose |
|--------|---------|
| `games/scripts/restaurant-text-check.spoiler` | Two text markers near the start |
| `games/scripts/restaurant-script.spoiler` | Walkthrough to a 42-point win; also replayed on the hardware targets |
| `games/scripts/restaurant-stress-test.spoiler` | The same route with extra parser, object and Guide commands and `verify`; fixed seed 1; must reach the win |
| `games/scripts/restaurant-save-test.spoiler` | `save`, `restore` and `restart`, run on a temporary copy of the story |
| `games/scripts/restaurant-act2-script.spoiler` | Version 4 only: played after the walkthrough on `restaurant.z4`, with `verify`, a save and restore and the lookup lines on the way, to the 54-point ending |

The walkthrough reads the random code from the game (`@capture`) and
types it back, so it needs no fixed seed. The stress and save tests use seed 1.
The stress script types the seed 1 code, so a new story release or a change to
the random generator means updating it. The scripts are complete walkthroughs, so
they are stored wrapped (`NAME.spoiler`, compressed and base64-encoded) to stop
anyone reading a solution by accident; `games/scripts/spoiler.py show NAME.spoiler`
prints one, and `spoiler.py encode` wraps an updated one. The same scripts are kept
with the story, in `build/zvibe-scripts/` of the Restaurant repository.

## Running It

From the repository root:

```bash
cd target/console/tests
make test-restaurant
```

For an interactive desktop run:

```bash
cd target/console
make
./build/bin/zvibe_console ../../games/catalog/restaurant.z3
```

See [Testing](TESTING.md) for the complete regression flow.
