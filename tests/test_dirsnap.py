import base64
import json
import stat

import pytest

import dirsnap


def _write_snapshot(path, files):
    payload = {"files": {name: base64.b64encode(content).decode("ascii") for name, content in files.items()}}
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_save_records_nested_files_with_forward_slashes(tmp_path):
    source = tmp_path / "source"
    (source / "a" / "b").mkdir(parents=True)
    (source / "a" / "b" / "data.bin").write_bytes(b"one\r\ntwo\n\x00")
    target = tmp_path / "snap.json"

    assert dirsnap.main(["save", str(source), str(target)]) == 0

    files = json.loads(target.read_text(encoding="utf-8"))["files"]
    assert list(files) == ["a/b/data.bin"]
    assert base64.b64decode(files["a/b/data.bin"]) == b"one\r\ntwo\n\x00"


def test_save_reports_a_missing_directory(tmp_path, capsys):
    assert dirsnap.main(["save", str(tmp_path / "missing"), str(tmp_path / "snap.json")]) == 1
    assert "missing" in capsys.readouterr().err


def test_restore_writes_files_and_creates_missing_directories(tmp_path, capsys):
    snapshot = tmp_path / "snap.json"
    content = b"one\r\ntwo\n\x00\xff"
    _write_snapshot(snapshot, {"a/b/data.bin": content})
    target = tmp_path / "new" / "dir"

    assert dirsnap.main(["restore", str(snapshot), str(target)]) == 0

    assert (target / "a" / "b" / "data.bin").read_bytes() == content
    assert capsys.readouterr().err == ""


def test_restore_deletes_extra_files_and_emptied_folders(tmp_path, capsys):
    snapshot = tmp_path / "snap.json"
    _write_snapshot(snapshot, {"keep/file.txt": b"keep"})
    target = tmp_path / "target"
    (target / "keep").mkdir(parents=True)
    (target / "keep" / "file.txt").write_bytes(b"keep")
    (target / "keep" / "old.txt").write_bytes(b"old")
    readonly = target / "extra" / "nested" / "locked.txt"
    readonly.parent.mkdir(parents=True)
    readonly.write_bytes(b"locked")
    readonly.chmod(stat.S_IREAD)
    empty = target / "empty"
    empty.mkdir()

    assert dirsnap.main(["restore", str(snapshot), str(target)]) == 0

    assert (target / "keep" / "file.txt").read_bytes() == b"keep"
    assert not (target / "keep" / "old.txt").exists()
    assert not (target / "extra").exists()
    assert not empty.exists()
    assert capsys.readouterr().err == ""


def test_restore_replaces_readonly_file_with_different_content(tmp_path, capsys):
    snapshot = tmp_path / "snap.json"
    _write_snapshot(snapshot, {"file.txt": b"new\r\n"})
    target = tmp_path / "target"
    target.mkdir()
    changed = target / "file.txt"
    changed.write_bytes(b"old")
    changed.chmod(stat.S_IREAD)

    assert dirsnap.main(["restore", str(snapshot), str(target)]) == 0

    assert changed.read_bytes() == b"new\r\n"
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize(
    "bad_path",
    [
        "../outside.txt",
        "/abs.txt",
        "C:/x.txt",
        "..\\x.txt",
        "sub/../../outside.txt",
        "sub/C:/x.txt",
        "sub/C:relative.txt",
        "dir/.. /outside.txt",
        "dir/NUL.txt",
        "dir/bad?name.txt",
    ],
)
def test_restore_refuses_paths_outside_directory(tmp_path, capsys, bad_path):
    snapshot = tmp_path / "snap.json"
    _write_snapshot(snapshot, {"new.txt": b"new", bad_path: b"bad"})
    target = tmp_path / "target"
    target.mkdir()
    (target / "keep.txt").write_bytes(b"keep")

    assert dirsnap.main(["restore", str(snapshot), str(target)]) == 1

    captured = capsys.readouterr()
    assert bad_path in captured.err
    assert len(captured.err.strip().splitlines()) == 1
    assert (target / "keep.txt").read_bytes() == b"keep"
    assert not (target / "new.txt").exists()
    assert sorted(path.name for path in target.iterdir()) == ["keep.txt"]
    assert not (tmp_path / "outside.txt").exists()


@pytest.mark.parametrize("content", ["not json", '{"files": 5}', '{"files": {"a.txt": "@@@"}}'])
def test_restore_rejects_invalid_snapshot_without_changing_directory(tmp_path, capsys, content):
    snapshot = tmp_path / "snap.json"
    snapshot.write_text(content, encoding="utf-8")
    target = tmp_path / "target"
    target.mkdir()
    (target / "keep.txt").write_bytes(b"keep")

    assert dirsnap.main(["restore", str(snapshot), str(target)]) == 1

    error = capsys.readouterr().err
    assert error.strip()
    assert len(error.strip().splitlines()) == 1
    assert (target / "keep.txt").read_bytes() == b"keep"
    assert sorted(path.name for path in target.iterdir()) == ["keep.txt"]


def test_restore_rejects_missing_snapshot_without_creating_directory(tmp_path, capsys):
    target = tmp_path / "target"

    assert dirsnap.main(["restore", str(tmp_path / "missing.json"), str(target)]) == 1

    error = capsys.readouterr().err
    assert "missing.json" in error
    assert len(error.strip().splitlines()) == 1
    assert not target.exists()


def test_restore_replaces_conflicting_files_and_folders(tmp_path, capsys):
    snapshot = tmp_path / "snap.json"
    _write_snapshot(snapshot, {"now_file": b"file", "now_dir/child.txt": b"child"})
    target = tmp_path / "target"
    (target / "now_file").mkdir(parents=True)
    (target / "now_file" / "stale.txt").write_bytes(b"stale")
    (target / "now_dir").write_bytes(b"was a file")

    assert dirsnap.main(["restore", str(snapshot), str(target)]) == 0

    assert (target / "now_file").read_bytes() == b"file"
    assert (target / "now_dir" / "child.txt").read_bytes() == b"child"
    assert capsys.readouterr().err == ""


def test_restore_keeps_a_case_variant_file_on_case_insensitive_filesystem(tmp_path, capsys):
    snapshot = tmp_path / "snap.json"
    content = b"snap"
    _write_snapshot(snapshot, {"Name.txt": content})
    target = tmp_path / "target"
    target.mkdir()
    (target / "name.txt").write_bytes(b"old")

    assert dirsnap.main(["restore", str(snapshot), str(target)]) == 0

    assert len(list(target.iterdir())) == 1
    assert (target / "Name.txt").read_bytes() == content
    assert capsys.readouterr().err == ""


def test_save_restore_save_produces_identical_snapshot(tmp_path):
    source = tmp_path / "source"
    (source / "nested").mkdir(parents=True)
    (source / "nested" / "crlf.txt").write_bytes(b"line one\r\nline two\r\n")
    (source / "data.bin").write_bytes(b"\x00\x01\xffbinary\r\n")
    first = tmp_path / "first.json"
    assert dirsnap.main(["save", str(source), str(first)]) == 0

    restored = tmp_path / "restored"
    restored.mkdir()
    assert dirsnap.main(["restore", str(first), str(restored)]) == 0

    second = tmp_path / "second.json"
    assert dirsnap.main(["save", str(restored), str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
