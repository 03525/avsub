"""Custom components."""

import argparse
import os


def file(path: str) -> list[str]:
    """Normal file."""
    if os.path.isfile(path):
        return [os.path.abspath(path)]

    if os.path.isdir(path):
        return [os.path.abspath(e) for e in os.scandir(path) if e.is_file()]

    raise argparse.ArgumentTypeError("no such file or directory")


def subtitle(path: str) -> str:
    """Subtitle file."""
    if os.path.isfile(path):
        return os.path.abspath(path).replace(
            "\\", "/"
        ).replace(
            ":", "\\\\:"
        )

    raise argparse.ArgumentTypeError("no such file")
