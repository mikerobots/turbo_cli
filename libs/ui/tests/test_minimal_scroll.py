#!/usr/bin/env python3
"""
Minimal test to verify scrolling works.
"""

import curses


def test(stdscr):
    """Minimal scrolling test."""
    stdscr.clear()
    curses.curs_set(0)

    height, width = stdscr.getmaxyx()

    # Simple list of lines
    lines = [f"Line {i+1}" for i in range(50)]
    scroll_pos = 0

    while True:
        # Clear screen
        stdscr.clear()

        # Calculate display area (leave 2 lines for info)
        display_height = height - 2

        # Draw visible lines
        visible_lines = lines[scroll_pos:scroll_pos + display_height]
        for i, line in enumerate(visible_lines):
            if i < display_height:
                try:
                    stdscr.addstr(i, 0, line)
                except:
                    pass

        # Draw info
        max_scroll = max(0, len(lines) - display_height)
        info = f"Pos: {scroll_pos}/{max_scroll} | Lines: {len(lines)} | ↑/↓: Scroll | q: Quit"
        try:
            stdscr.addstr(height - 1, 0, info[:width-1])
        except:
            pass

        stdscr.refresh()

        # Handle input
        key = stdscr.getch()

        if key == ord('q'):
            break
        elif key == curses.KEY_UP:
            if scroll_pos > 0:
                scroll_pos -= 1
        elif key == curses.KEY_DOWN:
            if scroll_pos < max_scroll:
                scroll_pos += 1
        elif key == curses.KEY_HOME:
            scroll_pos = 0
        elif key == curses.KEY_END:
            scroll_pos = max_scroll

    return True


if __name__ == "__main__":
    print("Minimal Scroll Test")
    print("Press Enter to start...")
    input()

    try:
        result = curses.wrapper(test)
        print("✅ Test completed")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()