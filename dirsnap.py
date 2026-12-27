"""dirsnap: record the contents of a directory as one JSON file, and restore it."""

import argparse
import base64
import binascii
import json
import os
import re
import stat
import sys
from pathlib import Path

_DRIVE_PREFIX = re.compile(r"^[A-Za-z]:")


def save(directory: Path) -> dict:
    """Return a snapshot: {"files": {relative path with "/": base64 content}}."""
    if not directory.is_dir():
        raise NotADirectoryError(directory)
    files = {}
    for path in sorted(directory.rglob("*")):
        if path.is_file():
            files[path.relative_to(directory).as_posix()] = base64.b64encode(path.read_bytes()).decode("ascii")
    return {"files": files}


def _validate_path(name: str) -> list[str]:
    if not isinstance(name, str) or not name:
        raise ValueError(f"refused path in snapshot: {name!r}")
    if "\\" in name or name.startswith("/") or _DRIVE_PREFIX.match(name):
        raise ValueError(f"refused path in snapshot: {name}")
    parts = name.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"refused path in snapshot: {name}")
    return parts


def _remove_file(path: Path) -> None:
    try:
        path.unlink()
    except PermissionError:
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        path.unlink()


def restore(snapshot: dict, directory: Path) -> None:
    """Make directory contain exactly the files recorded in snapshot."""
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("files"), dict):
        raise ValueError("invalid snapshot: expected an object with a 'files' object")
    files = {}
    for name, encoded in snapshot["files"].items():
        parts = _validate_path(name)
        if not isinstance(encoded, str):
            raise ValueError(f"invalid content in snapshot for: {name}")
        files[name] = (parts, base64.b64decode(encoded, validate=True))

    directory.mkdir(parents=True, exist_ok=True)
    for name, (parts, content) in sorted(files.items()):
        target = directory.joinpath(*parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_file() and target.read_bytes() == content:
            continue
        try:
            target.write_bytes(content)
        except PermissionError:
            os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
            target.write_bytes(content)

    paths = sorted(directory.rglob("*"), key=lambda path: len(path.parts), reverse=True)
    for path in paths:
        if path.is_file() and path.relative_to(directory).as_posix() not in files:
            _remove_file(path)
    for path in paths:
        if path.is_dir():
            try:
                path.rmdir()
            except OSError:
                pass


def _fail(error: Exception) -> int:
    message = " ".join(str(error).splitlines())
    print(f"dirsnap: {message}", file=sys.stderr)
    return 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="dirsnap", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    save_parser = commands.add_parser("save", help="write a snapshot of DIRECTORY to SNAPSHOT")
    save_parser.add_argument("directory", type=Path)
    save_parser.add_argument("snapshot", type=Path)
    restore_parser = commands.add_parser("restore", help="make DIRECTORY contain exactly the files in SNAPSHOT")
    restore_parser.add_argument("snapshot", type=Path)
    restore_parser.add_argument("directory", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "save":
            snapshot = save(args.directory)
            args.snapshot.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8", newline="\n")
        else:
            snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
            restore(snapshot, args.directory)
    except (OSError, ValueError, binascii.Error) as error:
        return _fail(error)
    return 0


if __name__ == "__main__":
    sys.exit(main())
