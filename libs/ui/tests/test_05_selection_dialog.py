#!/usr/bin/env python3
"""
Test 05: Selection Dialog
Test selection dialog component for choosing from options.
"""

import curses
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from libs.ui.base.components import SelectionDialog, StatusBar, Alignment


def test_selection_dialog(stdscr):
    """Test selection dialog component."""
    # Setup
    stdscr.clear()
    curses.curs_set(0)  # Hide cursor

    # Initialize color pairs
    curses.start_color()
    curses.init_pair(1, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_YELLOW, curses.COLOR_BLACK)

    height, width = stdscr.getmaxyx()

    # Create windows
    dialog_height = min(20, height - 6)
    dialog_width = min(60, width - 10)
    dialog_y = (height - dialog_height) // 2
    dialog_x = (width - dialog_width) // 2

    dialog_win = curses.newwin(dialog_height, dialog_width, dialog_y, dialog_x)
    status_win = curses.newwin(1, width, height - 2, 0)

    # Create components
    dialog = SelectionDialog(dialog_win, "Choose Your Option")
    status = StatusBar(status_win)

    # Set options
    options = [
        "Option 1: Start new project",
        "Option 2: Open existing project",
        "Option 3: View documentation",
        "Option 4: Run tests",
        "Option 5: Configure settings",
        "Option 6: Check for updates",
        "Option 7: View logs",
        "Option 8: Export data",
        "Option 9: Import data",
        "Option 10: Clear cache",
        "Option 11: Backup database",
        "Option 12: Restore database",
        "Option 13: View statistics",
        "Option 14: Generate report",
        "Option 15: Exit application",
    ]
    dialog.set_options(options)

    # Track selection
    selected_option = None

    # Set callbacks
    def on_select(option: str, index: int):
        nonlocal selected_option
        selected_option = option
        status.set_text(f"Selected: {option}", Alignment.CENTER, 1)

    def on_cancel():
        status.set_text("Selection cancelled", Alignment.CENTER, 2)

    dialog.on_select = on_select
    dialog.on_cancel = on_cancel

    # Initial status
    status.set_text("Use ↑/↓ to navigate, Enter to select, ESC to cancel", Alignment.CENTER)

    # Ensure screen is ready
    stdscr.refresh()

    # Initial draw before entering loop
    dialog.draw()
    status.draw()
    stdscr.refresh()

    # Main loop
    while True:
        # Handle input
        key = stdscr.getch()

        if key == 27:  # ESC
            on_cancel()
            dialog.draw()
            status.draw()
            stdscr.getch()  # Wait for another key
            break
        elif key == ord('q'):
            break
        else:
            if dialog.handle_key(key):
                if selected_option:
                    # Selection was made
                    dialog.draw()
                    status.draw()
                    stdscr.getch()  # Wait for another key
                    break
            # Redraw after handling key
            dialog.draw()
            status.draw()

    return True


def main():
    """Run the test."""
    print("Test 05: Selection Dialog")
    print("-" * 30)
    print("This test will show a selection dialog.")
    print("Use ↑/↓ to navigate, Enter to select, ESC to cancel.")
    print("\nPress Enter to start...")
    input()

    try:
        result = curses.wrapper(test_selection_dialog)
        if result:
            print("✅ Selection dialog test passed!")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())