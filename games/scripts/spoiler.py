#!/usr/bin/env python3
# Copyright (c) 2025 Martin R. Raumann
# SPDX-License-Identifier: BSD-3-Clause
"""
Spoiler-wrapped test scripts.

The Restaurant scripts are complete walkthroughs. They are stored as `NAME.spoiler` (compressed and
base64-encoded, under a one-line warning) so that nobody reads the solution by accident. This is a
screen against glancing, not secrecy: anyone can decode them with this tool, and the story file
holds the same text.

The test tools read scripts through this module and pass it the plain name (`restaurant-script.txt`).
It uses `restaurant-script.spoiler` if that exists and the plain file otherwise.

  spoiler.py show   FILE          print a script (FILE is NAME.txt or NAME.spoiler)
  spoiler.py decode FILE [OUT]    write the plain text (default NAME.txt beside it; git ignores it)
  spoiler.py encode FILE [OUT]    wrap a plain script (default NAME.spoiler beside it)
  spoiler.py check  [DIR]         every .spoiler decodes, and none has a plain .txt copy that disagrees
"""
import base64
import contextlib
import json
import os
import sys
import tempfile
import zlib

EXT = ".spoiler"
_warned = set()
BANNER = "# SPOILERS: this is a complete walkthrough, compressed. See games/scripts/spoiler.py to read it."


def wrap(text):
    body = base64.b64encode(zlib.compress(text.encode("utf-8"), 9)).decode("ascii")
    return BANNER + "\n" + "\n".join(body[i:i + 72] for i in range(0, len(body), 72)) + "\n"


def unwrap(data):
    body = "".join(line.strip() for line in data.splitlines() if line.strip() and not line.startswith("#"))
    d = zlib.decompressobj()
    raw = d.decompress(base64.b64decode(body, validate=True)) + d.flush()
    if not d.eof or d.unused_data:
        raise ValueError("truncated or padded compressed data")
    return raw.decode("utf-8")


def encoded_path(path):
    return path if path.endswith(EXT) else os.path.splitext(path)[0] + EXT


def is_wrapped(path):
    """True if the script is stored wrapped, so its text should not appear in logs or error messages."""
    return os.path.isfile(encoded_path(path))


def exists(path):
    return os.path.isfile(encoded_path(path)) or os.path.isfile(path)


def read_text(path):
    """The script's text, from NAME.spoiler if there is one, otherwise from the plain file."""
    enc = encoded_path(path)
    if os.path.isfile(enc):
        plain = os.path.splitext(path)[0] + ".txt"
        if not path.endswith(EXT) and os.path.isfile(plain) and plain not in _warned:
            _warned.add(plain)
            print(f"warning: {plain} exists beside {os.path.basename(enc)}; the wrapped one is used "
                  f"(run: spoiler.py check)", file=sys.stderr)
        with open(enc, encoding="utf-8", newline="") as f:
            return unwrap(f.read())
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def read_json(path):
    """A JSON fixture stored wrapped (NAME.spoiler) or plain."""
    return json.loads(read_text(path))


@contextlib.contextmanager
def plain_file(path):
    """A path to a plain-text copy of the script, for programs that want a file (removed afterwards)."""
    if not os.path.isfile(encoded_path(path)):
        yield path
        return
    with tempfile.TemporaryDirectory(prefix="zvibe-script-") as d:
        out = os.path.join(d, os.path.basename(os.path.splitext(path)[0]) + ".txt")
        with open(out, "w", encoding="utf-8", newline="") as f:
            f.write(read_text(path))
        yield out


def _main(argv):
    if not argv or argv[0] not in ("show", "decode", "encode", "check") or (len(argv) < 2 and argv[0] != "check"):
        print(__doc__)
        return 2
    cmd = argv[0]
    target = argv[1] if len(argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    if cmd == "show":
        sys.stdout.write(read_text(target))
    elif cmd == "decode":
        out = argv[2] if len(argv) > 2 else os.path.splitext(target)[0] + ".txt"
        text = read_text(target)                  # decode first: a bad file must not truncate OUT
        with open(out, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print("wrote", out, "(a spoiler: do not commit it)")
    elif cmd == "encode":
        with open(target, encoding="utf-8", newline="") as f:
            text = f.read()
        out = argv[2] if len(argv) > 2 else encoded_path(target)
        with open(out, "w", encoding="utf-8", newline="") as f:
            f.write(wrap(text))
        print("wrote", out)
    else:
        bad = 0
        for name in sorted(os.listdir(target)):
            if not name.endswith(EXT):
                continue
            path = os.path.join(target, name)
            try:
                with open(path, encoding="utf-8", newline="") as f:
                    text = unwrap(f.read())
            except Exception as e:          # noqa: BLE001 - report any decode failure
                print("BAD  ", path, e)
                bad += 1
                continue
            plain = os.path.splitext(path)[0] + ".txt"
            if os.path.isfile(plain):
                try:
                    with open(plain, encoding="utf-8", newline="") as f:
                        same = f.read() == text
                except UnicodeDecodeError:
                    same = False
                print("ok   " if same else "STALE", plain, "is a decoded copy (ignored by git)" if same else f"differs from {name}")
                bad += 0 if same else 1
            else:
                print("ok   ", name, f"({len(text.splitlines())} lines)")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:] if len(sys.argv) > 1 else ["check", os.path.dirname(os.path.abspath(__file__))]))
