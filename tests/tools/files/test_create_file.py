from tools.files.create_file import create_file


def test_creates_file_with_correct_content(tmp_path):
    target = tmp_path / "output.md"
    result = create_file(str(target), "# Hello\n\nWorld")

    assert result == {"success": True, "data": {"path": str(target)}}
    assert target.read_text() == "# Hello\n\nWorld"


def test_overwrites_existing_file(tmp_path):
    target = tmp_path / "output.md"
    target.write_text("old content")

    result = create_file(str(target), "new content")

    assert result == {"success": True, "data": {"path": str(target)}}
    assert target.read_text() == "new content"


def test_missing_parent_directory_returns_failure(tmp_path):
    target = tmp_path / "nonexistent_dir" / "output.md"

    result = create_file(str(target), "content")

    assert result["success"] is False
    assert isinstance(result["error_message"], str)
    assert len(result["error_message"]) > 0
