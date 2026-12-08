"""FFmpeg module."""

import argparse
import collections
import fractions
import itertools
import math
import os
import subprocess

from avsub.consts import *
from avsub.globs import completed, controller, corrupted, untouched


class FFmpeg:
    """FFmpeg handler."""

    def __init__(self, opts: argparse.Namespace) -> None:
        self.opts = opts

        self.cmd = ["ffmpeg", "-n", "-stats"]

        if self.opts.channel:
            self.cmd += ["-ac", CHOICES_CHANNEL[self.opts.channel]]

        if self.opts.a:
            self.cmd += ["-codec:a", self.opts.a]
        if self.opts.v:
            self.cmd += ["-codec:v", self.opts.v]
        if self.opts.s:
            self.cmd += ["-codec:s", self.opts.s]

        self.cmd += ["-crf", str(self.opts.compress)]

        self.cmd += itertools.chain(
            *(["-codec:" + stream[0].strip("-"), "copy"] for stream in self.opts.copy)
        )

        if not self.opts.disable:
            self.cmd += ["-map", "0"]

        if self.opts.frame is not None:
            self.cmd += ["-r", str(self.opts.frame)]

        self.cmd += self.opts.A + self.opts.V + self.opts.S

        self.cmd += [f"-{stream[0]}n" for stream in self.opts.remove]

        self.cmd += ["-map_chapters", str(-int(self.opts.chapters))]
        self.cmd += ["-map_metadata", str(-int(self.opts.metadata))]

        if self.opts.speed is not None:
            speed_audio, speed_video = self.opts.speed

            audio = float(fractions.Fraction(speed_audio))
            video = float(fractions.Fraction(speed_video))

            k = CHOICES_SPEED[speed_audio]
            n = int(math.log(audio, k))

            extra = audio / (k ** n)

            self.cmd += ["-af", ",".join([f"atempo={k}"] * n + [f"atempo={extra}"])]
            self.cmd += ["-vf", f"setpts=PTS/{video}"]

        if self.opts.trim is not None:
            seek = (self.opts.trim[0] * 3600) + (self.opts.trim[1] * 60) + self.opts.trim[2]
            stop = (self.opts.trim[3] * 3600) + (self.opts.trim[4] * 60) + self.opts.trim[5]
            self.cmd += ["-ss", str(seek), "-to", str(stop)]

        loglevel = collections.defaultdict(lambda: "40", {0: "24", 1: "32"})

        self.cmd += ["-loglevel", loglevel[self.opts.loglevel]]

        if self.opts.ffmpeg:
            self.cmd += self.opts.ffmpeg.strip().split()

        if self.opts.subtitle:
            style = []

            style += [f"PrimaryColour={CHOICES_SUB_COLOR_CHART[self.opts.primary]}"]
            style += [f"OutlineColour={CHOICES_SUB_COLOR_CHART[self.opts.outline]}"]

            style += [f"Fontname={self.opts.fontname}"]
            style += [f"Fontsize={abs(self.opts.fontsize)}"]

            style += [f"Alignment={CHOICES_SUB_ALIGN[self.opts.alignment]}"]

            force_style = ",".join(style)

            self.cmd += ["-vf", f"subtitles={self.opts.subtitle}:force_style='{force_style}'"]

    def execute(self) -> None:
        """Execute the FFmpeg command."""
        i = itertools.count(1)

        total = len(self.opts.files)
        align = len(str(total))

        while not controller.is_set() and self.opts.files:
            file = self.opts.files.pop(0)

            print("[*]", f"[{next(i):>{align}}/{total}]", file)

            output = untouched[file]

            # Also for files with the same name but different extensions
            if os.path.exists(output):
                print("[ ]", "File already exists:", output)
                continue

            cmd = self.cmd + [output, "-i", file]

            try:
                subprocess.run(cmd, stdin=subprocess.DEVNULL, check=True)
            except FileNotFoundError:
                print("[!]", "FFmpeg could not be executed. Exiting.")
                return
            except subprocess.CalledProcessError:
                # Output will be deleted on exit
                corrupted.update({file: untouched.pop(file)})
            else:
                # Output will not be deleted on exit
                completed.update({file: untouched.pop(file)})
