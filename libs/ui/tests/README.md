# UI Component Tests

This directory contains incremental tests for UI components, building from simple to complex.

## Test Structure

Each test focuses on a specific component or concept:

1. **test_01_basic_screen.py** - Basic curses initialization and text display
2. **test_02_colors.py** - Color support and text attributes
3. **test_03_text_display.py** - Scrollable text display component
4. **test_04_input_field.py** - Input field with cursor and editing
5. **test_05_selection_dialog.py** - Selection dialog component
6. **test_06_message_list.py** - Chat-like message list component
7. **test_07_combined.py** - All components working together

## Running Tests

### Run all tests interactively:
```bash
python3 libs/ui/tests/run_tests.py
```

### Run a specific test:
```bash
# By number
python3 libs/ui/tests/run_tests.py 3

# By name
python3 libs/ui/tests/test_03_text_display.py
```

### List available tests:
```bash
python3 libs/ui/tests/run_tests.py --list
```

## Components API

All components inherit from the `Component` base class and implement:

- `draw()` - Render the component
- `handle_key(key)` - Process keyboard input
- `clear()` - Clear the component's window
- `refresh()` - Refresh the display

### Example Usage

```python
from libs.ui.simple_components import MessageList, InputField, StatusBar

# Create windows
message_win = curses.newwin(20, 80, 0, 0)
input_win = curses.newwin(1, 80, 21, 0)
status_win = curses.newwin(1, 80, 22, 0)

# Create components
messages = MessageList(message_win)
input_field = InputField(input_win, "> ")
status = StatusBar(status_win)

# Add messages
messages.add_message("User", "Hello!", 1)
messages.add_message("Assistant", "Hi there!", 2)

# Set callbacks
input_field.on_submit = lambda text: messages.add_message("User", text, 1)

# Main loop
while True:
    messages.draw()
    input_field.draw()
    status.draw()

    key = stdscr.getch()
    if not input_field.handle_key(key):
        messages.handle_key(key)
```

## Troubleshooting

### Terminal Issues

If tests fail with curses errors:

1. **Check terminal support**:
   ```bash
   echo $TERM  # Should be xterm, xterm-256color, etc.
   ```

2. **Set proper terminal**:
   ```bash
   export TERM=xterm-256color
   ```

3. **Use a real terminal**: Tests won't work over SSH without proper terminal emulation

### Color Issues

If colors don't display correctly:

1. Check color support:
   ```bash
   tput colors  # Should return 8, 16, or 256
   ```

2. Test with basic colors first (test_02_colors.py)

## Component Features

### TextDisplay
- Scrollable text with color support
- Auto-scroll to bottom
- Page Up/Down support

### InputField
- Cursor movement (arrows, Home, End)
- Text editing (backspace, delete)
- Command history (Up/Down arrows)
- Callbacks on submit

### StatusBar
- Text alignment (left, center, right)
- Color support
- Dynamic updates

### SelectionDialog
- Scrollable option list
- Keyboard navigation
- Select/Cancel callbacks
- Highlighted selection

### MessageList
- Chat-style message display
- Sender labels with colors
- Auto-wrapping of long messages
- Scrollable history

## Next Steps

After testing individual components, you can:

1. Use them in your application
2. Extend components with new features
3. Create composite components
4. Build a complete UI application

See `test_07_combined.py` for an example of combining multiple components.