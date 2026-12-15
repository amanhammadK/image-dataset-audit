"""Allow running the CLI via `python -m img_audit`."""

from __future__ import annotations

import sys

from img_audit.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
