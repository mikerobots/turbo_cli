# Claude Development Guidelines

## 🚨 CRITICAL: Virtual Environment Usage 🚨

**THIS PROJECT USES A PYTHON VIRTUAL ENVIRONMENT (venv)**

⚠️ **ALWAYS activate the virtual environment before running ANY Python commands:**
```bash
source venv/bin/activate
```

⚠️ **NEVER use system Python or pip. ALWAYS use:**
- `python3` (after activating venv)
- `pip` (after activating venv)
- NOT `/usr/bin/python3` or `python3 -m pip`

⚠️ **To install dependencies:**
```bash
source venv/bin/activate
pip install -r requirements.txt
```

**The venv is already created and configured in `/home/mike/cli/venv/`**

## System Design Documentation

📚 **For understanding the system architecture and design decisions, start with the [Master Design Document](./design/DESIGN.md)**

The design documentation provides:
- Comprehensive overview of all subsystems
- Architecture principles and patterns
- Data flow diagrams
- Design decisions and rationale
- Future roadmap and considerations

This is the best starting point for understanding how the system works and why it was built this way.

## Project Structure Guidelines

### Test Scripts Location
- **All test scripts and temporary files should be created in the `./tmp` folder**
- Keep the main project directory clean and organized
- Use `./tmp` for:
  - Test scripts
  - Temporary data files
  - Debug outputs
  - Experimental code

### Directory Structure
```
cli/
├── config.json          # Main configuration - DO NOT clutter
├── base/               # Core system components
├── messaging/          # Message management system
├── tmp/               # TEST SCRIPTS GO HERE
│   └── (test files)
├── logs/              # Log files (auto-created)
└── (main app files)
```

## Development Rules

1. **Test File Location**: When creating test scripts, always use:
   ```python
   # Create test files in tmp/
   /home/mike/cli/tmp/test_something.py
   ```

2. **Keep Root Clean**: Do not create test or temporary files in `/home/mike/cli/`

3. **Module Testing**: When testing modules, import from parent directory:
   ```python
   import sys
   sys.path.append('..')
   from base import Config
   from messaging import ConversationManager
   ```

## Code Quality Standards

### Linting and Type Checking
- Run linting checks before finalizing code
- Ensure proper type hints where applicable
- Follow PEP 8 style guidelines

### Testing Commands
```bash
# Run tests from project root
python3 tmp/test_script.py

# Keep main directory for production code only
```

## Configuration Notes

The project now includes an `llm_server` configuration section for local LLM server integration:
- Host: localhost
- Port: 8080
- Supports both chat completions and standard completions
- Configurable model parameters (temperature, max_tokens, etc.)

## Important Reminders

- The `config.json` file has been updated with LLM server settings
- Always check existing configuration before modifying
- Use the Config class for all configuration access
- Use the AppLogger for all logging needs
- Message filters are loaded dynamically from `messaging/filters/`
- **NEVER use mock mode servers or mock LLM responses unless explicitly approved by the user**
- **NEVER run full_cli.py as you can't use cursor**

SUPER IMPORTANT! After any major system changes update the main README.md file.