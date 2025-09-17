# Troubleshooting Guide

## UI Not Displaying Responses

If the full_cli UI starts but doesn't display responses:

### 1. Check Terminal Compatibility
The UI requires a terminal that supports curses. Test with:
```bash
python3 tmp/test_simple_terminal.py
```

### 2. Use Virtual Environment
Always activate the virtual environment:
```bash
source venv/bin/activate
python3 app/full_cli.py
```

Or use the wrapper which uses venv Python directly:
```bash
./bin/full_cli
```

### 3. Run Diagnostic
Check if UI components are working:
```bash
source venv/bin/activate
python3 tmp/diagnose_ui.py
```

### 4. Test with Example App
Test the UI library with the example app (no LLM needed):
```bash
source venv/bin/activate
python3 bin/example_chat.py
```

### 5. Check Logs
Enable debug logging to see what's happening:
```bash
tail -f logs/full_cli.log
tail -f logs/llm_prompts.log
```

## Common Issues

### Terminal Issues
- **SSH/Remote**: Some SSH clients don't support curses properly. Try a different client or use local terminal.
- **Screen/Tmux**: May need to set `TERM=xterm-256color`
- **Windows**: Use WSL or a terminal that supports Unix-style controls

### Python Environment
- **Wrong Python**: Ensure you're using the venv Python (3.7+)
- **Missing Dependencies**: Run `pip install -r requirements.txt` in venv

### LLM Server
- **No Response**: Check LLM server is running at localhost:8080
- **Timeout**: Increase timeout in config.json

## Testing Without UI

To test conversation and tools without the UI:
```bash
# Simple CLI (basic terminal I/O)
python3 app/simple_cli.py

# Run tests
python3 tmp/test_conversation_tools.py
python3 tmp/test_conversation_with_llm.py  # Requires LLM server
```

## Debug Mode

Run with debug output:
```bash
python3 app/simple_cli.py -d "Your prompt here"
```

This will show raw LLM responses to help debug issues.