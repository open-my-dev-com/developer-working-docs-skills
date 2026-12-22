#!/usr/bin/env python3
"""Copy a file the user brought before anything is changed in it.

    python3 backup.py docs/local/meetings/2026-12-15/agenda.pptx

The copy goes to a "backup" folder beside the file, with the time in its name, and is
compared with the original byte for byte. Only when this prints "backed up" may the file be
changed. Standard library only.
"""
from __future__ import annotations

import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path


def digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def main() -> int:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    source = Path(sys.argv[1])
    if not source.is_file():
        sys.exit(f"not a file: {source}")
    folder = source.parent / "backup"
    folder.mkdir(exist_ok=True)
    target = folder / f"{source.stem}.{datetime.now():%Y%m%d-%H%M%S}{source.suffix}"
    number = 1
    while target.exists():
        number += 1
        target = folder / f"{source.stem}.{datetime.now():%Y%m%d-%H%M%S}-{number}{source.suffix}"
    shutil.copy2(source, target)
    if digest(source) != digest(target):
        target.unlink(missing_ok=True)
        sys.exit("NOT backed up: the copy differs from the original. Do not change the file")
    print(f"backed up: {target} ({target.stat().st_size} bytes, identical to the original)")
    if "docs/local" not in source.resolve().as_posix():
        print("NOTE: the file is not under docs/local/, so the backup folder may be in a folder git tracks. "
              "Tell the user; whether it is committed is theirs to decide")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
