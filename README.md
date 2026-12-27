# dirsnap

A small command-line tool that records a directory as one JSON file and restores it, on Linux and Windows (including Git Bash).

```
python dirsnap.py save DIRECTORY SNAPSHOT
python dirsnap.py restore SNAPSHOT DIRECTORY
```

File contents are stored byte for byte, so line endings are kept. Paths in the snapshot always use `/`.

`restore` makes `DIRECTORY` contain exactly the files recorded in `SNAPSHOT`: it creates missing folders, writes each file byte for byte, replaces files whose content differs (including read-only files), deletes files that are not in the snapshot, and removes folders left empty. Snapshot paths that would land outside `DIRECTORY` (`..`, absolute paths, and Windows forms such as `C:/x`, `sub/C:/x` or `..\x`), as well as names that are invalid on Windows (a backslash, `< > : " | ? *`, a trailing dot or space, or a reserved device name such as `NUL`), are refused with exit code 1 and no changes. An unreadable or invalid snapshot also exits with code 1 and one line on stderr.

## Why this repository exists

It is a public example of a cloud coding agent working on software that must run on Windows. [Orbi](https://orbi.build) runs its agent on Linux. The Windows evidence comes from the `windows-latest` job in this repository's GitHub Actions, where the smoke test runs in Git Bash. The Issues, pull requests and CI runs are left as they happened.

## License

MIT
