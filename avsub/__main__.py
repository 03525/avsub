"""A simplified command-line interface for FFmpeg."""

import os
import signal
import tempfile
from contextlib import suppress

from avsub.cli import parser
from avsub.ffmpeg import FFmpeg
from avsub.globs import completed, controller, corrupted, untouched
from avsub.utils import separate, splitext


def start() -> str:
    """Start the program."""
    signal.signal(signal.SIGINT, stop)

    opts = parser.parse_args()

    ff = FFmpeg()

    ff.build(opts)  # Start creating the FFmpeg command

    # Manual Hardsub Operation?
    if len(opts.files) == 1 and opts.subtitle:
        ff.subtitle(opts.subtitle)

    tempdir = tempfile.mkdtemp()

    for file in opts.files:
        filename, extension = splitext(os.path.basename(file))

        if opts.extension != "-":
            extension = "." + opts.extension.lstrip(".")

        output = os.path.join(tempdir, filename + extension)

        untouched.update({file: output})  # Mark the file as "untouched"

    ff.execute(opts.files)

    return tempdir


def stop(*args) -> None:
    """Stop the program."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    controller.set()


@separate
def log() -> None:
    """Print the results."""
    for file in untouched:
        print("[ ]", f"Not processed:", file)
    for file in corrupted:
        print("[-]", f"Not completed:", file)
    for file in completed:
        print("[+]", f"Job completed:", file)


def clear(tempdir: str, *files: str) -> None:
    """Do the cleaning."""
    for file in files:
        try:
            os.remove(file)
        except OSError:
            continue
    try:
        os.rmdir(tempdir)
    except OSError:
        try:
            os.startfile(tempdir)
        except AttributeError:
            print("[*]", tempdir)


@separate
def brief() -> None:
    """Print the summary."""
    success = len(completed)
    failure = len(corrupted) + len(untouched)

    print("[*]", f"{success} out of {success + failure} jobs completed.\a")


def main() -> None:
    """Entry point."""
    tempdir = start()

    log()

    brief()

    clear(tempdir, *corrupted.values())


if __name__ == "__main__":
    main()
