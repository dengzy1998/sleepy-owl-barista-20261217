#!/usr/bin/env python3
"""Deliver the sleepy owl barista picture to the grader.

The artwork lives next to this script as owl.png: a tiny owl in a cafe
apron, standing on two stacked books, one eyelid drooping, tipping a
pitcher nearly its own size into an oversized mug. The foam heart it
is producing has one huge lobe, one escaping blob and a sideways
tail -- a first attempt, proudly crooked.

Running this file copies that PNG to entry.png inside the directory
the grader provides. Nothing is written beside the script itself, and
the bytes are verified as a well-formed 1024x1024 PNG first, so a
corrupt asset stops the run instead of reaching the gate.
"""

import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
PICTURE = os.path.join(HERE, "owl.png")
MAX_BYTES = 1024 * 1024
EXPECTED = (1024, 1024)


def read_picture():
    with open(PICTURE, "rb") as handle:
        return handle.read()


def verify(blob):
    """Raise ValueError unless blob is a whole 1024x1024 PNG <= 1 MiB."""
    if len(blob) > MAX_BYTES:
        raise ValueError("picture exceeds the one-mebibyte gate")
    if blob[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("picture does not start with a PNG signature")
    offset = 8
    dimensions = None
    finished = False
    while offset + 8 <= len(blob):
        size = struct.unpack(">I", blob[offset : offset + 4])[0]
        tag = blob[offset + 4 : offset + 8]
        payload = blob[offset + 8 : offset + 8 + size]
        if len(payload) != size or offset + 12 + size > len(blob):
            raise ValueError("a PNG chunk is truncated")
        checksum = struct.unpack(
            ">I", blob[offset + 8 + size : offset + 12 + size]
        )[0]
        if checksum != zlib.crc32(tag + payload) & 0xFFFFFFFF:
            raise ValueError("a PNG chunk fails its checksum")
        if tag == b"IHDR":
            dimensions = struct.unpack(">II", payload[:8])
        if tag == b"IEND":
            finished = True
            break
        offset += 12 + size
    if dimensions != EXPECTED:
        raise ValueError(f"picture is {dimensions}, gate wants {EXPECTED}")
    if not finished:
        raise ValueError("picture has no closing IEND chunk")


def output_directory():
    chosen = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if chosen:
        return chosen
    if os.path.isdir("/output") and os.access("/output", os.W_OK):
        return "/output"
    return os.getcwd()


def deliver(blob):
    folder = output_directory()
    os.makedirs(folder, exist_ok=True)
    destination = os.path.join(folder, "entry.png")
    staging = os.path.join(folder, f".entry-{os.getpid()}.part")
    with open(staging, "wb") as handle:
        handle.write(blob)
    os.chmod(staging, 0o644)
    os.replace(staging, destination)
    return destination


def run():
    try:
        blob = read_picture()
        verify(blob)
    except (OSError, ValueError) as problem:
        print(f"cannot deliver the picture: {problem}", file=sys.stderr)
        return 1
    where = deliver(blob)
    print(f"entry.png ready at {where}: {len(blob)} bytes, 1024x1024")
    return 0


if __name__ == "__main__":
    sys.exit(run())
