#!/usr/bin/env python3
"""Output the houseplant's long-memory entry to a text file.

The entry is a single fixed line. Before writing, the program validates
the text (non-empty, single line, within a sane length, no stray
whitespace, ends with terminal punctuation) and refuses to produce a
partial or corrupted file: on any failure it exits non-zero and leaves
any previously written entry untouched.

Writing is atomic: the entry goes to a temporary file in the same
directory first, is given mode 0644 explicitly, and is then moved into
place with os.replace, followed by another explicit chmod 0644 on the
destination. This keeps the output at 0644 even under a restrictive
umask (e.g. 0007, where a plain open() would yield 0660). No
tempfile/NamedTemporaryFile is used, so no 0600 mode is ever involved.

Usage:
    python3 main.py [--output PATH]
"""

import argparse
import os
import sys

ENTRY = "Thanks for the light. I drank it slowly, the way you drank my patience — one unwatered week at a time."

OUTPUT_PATH = "/output/entry.txt"
MAX_LENGTH = 280


def validate_entry(text, max_length=MAX_LENGTH):
    """Check the entry is a single non-empty line of acceptable length."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("entry must be a non-empty string")
    if text != text.strip():
        raise ValueError("entry must not have leading or trailing whitespace")
    if "\n" in text or "\r" in text:
        raise ValueError("entry must be a single line")
    if len(text) > max_length:
        raise ValueError(
            "entry is %d characters, over the %d limit" % (len(text), max_length)
        )
    if text[-1] not in ".!?":
        raise ValueError("entry must end with terminal punctuation")
    if "  " in text:
        raise ValueError("entry must not contain double spaces")
    return text


def entry_word_count(text):
    """Return the number of whitespace-separated words in the entry."""
    return len(text.split())


def write_entry(path, text):
    """Atomically write the validated entry to path with mode 0644."""
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    tmp_path = os.path.join(
        directory, ".%s.tmp-%d" % (os.path.basename(path), os.getpid())
    )
    try:
        with open(tmp_path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    # os.replace preserves the temp file's mode, but chmod explicitly
    # again so the destination is 0644 regardless of umask or platform.
    os.chmod(path, 0o644)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Write the houseplant entry.")
    parser.add_argument(
        "--output",
        default=OUTPUT_PATH,
        help="destination file (default: %(default)s)",
    )
    parser.add_argument(
        "--max-length",
        type=int,
        default=MAX_LENGTH,
        help="maximum entry length in characters (default: %(default)s)",
    )
    args = parser.parse_args(argv)
    try:
        entry = validate_entry(ENTRY, max_length=args.max_length)
        words = entry_word_count(entry)
        write_entry(args.output, entry)
    except (ValueError, OSError) as exc:
        print("error: failed to produce entry: %s" % exc, file=sys.stderr)
        return 1
    print(
        "wrote %d characters (%d words) to %s" % (len(entry), words, args.output)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
