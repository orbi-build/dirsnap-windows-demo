import base64
import json

import dirsnap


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
