from pathlib import Path


def create_file(path: str, content: str) -> dict:
    target = Path(path)
    if not target.parent.exists():
        return {"success": False, "error_message": f"Parent directory does not exist: {target.parent}"}
    try:
        target.write_text(content, encoding="utf-8")
        return {"success": True, "data": {"path": path}}
    except Exception as exc:
        return {"success": False, "error_message": str(exc)}
