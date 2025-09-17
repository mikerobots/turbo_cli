# UI Display Fix

## The Problem
Messages were overwriting each other because the scroll logic was incorrect.

## The Fix Applied
Updated `/libs/ui/core.py` to properly display the most recent messages:
- When `scroll_offset` is 0 (auto-scroll mode), it now shows the LAST lines in the buffer
- This ensures new messages appear at the bottom and remain visible

## To Test the Fix

Run this in a **real terminal** (not through SSH or pipes):

```bash
# 1. Activate virtual environment
source venv/bin/activate

# 2. Test with diagnostic
python3 tmp/diagnose_ui.py
```

You should now see:
- Messages stay visible (not overwritten)
- New messages appear at the bottom
- Scrolling history works with Page Up/Down

## Alternative: Use Simple CLI

If the UI still has issues, use the simple CLI which doesn't require curses:

```bash
source venv/bin/activate
python3 app/simple_cli.py
```

This provides the same functionality with basic terminal I/O.

## Testing the Full CLI

```bash
# Run the full CLI
./bin/full_cli

# Or with venv activated
source venv/bin/activate
python3 app/full_cli.py
```

Commands to test:
- Type a message and press Enter
- `/help` - Should display help
- `/clear` - Should clear the screen
- `/exit` - Exit the app

The messages should now persist on screen instead of being overwritten.