#!/bin/bash
# Copyright (c) 2025 Martin R. Raumann
# SPDX-License-Identifier: BSD-3-Clause
# Both players stop when their input runs out, instead of reading empty lines for ever.
#   ./test_end_of_input.sh        (builds first: make -C .. )
# Every run has a time limit and a file size limit, so a failure cannot fill the disk.
TESTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$TESTS_DIR/.." && pwd)"
MINIMAL="$ROOT/${ZVIBE_BUILD:-build}/bin/zvibe_minimal"
CONSOLE="$ROOT/${ZVIBE_BUILD:-build}/bin/zvibe_console"
STORY="$TESTS_DIR/../../../games/catalog/restaurant.z3"
[ -x "$MINIMAL" ] && [ -x "$CONSOLE" ] || { echo "players not found: build first"; exit 1; }
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
cp "$STORY" "$TMP/restaurant.z3"
fail=0

# run <name> <text on stdin> <command...>: must exit 0 in time, having reached the game
run() {
    local name="$1" input="$2"; shift 2
    printf "$input" | (ulimit -f 2048; exec perl -e 'alarm 10; exec @ARGV' "$@") >"$TMP/out" 2>&1
    local rc=$?
    if [ "$rc" = 0 ] && grep -q "On the Ramp" "$TMP/out"; then
        echo "PASS  $name"
    else
        echo "FAIL  $name (exit $rc, $(wc -c <"$TMP/out") bytes of output)"; fail=$((fail+1))
    fi
}

printf 'look\n' >"$TMP/script.txt"
for player in "$MINIMAL" "$CONSOLE"; do
    p="$(basename "$player")"
    run "$p: no input at all"              ''           "$player" "$TMP/restaurant.z3"
    run "$p: input ends after a command"   'look\n'     "$player" "$TMP/restaurant.z3"
    run "$p: input ends without a newline" 'look'       "$player" "$TMP/restaurant.z3"
    run "$p: input ends at a question"     'quit\n'     "$player" "$TMP/restaurant.z3"
    run "$p: input ends on a blank line"   'look\n\n'   "$player" "$TMP/restaurant.z3"
done
run "zvibe_console: script ends, then no input" '' "$CONSOLE" -s "$TMP/script.txt" "$TMP/restaurant.z3"
printf 'look\n\n' >"$TMP/blank.txt"
run "zvibe_console: script ends on a blank line" '' "$CONSOLE" -s "$TMP/blank.txt" "$TMP/restaurant.z3"

[ "$fail" = 0 ] && echo "End-of-input tests passed" || { echo "$fail end-of-input test(s) failed"; exit 1; }
