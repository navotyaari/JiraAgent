from pathlib import Path


def edit_file(path: str, old_string: str, new_string: str) -> dict:
    target = Path(path)
    if not target.exists():
        return {"success": False, "error_message": f"File not found: {path}"}
    try:
        content = target.read_text(encoding="utf-8")
        if old_string not in content:
            return {"success": False, "error_message": f"String not found in {path}"}
        target.write_text(content.replace(old_string, new_string, 1), encoding="utf-8")
        return {"success": True, "data": {"path": path}}
    except Exception as exc:
        return {"success": False, "error_message": str(exc)}
