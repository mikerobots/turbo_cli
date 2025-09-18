#!/usr/bin/env python3
"""
Test the new UI widgets library.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.ui.widgets import (
    Spinner,
    StatusBuilder,
    ContextDisplay,
    WelcomeMessage,
    ProgressIndicator,
    SymbolSets,
    FormatUtils,
)


def test_spinner():
    """Test spinner widget."""
    print("Testing Spinner:")
    print("-" * 40)

    # Test different styles
    for style in ['dots', 'line', 'circle', 'braille', 'arrow', 'box', 'bounce']:
        spinner = Spinner(style)
        frames = []
        for _ in range(10):
            frames.append(spinner.advance())
        print(f"  {style:10s}: {' '.join(frames)}")
    print()


def test_status_builder():
    """Test status builder."""
    print("Testing StatusBuilder:")
    print("-" * 40)

    spinner = Spinner('dots')

    status = StatusBuilder() \
        .add_spinner(spinner) \
        .add_text("Processing") \
        .add_separator() \
        .add_percentage(75.5, "Progress") \
        .add_separator() \
        .add_counter(15, 20, "Files") \
        .build()

    print(f"  Built status: {status}")
    print()


def test_context_display():
    """Test context display."""
    print("Testing ContextDisplay:")
    print("-" * 40)

    # Test different usage levels
    for usage in [25, 50, 80, 95]:
        context = ContextDisplay(usage, total_tokens=usage * 1000, max_tokens=100000)
        status, color = context.get_status()
        print(f"  {usage:3d}% usage: {status} (color: {color})")

    # Test streaming status
    spinner = Spinner('dots')
    context = ContextDisplay(60, total_tokens=60000)
    status, color = context.get_streaming_status(spinner)
    print(f"  Streaming: {status} (color: {color})")
    print()


def test_welcome_message():
    """Test welcome message builder."""
    print("Testing WelcomeMessage:")
    print("-" * 40)

    welcome = WelcomeMessage("Test Application") \
        .add_info("📅 Date", "2024-01-15") \
        .add_info("📁 Directory", "/home/user/project") \
        .add_separator() \
        .add_section("Features", [
            "Feature 1",
            "Feature 2",
            "Feature 3"
        ]) \
        .build()

    print(welcome)
    print()


def test_progress_indicator():
    """Test progress indicator."""
    print("Testing ProgressIndicator:")
    print("-" * 40)

    # Determinate progress
    progress = ProgressIndicator(total=100, show_percentage=True, show_bar=True)

    for i in [0, 25, 50, 75, 100]:
        progress.update(i)
        print(f"  {progress.get_display()}")

    # Indeterminate progress
    print("\n  Indeterminate:")
    progress = ProgressIndicator()
    progress.update(42)
    print(f"  {progress.get_display()}")
    print()


def test_symbol_sets():
    """Test symbol sets."""
    print("Testing SymbolSets:")
    print("-" * 40)

    print(f"  Success: {SymbolSets.SUCCESS}")
    print(f"  Error: {SymbolSets.ERROR}")
    print(f"  Warning: {SymbolSets.WARNING}")
    print(f"  Info: {SymbolSets.INFO}")
    print(f"  In Progress: {SymbolSets.IN_PROGRESS}")
    print(f"  Completed: {SymbolSets.COMPLETED}")
    print(f"  Tools: {SymbolSets.TOOLS}")
    print(f"  Clipboard: {SymbolSets.CLIPBOARD}")
    print()


def test_format_utils():
    """Test format utilities."""
    print("Testing FormatUtils:")
    print("-" * 40)

    # Test truncate
    text = "This is a very long text that needs to be truncated"
    print(f"  Truncate: '{FormatUtils.truncate(text, 20)}'")

    # Test file size formatting
    sizes = [500, 1024, 1024*1024, 1024*1024*1024]
    for size in sizes:
        print(f"  {size:15,} bytes = {FormatUtils.format_size(size)}")

    # Test duration formatting
    durations = [15.5, 90, 3665, 7200]
    for duration in durations:
        print(f"  {duration:8.1f} seconds = {FormatUtils.format_duration(duration)}")

    # Test timestamp
    from datetime import datetime
    now = datetime.now()
    print(f"  Timestamp: {FormatUtils.format_timestamp(now)}")
    print()


def main():
    """Run all tests."""
    print("=" * 50)
    print("UI Widgets Test Suite")
    print("=" * 50)
    print()

    test_spinner()
    test_status_builder()
    test_context_display()
    test_welcome_message()
    test_progress_indicator()
    test_symbol_sets()
    test_format_utils()

    print("=" * 50)
    print("All tests completed!")
    print("=" * 50)


if __name__ == "__main__":
    main()