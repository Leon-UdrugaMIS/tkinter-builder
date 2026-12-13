#!/usr/bin/env python3
"""Tkinter Studio v4.6 entry point."""

import sys
import tkinter as tk

from designer.designer_window import DesignerWindow


def main() -> None:
    try:
        app = DesignerWindow()
    except tk.TclError as exc:
        message = str(exc).lower()
        if "no display name" in message or "couldn't connect to display" in message:
            print(
                "Tkinter Studio needs a graphical display. Run it from a desktop "
                "session, or use Xvfb for headless testing (xvfb-run -a python3 main.py).",
                file=sys.stderr,
            )
            raise SystemExit(2) from exc
        raise
    app.mainloop()


if __name__ == "__main__":
    main()
