# Repetition Prevention Summary

## Problem Identified
The LLM was producing repeating strings, particularly when asked to run commands multiple times. Example from logs:
- User: "run ls"
- Assistant: "I see the same listing as before..." (without actually running ls)
- This pattern would repeat, causing the same response to be given multiple times

## Solutions Implemented

### 1. Updated System Prompts

#### Main System Prompt (`prompts/system_prompt.md`)
Added explicit **CRITICAL COMMAND EXECUTION RULES** section:
- NEVER assume command results
- ALWAYS execute commands when asked
- NEVER say "I already ran this" without actually running it
- ALWAYS use fresh tool calls for current information

#### Full CLI System Prompt (`prompts/full_cli_system.md`)
Enhanced with stronger language:
- **ALWAYS** execute commands when asked, even if run before
- **NEVER** say "I see the same listing as before" without running
- **NEVER** assume file contents or command outputs from memory
- If user says "run ls" or "run ls again" - MUST RUN IT, no exceptions

### 2. Repetition Detection Filter

Created `libs/messaging/filters/repetition_filter.py`:

**Features:**
- Detects excessive character repetition (e.g., "========...")
- Detects phrase repetition (same phrase repeated 5+ times)
- Detects line repetition (same line repeated multiple times)
- Detects block repetition (multi-line blocks repeated 3+ times)

**Detection Methods:**
1. **Character Repetition**: Regex pattern to find 50+ consecutive identical characters
2. **Phrase Repetition**: Counts occurrences of phrases (10+ chars) appearing 5+ times
3. **Line Repetition**: Tracks individual lines appearing more than 5 times
4. **Block Repetition**: Detects 2-10 line blocks repeated 3+ times

### 3. Integration into Full CLI

Modified `app/full_cli.py` to:
- Import the repetition filter
- Check for repetition during token streaming
- Stop streaming if repetition detected
- Add warning message to user: "[⚠️ Response stopped due to repetition]"
- Log the repetition event for debugging

**Implementation in streaming callback:**
```python
# Check for repetition in accumulated response
current_text = ''.join(response_chunks)
has_repetition, rep_desc = check_for_repetition(current_text)

if has_repetition:
    # Stop streaming and warn user
    warning = f"\n\n[⚠️ Response stopped due to repetition: {rep_desc}]"
    # Update UI and signal completion
```

## Testing

Created comprehensive test suite (`tmp/test_repetition_filter.py`):
- Tests normal text (no false positives)
- Tests character repetition detection
- Tests phrase repetition detection
- Tests line repetition detection
- Tests multi-line block repetition
- Tests real examples from logs
- **Result: 100% test pass rate**

## Key Files Modified

1. `/home/mike/cli/prompts/system_prompt.md` - Added critical command execution rules
2. `/home/mike/cli/prompts/full_cli_system.md` - Enhanced with stronger anti-repetition language
3. `/home/mike/cli/libs/messaging/filters/repetition_filter.py` - New repetition detection filter
4. `/home/mike/cli/app/full_cli.py` - Integrated repetition detection into streaming

## Benefits

1. **Prevents Infinite Loops**: Stops responses that get stuck repeating
2. **Ensures Fresh Data**: LLM always executes commands instead of assuming
3. **Better User Experience**: No more frustrating "I see the same..." responses
4. **Graceful Handling**: Warns user when repetition is detected and stopped
5. **Debugging Support**: Logs repetition events for analysis

## Configuration

The repetition filter is configurable with these parameters:
- `max_consecutive_repeats`: Max allowed consecutive character repeats (default: 50)
- `max_phrase_repeats`: Max times a phrase can repeat (default: 5)
- `min_phrase_length`: Minimum length for phrase detection (default: 10)

## Result

The combination of:
1. Clear, emphatic system prompt instructions
2. Real-time repetition detection
3. Automatic response truncation

Should effectively prevent the LLM from producing repeating strings and ensure it always executes commands when requested rather than assuming previous results.