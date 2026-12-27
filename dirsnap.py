"""dirsnap: record the contents of a directory as one JSON file."""

import argparse
import base64
import json
import sys
from pathlib import Path


def save(directory: Path) -> dict:
    """Return a snapshot: {"files": {relative path with "/": base64 content}}."""
    if not directory.is_dir():
        raise NotADirectoryError(directory)
    files = {}
    for path in sorted(directory.rglob("*")):
        if path.is_file():
            files[path.relative_to(directory).as_posix()] = base64.b64encode(path.read_bytes()).decode("ascii")
    return {"files": files}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="dirsnap", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    save_parser = commands.add_parser("save", help="write a snapshot of DIRECTORY to SNAPSHOT")
    save_parser.add_argument("directory", type=Path)
    save_parser.add_argument("snapshot", type=Path)
    args = parser.parse_args(argv)
    try:
        snapshot = save(args.directory)
        args.snapshot.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8", newline="\n")
    except OSError as error:
        print(f"dirsnap: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
