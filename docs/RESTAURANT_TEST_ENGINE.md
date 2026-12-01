# Restaurant as a ZVibe Test Engine

Restaurant is a Z-machine version 3 story built to be both a playable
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
| Randomness | A random panel code and random character behavior; the walkthrough needs no fixed seed |
| Save/restore | State capture across object movement, score changes, globals, and active game state |
| Embedded I/O | Scripted input, output matching, status-line behavior, and UART-friendly pacing |

## Opcode Checks in the Story

The story contains inline `@opcode` statements placed there to exercise the
interpreter. The table describes Release 4 (serial 261130) as zVibe ships it.
"Checked" means the restaurant tests fail if that one instruction misbehaves.
This was measured by breaking each instruction in turn, at its own address
only, in a modified interpreter.

| Opcode | Where in the game | Restaurant tests | What they notice |
|--------|-------------------|------------------|------------------|
| `@random` (three calls) | Panel code chosen at start | Checked by the stress test (first call broken) | Code differs from the one seed 1 gives (993) |
| `@storeb`, `@loadb`, `@print_char` | `examine panel` writes the code to a byte buffer and prints it | Checked | The printed code is wrong, so the hatch stays shut |
| `@mod` (two calls) | `enter NNN` splits the number into digits | Checked | The right code is refused |
| `@push` | `enter NNN` | Checked | The stack is left unbalanced and play goes wrong |
| `@verify` | `verify` command | Checked by the stress test | "Story file integrity: PASSED" is missing |
| `@pop` | `enter NNN`, discards the pushed value | Run, not checked | A value left behind is discarded when the routine returns |
| `@not` | `enter NNN` | Run, not checked | The game ignores the result |
| `@loadw` (explicit) | `enter NNN` | Run, not checked | The game ignores the result |
| `@show_status` | Every score award | Run, not checked | zVibe draws the status line itself; the opcode does nothing |
| `@nop` | Routine that chooses the code | Run, not checked | No effect to observe |
| `@sread` | Pause before the first score display and before the ending | Run by every script that reaches them | A pause that does not read a line upsets the script |

Czech checks the results of `push`, `pop`, `not` and `loadw`. Neither suite
checks anything for `show_status` or `nop`.

The rest of the game's opcodes (object tree, arithmetic, calls, branches, text)
come from ordinary Inform and PunyInform code. A wrong result there shows up
only if it changes the text or the course of a scripted run.

The game repository's `ZMACHINE_COVERAGE.md` describes the checks from the
author's side. Parts of it predate Release 4: the parking-bay puzzle with its
`@mul` and fourth `@random` was replaced by a maze.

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

`make test-restaurant` runs four scripts:

| Script | Purpose |
|--------|---------|
| `games/scripts/restaurant-text-check.txt` | Two text markers near the start |
| `games/scripts/restaurant-script.txt` | Walkthrough to a 42-point win; also replayed on the hardware targets |
| `games/scripts/restaurant-stress-test.txt` | The same route with extra parser, object and Guide commands and `verify`; fixed seed 1; must reach the win |
| `games/scripts/restaurant-save-test.txt` | `save`, `restore` and `restart`, run on a temporary copy of the story |

The walkthrough reads the random panel code from the game (`@capture`) and
types it back, so it needs no fixed seed. The stress and save tests use seed 1.
The stress script types the seed 1 code, so a new story release or a change to
the random generator means updating it.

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
