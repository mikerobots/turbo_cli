#!/usr/bin/env python3

import sys
import os
from pathlib import Path
import time
import logging as std_logging

sys.path.append('..')

from libs.logging_manager import (
    init,
    create_logger,
    get_logger,
    log,
    debug,
    info,
    warning,
    error,
    critical,
    set_level,
    get_log_file_path,
    list_loggers,
    rotate_log,
    clear_log,
    clear_all_logs,
    reset_all,
    create_custom_formatter,
    LogLevel
)


def test_basic_logging():
    print("\n=== Testing Basic Logging ===")

    init(logs_dir="logs", default_level=LogLevel.DEBUG)

    logger = create_logger("test_basic")
    print(f"Created logger: test_basic")

    debug("test_basic", "This is a debug message")
    info("test_basic", "This is an info message")
    warning("test_basic", "This is a warning message")
    error("test_basic", "This is an error message")
    critical("test_basic", "This is a critical message")

    log_path = get_log_file_path("test_basic")
    print(f"Log file path: {log_path}")

    if log_path and log_path.exists():
        print(f"Log file exists: {log_path.exists()}")
        with open(log_path, 'r') as f:
            lines = f.readlines()
            print(f"Number of log entries: {len(lines)}")
            print("Sample log entry:", lines[0].strip() if lines else "No entries")


def test_multiple_loggers():
    print("\n=== Testing Multiple Loggers ===")

    create_logger("app")
    create_logger("database")
    create_logger("api")

    info("app", "Application started")
    info("database", "Database connection established", host="localhost", port=5432)
    error("api", "API request failed", endpoint="/users", status_code=404)

    loggers = list_loggers()
    print(f"Active loggers: {loggers}")

    for logger_key in loggers:
        log_path = get_log_file_path(logger_key)
        if log_path and log_path.exists():
            print(f"  {logger_key}: {log_path.stat().st_size} bytes")


def test_custom_formatter():
    print("\n=== Testing Custom Formatter ===")

    custom_formatter = create_custom_formatter(
        fmt='[%(levelname)s] %(asctime)s | %(message)s',
        datefmt='%H:%M:%S'
    )

    logger = create_logger("custom_format", formatter=custom_formatter)

    info("custom_format", "Message with custom format")
    error("custom_format", "Error with custom format")

    log_path = get_log_file_path("custom_format")
    if log_path and log_path.exists():
        with open(log_path, 'r') as f:
            print("Custom formatted logs:")
            for line in f:
                print(f"  {line.strip()}")


def test_log_levels():
    print("\n=== Testing Log Levels ===")

    create_logger("level_test", level=LogLevel.WARNING)

    debug("level_test", "This debug should NOT appear")
    info("level_test", "This info should NOT appear")
    warning("level_test", "This warning SHOULD appear")
    error("level_test", "This error SHOULD appear")

    log_path = get_log_file_path("level_test")
    if log_path and log_path.exists():
        with open(log_path, 'r') as f:
            lines = f.readlines()
            print(f"Lines in log (should be 2): {len(lines)}")

    print("Changing level to DEBUG...")
    set_level("level_test", LogLevel.DEBUG)

    debug("level_test", "This debug SHOULD now appear")
    info("level_test", "This info SHOULD now appear")

    if log_path and log_path.exists():
        with open(log_path, 'r') as f:
            lines = f.readlines()
            print(f"Lines in log after level change: {len(lines)}")


def test_log_rotation():
    print("\n=== Testing Log Rotation ===")

    create_logger("rotation_test")

    for i in range(100):
        info("rotation_test", f"Message {i}" * 100)

    log_path = get_log_file_path("rotation_test")
    if log_path and log_path.exists():
        size_kb = log_path.stat().st_size / 1024
        print(f"Log size before rotation: {size_kb:.2f} KB")

    rotate_log("rotation_test", max_size_mb=0.01)

    rotated_files = list(Path("logs").glob("rotation_test_*.log"))
    print(f"Rotated files created: {len(rotated_files)}")

    if log_path and log_path.exists():
        size_kb = log_path.stat().st_size / 1024
        print(f"Log size after rotation: {size_kb:.2f} KB")


def test_clear_and_reset():
    print("\n=== Testing Clear and Reset ===")

    create_logger("clear_test1")
    create_logger("clear_test2")
    create_logger("clear_test3")

    info("clear_test1", "Message 1")
    info("clear_test2", "Message 2")
    info("clear_test3", "Message 3")

    print(f"Loggers before clear: {list_loggers()}")

    clear_log("clear_test1")
    log_path1 = get_log_file_path("clear_test1")
    print(f"clear_test1 exists after clear: {log_path1 and log_path1.exists()}")

    print("\nClearing all logs...")
    clear_all_logs()

    for key in ["clear_test1", "clear_test2", "clear_test3"]:
        log_path = get_log_file_path(key)
        if log_path:
            print(f"{key} exists: {log_path.exists()}")

    print("\nResetting everything...")
    reset_all()

    print(f"Loggers after reset: {list_loggers()}")


def test_context_manager():
    print("\n=== Testing Context Manager ===")

    from libs.logging_manager import LoggingManager

    with LoggingManager(logs_dir="logs") as manager:
        logger = manager.create_logger("context_test")
        logger.info("Message within context")

        print(f"Logger exists in context: {'context_test' in manager.list_loggers()}")

    print("Context manager closed")


def cleanup():
    print("\n=== Cleanup ===")
    reset_all()

    log_files = list(Path("logs").glob("*.log"))
    for log_file in log_files:
        if "test" in log_file.name.lower():
            log_file.unlink()
            print(f"Removed: {log_file.name}")


if __name__ == "__main__":
    print("Starting Logging Manager Tests")
    print("=" * 50)

    try:
        test_basic_logging()
        test_multiple_loggers()
        test_custom_formatter()
        test_log_levels()
        test_log_rotation()
        test_clear_and_reset()
        test_context_manager()
    finally:
        cleanup()

    print("\n" + "=" * 50)
    print("All tests completed!")