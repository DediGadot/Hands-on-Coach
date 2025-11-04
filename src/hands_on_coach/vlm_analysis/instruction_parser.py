"""
Instruction parser and normalizer for VLM outputs.

This module provides utilities to parse and normalize instruction outputs
from different VLM providers (Gemini, Claude, Twelve Labs) into a consistent
format for downstream video annotation.

**Purpose**:
Parse VLM responses that may have different formats or coordinate systems
and normalize them into a standardized structure for video annotation.

**Third-Party Documentation**:
- JSON parsing: https://docs.python.org/3/library/json.html
- Regular expressions: https://docs.python.org/3/library/re.html

**Sample Input**:
```python
# Gemini response with markdown wrapping
gemini_response = '''```json
[{"timestamp": 0.0, "instruction": "Step 1", "objects": ["obj1"],
  "regions": [{"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.3]}]}]
```'''

# Claude response with absolute coordinates
claude_response = '''[{"timestamp": 0.0, "instruction": "Step 1",
  "regions": [{"type": "bbox", "x": 320, "y": 240, "w": 128, "h": 192}]}]'''
```

**Expected Output**:
```python
[
    {
        "timestamp": 0.0,
        "instruction": "Step 1",
        "objects": ["obj1"],
        "regions": [
            {"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.3]}
        ]
    }
]
```

All coordinates normalized to 0-1 range: [x_center, y_center, width, height]
"""

import json
import re
from typing import Dict, Any, List, Optional, Tuple
from loguru import logger


def parse_gemini_response(response_text: str) -> List[Dict[str, Any]]:
    """
    Parse Gemini VLM response text into structured instructions.

    Handles:
    - Markdown code block wrapping (```json ... ```)
    - Plain JSON arrays
    - Extracts JSON from surrounding text

    Args:
        response_text: Raw response text from Gemini API

    Returns:
        List of instruction dictionaries

    Raises:
        json.JSONDecodeError: If JSON parsing fails
        ValueError: If response doesn't contain valid JSON array

    Example:
        >>> response = '```json\\n[{"timestamp": 0.0, "instruction": "test"}]\\n```'
        >>> instructions = parse_gemini_response(response)
        >>> instructions[0]["instruction"]
        'test'
    """
    text = response_text.strip()

    # Remove markdown code blocks
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]

    if text.endswith("```"):
        text = text[:-3]

    text = text.strip()

    # Try to find JSON array if embedded in other text
    if not text.startswith("["):
        # Look for JSON array pattern
        match = re.search(r"\[.*\]", text, re.DOTALL)
        if match:
            text = match.group(0)
        else:
            raise ValueError("No JSON array found in response")

    instructions = json.loads(text)

    if not isinstance(instructions, list):
        raise ValueError("Response must be a JSON array")

    return instructions


def parse_claude_response(response_text: str) -> List[Dict[str, Any]]:
    """
    Parse Claude VLM response text into structured instructions.

    Claude may return different coordinate formats or field names.
    This function normalizes them to the standard format.

    Args:
        response_text: Raw response text from Claude API

    Returns:
        List of instruction dictionaries with normalized format

    Raises:
        json.JSONDecodeError: If JSON parsing fails

    Example:
        >>> response = '[{"timestamp": 0.0, "text": "Step 1"}]'
        >>> instructions = parse_claude_response(response)
        >>> instructions[0]["instruction"]
        'Step 1'
    """
    # Parse as JSON (Claude typically returns clean JSON)
    text = response_text.strip()

    # Remove code blocks if present
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]

    if text.endswith("```"):
        text = text[:-3]

    text = text.strip()

    instructions = json.loads(text)

    if not isinstance(instructions, list):
        raise ValueError("Response must be a JSON array")

    # Normalize field names (Claude may use "text" instead of "instruction")
    for instruction in instructions:
        if "text" in instruction and "instruction" not in instruction:
            instruction["instruction"] = instruction.pop("text")

    return instructions


def normalize_coordinates(
    coords: List[float], format: str, video_width: int, video_height: int
) -> List[float]:
    """
    Normalize coordinates to standard format: [x_center, y_center, width, height].

    Supports multiple input formats:
    - "normalized": [x_center, y_center, width, height] in 0-1 range (no change)
    - "absolute_center": [x_center, y_center, width, height] in pixels
    - "absolute_corner": [x_left, y_top, width, height] in pixels
    - "xyxy": [x_left, y_top, x_right, y_bottom] in pixels

    Args:
        coords: Coordinate values in the specified format
        format: Input coordinate format
        video_width: Video width in pixels (for normalization)
        video_height: Video height in pixels (for normalization)

    Returns:
        Normalized coordinates as [x_center, y_center, width, height] in 0-1 range

    Example:
        >>> coords = [320, 240, 128, 96]  # Center format in pixels
        >>> normalized = normalize_coordinates(coords, "absolute_center", 640, 480)
        >>> normalized  # [0.5, 0.5, 0.2, 0.2]
    """
    if format == "normalized":
        # Already in correct format
        return coords

    elif format == "absolute_center":
        # Convert from pixel center coordinates to normalized
        x_center, y_center, width, height = coords
        return [
            x_center / video_width,
            y_center / video_height,
            width / video_width,
            height / video_height,
        ]

    elif format == "absolute_corner":
        # Convert from corner coordinates to center, then normalize
        x_left, y_top, width, height = coords
        x_center = x_left + width / 2
        y_center = y_top + height / 2
        return [
            x_center / video_width,
            y_center / video_height,
            width / video_width,
            height / video_height,
        ]

    elif format == "xyxy":
        # Convert from (x1, y1, x2, y2) to center + size, then normalize
        x1, y1, x2, y2 = coords
        width = x2 - x1
        height = y2 - y1
        x_center = x1 + width / 2
        y_center = y1 + height / 2
        return [
            x_center / video_width,
            y_center / video_height,
            width / video_width,
            height / video_height,
        ]

    else:
        raise ValueError(f"Unknown coordinate format: {format}")


def normalize_instructions(
    instructions: List[Dict[str, Any]],
    video_width: Optional[int] = None,
    video_height: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Normalize instruction list to standard format.

    Ensures all instructions have:
    - Required fields: timestamp, instruction
    - Optional fields: objects, regions
    - Normalized coordinates (0-1 range)
    - Consistent field names

    Args:
        instructions: List of instruction dictionaries (potentially varied formats)
        video_width: Video width in pixels (required if normalizing absolute coordinates)
        video_height: Video height in pixels (required if normalizing absolute coordinates)

    Returns:
        Normalized instruction list

    Raises:
        ValueError: If required fields are missing or coordinates can't be normalized
    """
    normalized = []

    for i, instruction in enumerate(instructions):
        # Validate required fields
        if "timestamp" not in instruction:
            raise ValueError(f"Instruction {i} missing required field 'timestamp'")
        if "instruction" not in instruction:
            raise ValueError(f"Instruction {i} missing required field 'instruction'")

        # Create normalized instruction
        norm_inst = {
            "timestamp": float(instruction["timestamp"]),
            "instruction": instruction["instruction"],
            "objects": instruction.get("objects", []),
            "regions": [],
        }

        # Normalize regions if present
        if "regions" in instruction:
            for region in instruction["regions"]:
                # Determine coordinate format
                if "coords" in region:
                    # Already in standard format
                    coords = region["coords"]
                    coord_format = "normalized"

                elif all(k in region for k in ["x", "y", "w", "h"]):
                    # Absolute corner format
                    coords = [region["x"], region["y"], region["w"], region["h"]]
                    coord_format = "absolute_corner"

                elif all(k in region for k in ["x1", "y1", "x2", "y2"]):
                    # XYXY format
                    coords = [region["x1"], region["y1"], region["x2"], region["y2"]]
                    coord_format = "xyxy"

                else:
                    logger.warning(f"Unknown region format in instruction {i}: {region}")
                    continue

                # Normalize coordinates if needed
                if coord_format != "normalized":
                    if video_width is None or video_height is None:
                        raise ValueError(
                            "video_width and video_height required for coordinate normalization"
                        )
                    coords = normalize_coordinates(
                        coords, coord_format, video_width, video_height
                    )

                # Add normalized region
                norm_inst["regions"].append(
                    {"type": region.get("type", "bounding_box"), "coords": coords}
                )

        normalized.append(norm_inst)

    return normalized


def validate_instruction_format(instruction: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """
    Validate that an instruction has the correct format.

    Checks:
    - Required fields present (timestamp, instruction)
    - Timestamp is a number
    - Instruction is a string
    - Objects is a list (if present)
    - Regions is a list with valid structure (if present)
    - Coordinates are in 0-1 range

    Args:
        instruction: Instruction dictionary to validate

    Returns:
        Tuple of (is_valid, error_message)
        - is_valid: True if instruction is valid
        - error_message: None if valid, description of error otherwise

    Example:
        >>> instruction = {"timestamp": 0.0, "instruction": "Test"}
        >>> is_valid, error = validate_instruction_format(instruction)
        >>> is_valid
        True
    """
    # Check required fields
    if "timestamp" not in instruction:
        return False, "Missing required field 'timestamp'"

    if "instruction" not in instruction:
        return False, "Missing required field 'instruction'"

    # Validate timestamp
    if not isinstance(instruction["timestamp"], (int, float)):
        return False, "timestamp must be a number"

    if instruction["timestamp"] < 0:
        return False, "timestamp must be non-negative"

    # Validate instruction text
    if not isinstance(instruction["instruction"], str):
        return False, "instruction must be a string"

    if not instruction["instruction"].strip():
        return False, "instruction text cannot be empty"

    # Validate objects (if present)
    if "objects" in instruction:
        if not isinstance(instruction["objects"], list):
            return False, "objects must be a list"

    # Validate regions (if present)
    if "regions" in instruction:
        if not isinstance(instruction["regions"], list):
            return False, "regions must be a list"

        for region in instruction["regions"]:
            if "type" not in region:
                return False, "region missing 'type' field"

            if "coords" not in region:
                return False, "region missing 'coords' field"

            if not isinstance(region["coords"], list) or len(region["coords"]) != 4:
                return False, "region coords must be list of 4 numbers"

            # Check coordinates are in 0-1 range (normalized)
            for coord in region["coords"]:
                if not isinstance(coord, (int, float)):
                    return False, "coordinate must be a number"
                if not (0 <= coord <= 1):
                    return False, f"coordinate {coord} out of 0-1 range"

    return True, None


if __name__ == "__main__":
    """
    Validation function with real data.

    Tests:
    1. Gemini response parsing (markdown wrapped)
    2. Gemini response parsing (plain JSON)
    3. Claude response parsing with field normalization
    4. Coordinate normalization (various formats)
    5. Instruction normalization
    6. Instruction format validation
    """
    import sys

    all_validation_failures = []
    total_tests = 0

    # Test 1: Parse Gemini response (markdown wrapped)
    total_tests += 1
    try:
        gemini_md = """```json
[
  {
    "timestamp": 0.0,
    "instruction": "Position hands on bicycle chain",
    "objects": ["hands", "chain"],
    "regions": [{"type": "bounding_box", "coords": [0.4, 0.5, 0.2, 0.3]}]
  }
]
```"""
        parsed = parse_gemini_response(gemini_md)

        if len(parsed) != 1:
            all_validation_failures.append(
                f"Gemini parsing (markdown): Expected 1 instruction, got {len(parsed)}"
            )
        elif parsed[0]["instruction"] != "Position hands on bicycle chain":
            all_validation_failures.append(
                f"Gemini parsing (markdown): Unexpected instruction text"
            )
        else:
            logger.info("✓ Gemini response parsing (markdown) successful")
    except Exception as e:
        all_validation_failures.append(f"Gemini parsing (markdown): {e}")

    # Test 2: Parse Gemini response (plain JSON)
    total_tests += 1
    try:
        gemini_plain = '[{"timestamp": 1.0, "instruction": "Pull chain outward"}]'
        parsed = parse_gemini_response(gemini_plain)

        if len(parsed) != 1:
            all_validation_failures.append(
                f"Gemini parsing (plain): Expected 1 instruction, got {len(parsed)}"
            )
        elif parsed[0]["timestamp"] != 1.0:
            all_validation_failures.append(
                f"Gemini parsing (plain): Expected timestamp 1.0, got {parsed[0]['timestamp']}"
            )
        else:
            logger.info("✓ Gemini response parsing (plain) successful")
    except Exception as e:
        all_validation_failures.append(f"Gemini parsing (plain): {e}")

    # Test 3: Parse Claude response with field normalization
    total_tests += 1
    try:
        claude_response = '[{"timestamp": 0.0, "text": "Test instruction"}]'
        parsed = parse_claude_response(claude_response)

        if "instruction" not in parsed[0]:
            all_validation_failures.append(
                "Claude parsing: 'text' field not normalized to 'instruction'"
            )
        elif parsed[0]["instruction"] != "Test instruction":
            all_validation_failures.append(
                f"Claude parsing: Unexpected instruction value"
            )
        else:
            logger.info("✓ Claude response parsing successful")
    except Exception as e:
        all_validation_failures.append(f"Claude parsing: {e}")

    # Test 4: Coordinate normalization (absolute_center)
    total_tests += 1
    try:
        coords = [320, 240, 128, 96]  # Center at (320, 240), size 128x96
        normalized = normalize_coordinates(coords, "absolute_center", 640, 480)
        expected = [0.5, 0.5, 0.2, 0.2]

        if not all(abs(n - e) < 0.01 for n, e in zip(normalized, expected)):
            all_validation_failures.append(
                f"Coordinate normalization (center): Expected {expected}, got {normalized}"
            )
        else:
            logger.info("✓ Coordinate normalization (absolute_center) successful")
    except Exception as e:
        all_validation_failures.append(f"Coordinate normalization (center): {e}")

    # Test 5: Coordinate normalization (xyxy)
    total_tests += 1
    try:
        coords = [256, 192, 384, 288]  # x1=256, y1=192, x2=384, y2=288
        normalized = normalize_coordinates(coords, "xyxy", 640, 480)
        # Center: (320, 240), size: 128x96
        expected = [0.5, 0.5, 0.2, 0.2]

        if not all(abs(n - e) < 0.01 for n, e in zip(normalized, expected)):
            all_validation_failures.append(
                f"Coordinate normalization (xyxy): Expected {expected}, got {normalized}"
            )
        else:
            logger.info("✓ Coordinate normalization (xyxy) successful")
    except Exception as e:
        all_validation_failures.append(f"Coordinate normalization (xyxy): {e}")

    # Test 6: Instruction normalization
    total_tests += 1
    try:
        instructions = [
            {
                "timestamp": 0.0,
                "instruction": "Test",
                "regions": [{"type": "bbox", "x": 256, "y": 192, "w": 128, "h": 96}],
            }
        ]
        normalized = normalize_instructions(instructions, 640, 480)

        if len(normalized) != 1:
            all_validation_failures.append(
                f"Instruction normalization: Expected 1, got {len(normalized)}"
            )
        elif len(normalized[0]["regions"]) != 1:
            all_validation_failures.append(
                f"Instruction normalization: Expected 1 region, got {len(normalized[0]['regions'])}"
            )
        elif "coords" not in normalized[0]["regions"][0]:
            all_validation_failures.append(
                "Instruction normalization: Missing 'coords' in normalized region"
            )
        else:
            logger.info("✓ Instruction normalization successful")
    except Exception as e:
        all_validation_failures.append(f"Instruction normalization: {e}")

    # Test 7: Validate valid instruction
    total_tests += 1
    try:
        valid_inst = {
            "timestamp": 0.0,
            "instruction": "Test instruction",
            "objects": ["obj1"],
            "regions": [{"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.2]}],
        }
        is_valid, error = validate_instruction_format(valid_inst)

        if not is_valid:
            all_validation_failures.append(
                f"Instruction validation (valid): Expected valid, got error: {error}"
            )
        else:
            logger.info("✓ Instruction validation (valid) successful")
    except Exception as e:
        all_validation_failures.append(f"Instruction validation (valid): {e}")

    # Test 8: Validate invalid instruction (missing timestamp)
    total_tests += 1
    try:
        invalid_inst = {"instruction": "Missing timestamp"}
        is_valid, error = validate_instruction_format(invalid_inst)

        if is_valid:
            all_validation_failures.append(
                "Instruction validation (invalid): Should have detected missing timestamp"
            )
        elif "timestamp" not in error:
            all_validation_failures.append(
                f"Instruction validation (invalid): Wrong error message: {error}"
            )
        else:
            logger.info("✓ Instruction validation (invalid) correctly detected")
    except Exception as e:
        all_validation_failures.append(f"Instruction validation (invalid): {e}")

    # Test 9: Validate instruction with out-of-range coordinates
    total_tests += 1
    try:
        invalid_coords = {
            "timestamp": 0.0,
            "instruction": "Test",
            "regions": [{"type": "bbox", "coords": [0.5, 1.5, 0.2, 0.2]}],  # y > 1
        }
        is_valid, error = validate_instruction_format(invalid_coords)

        if is_valid:
            all_validation_failures.append(
                "Instruction validation (coords): Should have detected out-of-range coordinate"
            )
        elif "range" not in error:
            all_validation_failures.append(
                f"Instruction validation (coords): Wrong error message: {error}"
            )
        else:
            logger.info("✓ Instruction validation (invalid coords) correctly detected")
    except Exception as e:
        all_validation_failures.append(f"Instruction validation (coords): {e}")

    # Final validation result
    if all_validation_failures:
        print(
            f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:"
        )
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("Instruction parser is validated and ready for use")
        sys.exit(0)
