"""Custom components."""

import argparse
import os
import stat


def file(path: str) -> list[str]:
    """Normal file."""
    if os.path.isfile(path):
        return [os.path.abspath(path)]

    if os.path.isdir(path):
        return [
            os.path.abspath(entry)
            for entry in os.scandir(path)
            if entry.is_file()
               and (
                   not entry.name.startswith(".")
                   if os.name == "posix"
                   else
                   os.stat(entry).st_file_attributes & stat.FILE_ATTRIBUTE_HIDDEN == 0
               )
        ]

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
