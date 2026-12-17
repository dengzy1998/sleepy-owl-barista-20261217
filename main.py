#!/usr/bin/env python3
"""Sleepy owl barista entry.

Copies the shipped picture (owl.png, 1024x1024) to entry.png in the
output directory the grader names. The scene: a tiny owl in a cafe
apron, one eyelid drooping, feathers ruffled, standing on a stack of books to reach a
mug nearly as big as itself and pouring steamed milk into a latte
heart whose lobes never stood a chance of matching: one enormous,
one escaping blob, tail bent sideways. Earnest effort, crooked
result.

The asset is located through __file__, so the program runs from any
working directory, and output is never written beside the source.
Before writing, the PNG is walked chunk by chunk -- signature, CRCs,
IHDR dimensions, IEND -- so a damaged asset fails loudly here rather
than at the gate.
"""

import os
import struct
import sys
import zlib
from pathlib import Path

ASSET = "owl.png"
OUTPUT = "entry.png"
SIDE = 1024
BYTE_CAP = 1_048_576  # the gate's 1 MiB limit
SIGNATURE = b"\x89PNG\r\n\x1a\n"


def asset_file() -> Path:
    """The picture ships beside this file, wherever the repo sits."""
    return Path(__file__).resolve().parent / ASSET


def target_dir() -> Path:
    """Where entry.png belongs.

    MAKEFUN_OUTPUT_DIR wins, then the sealed scorer's /output mount,
    then the current directory for a plain local run.
    """
    named = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if named:
        return Path(named)
    sealed = Path("/output")
    if sealed.is_dir() and os.access(sealed, os.W_OK):
        return sealed
    return Path.cwd()


def inspect_png(data: bytes) -> None:
    """Validate the PNG container the gate will inspect.

    Raises ValueError naming the first problem found: oversize, a bad
    signature, a chunk running past the end of the file, a CRC
    mismatch, wrong IHDR dimensions, or a missing IEND.
    """
    if len(data) > BYTE_CAP:
        raise ValueError(f"asset is {len(data)} bytes, cap is {BYTE_CAP}")
    if not data.startswith(SIGNATURE):
        raise ValueError("asset does not start with the PNG signature")

    cursor = len(SIGNATURE)
    saw_ihdr = False
    saw_iend = False
    while cursor < len(data):
        if cursor + 8 > len(data):
            raise ValueError("truncated chunk header")
        (length,) = struct.unpack(">I", data[cursor : cursor + 4])
        kind = data[cursor + 4 : cursor + 8]
        start = cursor + 8
        end = start + length
        if end + 4 > len(data):
            raise ValueError(f"chunk {kind!r} runs past end of file")
        body = data[start:end]
        (stored,) = struct.unpack(">I", data[end : end + 4])
        if stored != zlib.crc32(kind + body) & 0xFFFFFFFF:
            raise ValueError(f"chunk {kind!r} has a bad CRC")
        if kind == b"IHDR":
            saw_ihdr = True
            width, height = struct.unpack(">II", body[:8])
            if (width, height) != (SIDE, SIDE):
                raise ValueError(
                    f"IHDR says {width}x{height}, gate wants {SIDE}x{SIDE}"
                )
        if kind == b"IEND":
            saw_iend = True
            break
        cursor = end + 4

    if not saw_ihdr:
        raise ValueError("no IHDR chunk")
    if not saw_iend:
        raise ValueError("no IEND chunk")


def place(data: bytes, destination: Path) -> None:
    """Write atomically: a pid-tagged temp file, then a rename.

    Two graders sharing one output directory cannot clobber each
    other's half-written entry, and the rename is atomic on the same
    filesystem. The result is world-readable (0644).
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_name(f"{destination.name}.{os.getpid()}.tmp")
    with open(tmp, "wb") as handle:
        handle.write(data)
    os.chmod(tmp, 0o644)
    os.replace(tmp, destination)


def main() -> int:
    source = asset_file()
    try:
        data = source.read_bytes()
    except OSError as exc:
        print(f"cannot read {source}: {exc}", file=sys.stderr)
        return 1
    try:
        inspect_png(data)
    except ValueError as exc:
        print(f"invalid entry image: {exc}", file=sys.stderr)
        return 1
    target = target_dir() / OUTPUT
    place(data, target)
    print(f"wrote {target} ({len(data)} bytes, {SIDE}x{SIDE})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
