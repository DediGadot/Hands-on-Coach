"""
Logging Infrastructure for Hands-On Coach AR Visualization Pipeline

This module provides a centralized logging configuration using Loguru for the entire pipeline.
It handles console and file output with automatic rotation, colorized output, and structured formats.

Documentation:
- Loguru: https://github.com/delgan/loguru

Sample Usage:
    from hands_on_coach.utils.log_config import setup_logger

    logger = setup_logger(log_level="INFO", log_file="logs/pipeline.log")
    logger.info("Pipeline started")
    logger.debug("Detailed debugging information")
    logger.error("An error occurred")

Expected Output:
    - Console: Colorized log messages with timestamp, level, and message
    - File: Structured logs with automatic rotation at 10 MB
    - Both outputs synchronized for debugging
"""

import sys
from pathlib import Path
from typing import Optional
from loguru import logger


def setup_logger(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    rotation: str = "10 MB",
    retention: str = "1 week",
    enable_console: bool = True,
) -> logger:
    """
    Configure and return a Loguru logger instance.

    This function removes the default handler and adds custom handlers for:
    - Console output (optional, with colors)
    - File output (optional, with rotation and retention)

    Args:
        log_level: Minimum logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Path to log file (creates parent dirs if needed). None disables file logging.
        rotation: When to rotate log files (e.g., "10 MB", "1 week", "12:00")
        retention: How long to keep old logs (e.g., "1 week", "10 days")
        enable_console: Whether to enable console logging

    Returns:
        Configured logger instance

    Example:
        >>> logger = setup_logger(log_level="DEBUG", log_file="app.log")
        >>> logger.info("Application started")
        >>> logger.debug("Detailed information")
    """
    # Remove default handler to avoid duplicates
    logger.remove()

    # Add console handler if enabled
    if enable_console:
        logger.add(
            sys.stderr,
            level=log_level,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
            colorize=True,
        )

    # Add file handler if log_file specified
    if log_file:
        log_path = Path(log_file)
        # Create parent directories if they don't exist
        log_path.parent.mkdir(parents=True, exist_ok=True)

        logger.add(
            log_file,
            level=log_level,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            rotation=rotation,
            retention=retention,
            compression="zip",  # Compress old logs to save space
        )

    return logger


if __name__ == "__main__":
    """Validation function with real data."""
    import sys
    import tempfile
    import time

    all_validation_failures = []
    total_tests = 0

    # Test 1: Logger initialization with console only
    total_tests += 1
    try:
        test_logger = setup_logger(log_level="INFO", log_file=None, enable_console=True)
        test_logger.info("Test message to console")
        # Verify logger has at least one handler
        if len(test_logger._core.handlers) == 0:
            all_validation_failures.append("Logger init: No handlers configured")
    except Exception as e:
        all_validation_failures.append(f"Logger init: {e}")

    # Test 2: Logger initialization with file output
    total_tests += 1
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            test_log_file = Path(tmpdir) / "test.log"
            test_logger = setup_logger(
                log_level="DEBUG",
                log_file=str(test_log_file),
                enable_console=False
            )
            test_logger.debug("Debug message")
            test_logger.info("Info message")
            test_logger.warning("Warning message")

            # Small delay to ensure file is written
            time.sleep(0.1)

            # Verify file was created
            if not test_log_file.exists():
                all_validation_failures.append("File logging: Log file not created")
            else:
                # Verify content was written
                content = test_log_file.read_text()
                if "Debug message" not in content or "Info message" not in content:
                    all_validation_failures.append(f"File logging: Expected content not in file. Got: {content[:100]}")
    except Exception as e:
        all_validation_failures.append(f"File logging: {e}")

    # Test 3: Verify log directory creation
    total_tests += 1
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            nested_log_file = Path(tmpdir) / "logs" / "nested" / "test.log"
            test_logger = setup_logger(
                log_level="INFO",
                log_file=str(nested_log_file),
                enable_console=False
            )
            test_logger.info("Nested directory test")
            time.sleep(0.1)

            if not nested_log_file.exists():
                all_validation_failures.append("Directory creation: Nested directories not created")
            if not nested_log_file.parent.exists():
                all_validation_failures.append("Directory creation: Parent directories not created")
    except Exception as e:
        all_validation_failures.append(f"Directory creation: {e}")

    # Test 4: Verify log levels work correctly
    total_tests += 1
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            test_log_file = Path(tmpdir) / "level_test.log"
            # Set to WARNING level
            test_logger = setup_logger(
                log_level="WARNING",
                log_file=str(test_log_file),
                enable_console=False
            )
            test_logger.debug("Debug - should not appear")
            test_logger.info("Info - should not appear")
            test_logger.warning("Warning - should appear")
            test_logger.error("Error - should appear")

            time.sleep(0.1)
            content = test_log_file.read_text()

            if "Debug - should not appear" in content:
                all_validation_failures.append("Log level: DEBUG message appeared when level was WARNING")
            if "Info - should not appear" in content:
                all_validation_failures.append("Log level: INFO message appeared when level was WARNING")
            if "Warning - should appear" not in content:
                all_validation_failures.append("Log level: WARNING message did not appear")
            if "Error - should appear" not in content:
                all_validation_failures.append("Log level: ERROR message did not appear")
    except Exception as e:
        all_validation_failures.append(f"Log level: {e}")

    # Test 5: Verify both console and file logging can work together
    total_tests += 1
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            test_log_file = Path(tmpdir) / "combined.log"
            test_logger = setup_logger(
                log_level="INFO",
                log_file=str(test_log_file),
                enable_console=True
            )
            test_logger.info("Combined test message")
            time.sleep(0.1)

            # Check file has content
            if not test_log_file.exists():
                all_validation_failures.append("Combined logging: File not created")
            else:
                content = test_log_file.read_text()
                if "Combined test message" not in content:
                    all_validation_failures.append("Combined logging: Message not in file")

            # Verify we have 2 handlers (console + file)
            if len(test_logger._core.handlers) != 2:
                all_validation_failures.append(f"Combined logging: Expected 2 handlers, got {len(test_logger._core.handlers)}")
    except Exception as e:
        all_validation_failures.append(f"Combined logging: {e}")

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("Logging infrastructure is validated and ready for use")
        sys.exit(0)
