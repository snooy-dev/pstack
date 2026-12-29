#!/usr/bin/env python3
"""Compatibility entry point for existing agy assignments."""

from pathlib import Path
import runpy
import sys

if __name__ == "__main__":
    if any(arg == "--cli" or arg.startswith("--cli=") for arg in sys.argv[1:]):
        sys.exit("Use run-external.py to select a CLI")
    sys.argv[1:1] = ["--cli", "agy"]
    runpy.run_path(str(Path(__file__).with_name("run-external.py")), run_name="__main__")
