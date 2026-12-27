# dirsnap

A small command-line tool that records a directory as one JSON file, on Linux and Windows.

```
python dirsnap.py save DIRECTORY SNAPSHOT
```

File contents are stored byte for byte, so line endings are kept. Paths in the snapshot always use `/`.

## Why this repository exists

It is a public example of a cloud coding agent working on software that must run on Windows. [Orbi](https://orbi.build) runs its agent on Linux. The Windows evidence comes from the `windows-latest` job in this repository's GitHub Actions, where the smoke test runs in Git Bash. The Issues, pull requests and CI runs are left as they happened.

## License

MIT
