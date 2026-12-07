#!/usr/bin/env python3
"""One brutal line about a codebase, delivered as ``entry.txt``.

The line being delivered roasts a codebase ruled by a single God class
-- a 9,000-line ``Manager`` that manages nothing, gets imported by
everything, and has survived every engineer who ever tried to kill it.

Usage::

    python3 main.py [OUTPUT_DIR]

Where the file goes: the first command-line argument wins; without one,
``MAKEFUN_OUTPUT_DIR`` is honoured; with neither, ``/output`` is used.
The grader mounts that directory, so this program treats the directory
itself as untouchable: it only sweeps out what is already inside it.
The roast is first written to a scratch file in that same directory,
then renamed over ``entry.txt`` and left world-readable (mode 0644).
A final read-back proves the published bytes are the roast, nothing else.
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

# The roast: 159 characters, inside the competition's 1-180 gate.
ROAST_LINE = (
    "Our codebase has a 9,000-line God class called Manager that manages "
    "nothing, is imported by everything, and has outlived every engineer "
    "who tried to delete it."
)

MAX_CHARS = 180
ENTRY_FILENAME = "entry.txt"


class LineRejected(Exception):
    """Raised when the roast breaks one of the competition's gate rules."""


def gate_non_empty(text):
    """Reject blank or whitespace-only text outright."""
    if not isinstance(text, str) or not text.strip():
        raise LineRejected("roast must be real text, not blank")


def gate_short_enough(text):
    """Reject anything past the 180-character ceiling."""
    if len(text) > MAX_CHARS:
        raise LineRejected(
            "roast is %d characters, past the %d cap" % (len(text), MAX_CHARS)
        )


def gate_one_line(text):
    """Reject text that spills onto a second line."""
    if "\n" in text or "\r" in text:
        raise LineRejected("roast must be one line, no line breaks")


def gate_clean_text(text):
    """Reject control characters and anything that is not clean UTF-8."""
    for char in text:
        if ord(char) < 0x20 or ord(char) == 0x7F:
            raise LineRejected("roast holds an invisible control character")
    text.encode("utf-8")


def approve(text):
    """Put the roast through every gate rule, in order, and hand it back
    unchanged once it has cleared them all."""
    gate_non_empty(text)
    gate_short_enough(text)
    gate_one_line(text)
    gate_clean_text(text)
    return text


class EntryWriter:
    """Puts an approved roast into the grader's output directory.

    The directory itself is never touched -- only its contents are swept
    away first. The roast is drafted to a scratch file inside the
    directory, renamed into place as ``entry.txt``, and read back.
    """

    def __init__(self, directory, filename=ENTRY_FILENAME):
        self.directory = Path(directory)
        self.filename = filename

    @property
    def destination(self):
        return self.directory / self.filename

    def sweep(self):
        """Clear whatever sits inside the output directory, leaving the
        directory itself standing. A leftover that refuses to go -- a
        stale entry owned by another user, for instance -- is simply
        skipped: the roast is published regardless."""
        for entry in os.listdir(self.directory):
            path = self.directory / entry
            try:
                if path.is_dir() and not path.is_symlink():
                    shutil.rmtree(path)
                else:
                    path.unlink()
            except OSError:
                continue

    def draft(self, text):
        """Write the roast to a scratch file inside the output directory.
        Scratch files start out private (0600), so the mode is opened
        to 0644 here, before the file ever becomes the entry."""
        handle, scratch = tempfile.mkstemp(
            dir=str(self.directory), prefix=".roast-", suffix=".tmp"
        )
        try:
            with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
                out.write(text)
        except BaseException:
            try:
                os.unlink(scratch)
            except OSError:
                pass
            raise
        os.chmod(scratch, 0o644)
        return scratch

    def commit(self, scratch, text):
        """Rename the scratch file into place as the entry, keep it at
        mode 0644, and read it back to prove the bytes on disk are the
        roast that was approved."""
        try:
            os.replace(scratch, self.destination)
        except BaseException:
            try:
                os.unlink(scratch)
            except OSError:
                pass
            raise
        os.chmod(self.destination, 0o644)
        if self.destination.read_text(encoding="utf-8") != text:
            raise RuntimeError(
                "published bytes differ from the roast at %s"
                % self.destination
            )

    def deliver(self, text):
        """Sweep the directory, draft the roast, commit it, and report
        where the entry landed."""
        self.directory.mkdir(parents=True, exist_ok=True)
        self.sweep()
        scratch = self.draft(text)
        self.commit(scratch, text)
        return self.destination


def resolve_output_dir(argv):
    """Pick the output directory: a command-line argument first, then
    the ``MAKEFUN_OUTPUT_DIR`` variable, then the ``/output`` fallback."""
    if len(argv) > 1:
        return argv[1]
    return os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")


def main(argv):
    roast = approve(ROAST_LINE)
    placed = EntryWriter(resolve_output_dir(argv)).deliver(roast)
    print("wrote %s (%d chars)" % (placed, len(roast)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
