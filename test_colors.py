#!/usr/bin/env python3
"""
Test script to check terminal color capabilities and display periwinkle color
"""

import curses
import sys


def test_colors(stdscr):
    """Test and display terminal color capabilities"""
    curses.start_color()
    
    # Clear screen
    stdscr.clear()
    
    # Display terminal capabilities
    stdscr.addstr(0, 0, f"Terminal Colors Available: {curses.COLORS}")
    stdscr.addstr(1, 0, f"Can Change Colors: {curses.can_change_color()}")
    stdscr.addstr(2, 0, f"Terminal: {curses.termname().decode('utf-8')}")
    
    stdscr.addstr(4, 0, "Color Tests:")
    
    # Test standard colors
    y = 6
    
    # Standard magenta
    curses.init_pair(1, curses.COLOR_MAGENTA, curses.COLOR_BLACK)
    stdscr.attron(curses.color_pair(1) | curses.A_BOLD)
    stdscr.addstr(y, 0, "Standard Magenta (original)")
    stdscr.attroff(curses.color_pair(1) | curses.A_BOLD)
    
    y += 2
    
    # Standard cyan  
    curses.init_pair(2, curses.COLOR_CYAN, curses.COLOR_BLACK)
    stdscr.attron(curses.color_pair(2) | curses.A_BOLD)
    stdscr.addstr(y, 0, "Standard Cyan (fallback)")
    stdscr.attroff(curses.color_pair(2) | curses.A_BOLD)
    
    y += 2
    
    # Try periwinkle colors if 256 color support
    if curses.COLORS >= 256:
        # Test various periwinkle shades in 256 color palette
        periwinkle_colors = [
            (147, "Color 147 - Light Purple-Blue"),
            (183, "Color 183 - Light Lavender"),
            (189, "Color 189 - Lavender Blue"),
            (111, "Color 111 - Sky Blue"),
            (105, "Color 105 - Light Blue-Purple"),
            (141, "Color 141 - Soft Purple"),
        ]
        
        for i, (color_num, desc) in enumerate(periwinkle_colors):
            curses.init_pair(10 + i, color_num, curses.COLOR_BLACK)
            stdscr.attron(curses.color_pair(10 + i) | curses.A_BOLD)
            stdscr.addstr(y, 0, f"{desc}: This is your status text")
            stdscr.attroff(curses.color_pair(10 + i) | curses.A_BOLD)
            y += 2
            
        # Try custom color if supported
        if curses.can_change_color():
            try:
                # Define custom periwinkle (RGB: ~204, 204, 255)
                curses.init_color(99, 800, 800, 1000)
                curses.init_pair(20, 99, curses.COLOR_BLACK)
                stdscr.attron(curses.color_pair(20) | curses.A_BOLD)
                stdscr.addstr(y, 0, "Custom Periwinkle: This is your status text")
                stdscr.attroff(curses.color_pair(20) | curses.A_BOLD)
                y += 2
            except:
                stdscr.addstr(y, 0, "Custom colors not supported")
                y += 2
    
    stdscr.addstr(y + 1, 0, "Press any key to exit...")
    stdscr.refresh()
    stdscr.getch()


def main():
    """Main entry point"""
    try:
        curses.wrapper(test_colors)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    # Set TERM to support 256 colors if not already set
    import os
    if 'TERM' in os.environ and '256' not in os.environ['TERM']:
        print("TIP: For better color support, try running with:")
        print("  TERM=xterm-256color python3 test_colors.py")
        print()
    
    main()