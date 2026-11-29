#!/usr/bin/env python3
"""
Convert the demo cast file to an animated GIF using the `agg` tool.

Requirements:
    Install agg from https://github.com/asciinema/agg/releases
    and ensure it is on your PATH.

Usage:
    python scripts/make_demo_gif.py
"""

import subprocess
import sys
from pathlib import Path

CAST = Path("assets/demo.cast")
GIF = Path("assets/demo.gif")


def main() -> None:
    if not CAST.exists():
        print(f"Cast file not found: {CAST}")
        print("Run: python demo.py --cast assets/demo.cast")
        sys.exit(1)

    result = subprocess.run(
        ["agg", str(CAST), str(GIF)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print("agg failed:")
        print(result.stderr)
        sys.exit(1)

    print(f"GIF saved to {GIF}")


if __name__ == "__main__":
    main()
