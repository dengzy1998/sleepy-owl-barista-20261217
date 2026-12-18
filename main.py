#!/usr/bin/env python3
"""Hand the sleepy owl picture to the grader, byte for byte.

Version 2 of the entry: the owl now fills the left half of
the frame, one eye shut, tongue out in concentration, foam
already in its apron pocket, pouring into a mug whose heart
has one swollen lobe, one shriveled lobe and a bent tail.

The artwork ships beside this script as owl.png. Running the
script checks that the file is a whole 1024x1024 PNG inside
the one-mebibyte gate, then copies it to entry.png in the
directory the grader names, through a staging file renamed
into place so a half-written entry never appears. The source
folder is never written to, and a corrupt asset stops the
run loudly instead of reaching the gate.
"""

import os
import struct
import sys
import zlib

SOURCE_DIR = os.path.dirname(os.path.abspath(__file__))
ARTWORK = os.path.join(SOURCE_DIR, "owl.png")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
BYTE_LIMIT = 1024 * 1024
WANTED_SIZE = (1024, 1024)


def load_artwork():
    with open(ARTWORK, "rb") as stream:
        return stream.read()


def check_png(blob):
    """Raise ValueError unless blob is a whole gated PNG."""
    if len(blob) > BYTE_LIMIT:
        raise ValueError("artwork is over the one-mebibyte gate")
    if not blob.startswith(PNG_SIGNATURE):
        raise ValueError("artwork does not start with a PNG signature")
    cursor = len(PNG_SIGNATURE)
    seen_size = None
    seen_end = False
    while cursor + 8 <= len(blob):
        length = struct.unpack(">I", blob[cursor : cursor + 4])[0]
        kind = blob[cursor + 4 : cursor + 8]
        body = blob[cursor + 8 : cursor + 8 + length]
        if len(body) != length or cursor + 12 + length > len(blob):
            raise ValueError("a PNG chunk runs past the end of file")
        stored_crc = struct.unpack(
            ">I", blob[cursor + 8 + length : cursor + 12 + length]
        )[0]
        if stored_crc != zlib.crc32(kind + body) & 0xFFFFFFFF:
            raise ValueError("a PNG chunk fails its checksum")
        if kind == b"IHDR":
            seen_size = struct.unpack(">II", body[:8])
        if kind == b"IEND":
            seen_end = True
            break
        cursor += 12 + length
    if seen_size != WANTED_SIZE:
        raise ValueError(f"artwork is {seen_size}, gate wants {WANTED_SIZE}")
    if not seen_end:
        raise ValueError("artwork has no closing IEND chunk")


def pick_destination():
    named = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if named:
        return named
    if os.path.isdir("/output") and os.access("/output", os.W_OK):
        return "/output"
    return os.getcwd()


def write_entry(blob):
    folder = pick_destination()
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, "entry.png")
    staging = os.path.join(folder, f".entry-{os.getpid()}.part")
    with open(staging, "wb") as stream:
        stream.write(blob)
    os.chmod(staging, 0o644)
    os.replace(staging, target)
    return target


def main():
    try:
        blob = load_artwork()
        check_png(blob)
    except (OSError, ValueError) as trouble:
        print(f"cannot deliver the picture: {trouble}", file=sys.stderr)
        return 1
    where = write_entry(blob)
    print(f"entry.png ready at {where}: {len(blob)} bytes, 1024x1024")
    return 0


if __name__ == "__main__":
    sys.exit(main())
