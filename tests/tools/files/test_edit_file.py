from tools.files.edit_file import edit_file


def test_replaces_first_occurrence_and_returns_success(tmp_path):
    target = tmp_path / "doc.md"
    target.write_text("foo bar foo")

    result = edit_file(str(target), "foo", "baz")

    assert result == {"success": True, "data": {"path": str(target)}}
    assert target.read_text() == "baz bar foo"


def test_string_not_found_returns_failure(tmp_path):
    target = tmp_path / "doc.md"
    target.write_text("hello world")

    result = edit_file(str(target), "nonexistent", "replacement")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert len(result["error_message"]) > 0


def test_file_not_found_returns_failure(tmp_path):
    target = tmp_path / "missing.md"

    result = edit_file(str(target), "foo", "bar")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert len(result["error_message"]) > 0
