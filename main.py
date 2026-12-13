#!/usr/bin/env python3
"""Tkinter Studio v4.6 entry point."""

from designer.designer_window import DesignerWindow


def main() -> None:
    app = DesignerWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
