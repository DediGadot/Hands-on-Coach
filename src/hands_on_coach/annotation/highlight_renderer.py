"""
Highlight rendering utilities for video annotation.

This module provides functions to draw different highlight styles (bounding boxes,
masks, outlines) on video frames with color-coding and opacity control.

**Purpose**:
Provide reusable rendering functions for different annotation styles that can be
shared across multiple annotator implementations (OpenCV, SAM 2, etc.).

**Third-Party Documentation**:
- OpenCV: https://docs.opencv.org/4.9.0/
- NumPy: https://numpy.org/doc/stable/

**Sample Input**:
```python
import cv2
import numpy as np

# Create test frame
frame = np.zeros((480, 640, 3), dtype=np.uint8)

# Define region (normalized coordinates)
region = {"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.3]}

# Draw bounding box
highlighted = draw_bounding_box(
    frame, region, color=(0, 255, 0), opacity=0.7,
    thickness=3, width=640, height=480
)
```

**Expected Output**:
```python
# Returns frame with green bounding box overlay
# Box is centered at (320, 240) with size 128x144 pixels
# Drawn with 70% opacity and 3-pixel line thickness
```
"""

from typing import Tuple, Dict, Any
import cv2
import numpy as np
from loguru import logger


def denormalize_coords(
    coords: Tuple[float, float, float, float], width: int, height: int
) -> Tuple[int, int, int, int]:
    """
    Convert normalized coordinates (0-1) to pixel coordinates.

    Args:
        coords: Normalized coordinates as (x_center, y_center, width, height)
                where all values are in range 0-1
        width: Frame width in pixels
        height: Frame height in pixels

    Returns:
        Pixel coordinates as (x1, y1, x2, y2) where:
        - x1, y1: Top-left corner
        - x2, y2: Bottom-right corner

    Example:
        >>> coords = (0.5, 0.5, 0.2, 0.2)  # Center box, 20% of frame
        >>> denormalize_coords(coords, 640, 480)
        (256, 192, 384, 288)
    """
    x_center, y_center, box_width, box_height = coords

    # Convert normalized to pixel values
    x_center_px = x_center * width
    y_center_px = y_center * height
    box_width_px = box_width * width
    box_height_px = box_height * height

    # Calculate corner coordinates
    x1 = int(x_center_px - box_width_px / 2)
    y1 = int(y_center_px - box_height_px / 2)
    x2 = int(x_center_px + box_width_px / 2)
    y2 = int(y_center_px + box_height_px / 2)

    # Clamp to frame boundaries
    x1 = max(0, min(x1, width - 1))
    y1 = max(0, min(y1, height - 1))
    x2 = max(0, min(x2, width - 1))
    y2 = max(0, min(y2, height - 1))

    return x1, y1, x2, y2


def draw_bounding_box(
    frame: np.ndarray,
    region: Dict[str, Any],
    color: Tuple[int, int, int],
    opacity: float,
    thickness: int,
    width: int,
    height: int,
) -> np.ndarray:
    """
    Draw a bounding box on the frame.

    Args:
        frame: Input frame (BGR format)
        region: Region dictionary with "type" and "coords"
                coords are normalized (0-1): [x_center, y_center, width, height]
        color: BGR color tuple (e.g., (0, 255, 0) for green)
        opacity: Opacity value 0.0-1.0 (1.0 = fully opaque)
        thickness: Line thickness in pixels
        width: Frame width in pixels
        height: Frame height in pixels

    Returns:
        Frame with bounding box drawn (creates overlay for transparency)

    Example:
        >>> frame = np.zeros((480, 640, 3), dtype=np.uint8)
        >>> region = {"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.3]}
        >>> result = draw_bounding_box(frame, region, (0, 255, 0), 0.7, 3, 640, 480)
        >>> result.shape
        (480, 640, 3)
    """
    # Create output frame and overlay
    output = frame.copy()
    overlay = frame.copy()

    # Get pixel coordinates
    coords = region["coords"]
    x1, y1, x2, y2 = denormalize_coords(tuple(coords), width, height)

    # Draw rectangle on overlay
    cv2.rectangle(overlay, (x1, y1), (x2, y2), color, thickness)

    # Blend overlay with original frame into output
    cv2.addWeighted(overlay, opacity, frame, 1 - opacity, 0, output)

    return output


def draw_mask(
    frame: np.ndarray,
    region: Dict[str, Any],
    color: Tuple[int, int, int],
    opacity: float,
    width: int,
    height: int,
) -> np.ndarray:
    """
    Draw a filled mask (semi-transparent rectangle) on the frame.

    Args:
        frame: Input frame (BGR format)
        region: Region dictionary with "type" and "coords"
        color: BGR color tuple
        opacity: Opacity value 0.0-1.0
        width: Frame width in pixels
        height: Frame height in pixels

    Returns:
        Frame with filled mask overlay

    Example:
        >>> frame = np.zeros((480, 640, 3), dtype=np.uint8)
        >>> region = {"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.3]}
        >>> result = draw_mask(frame, region, (0, 255, 0), 0.5, 640, 480)
        >>> result.shape
        (480, 640, 3)
    """
    # Create output frame and overlay
    output = frame.copy()
    overlay = frame.copy()

    # Get pixel coordinates
    coords = region["coords"]
    x1, y1, x2, y2 = denormalize_coords(tuple(coords), width, height)

    # Draw filled rectangle on overlay
    cv2.rectangle(overlay, (x1, y1), (x2, y2), color, -1)  # -1 = filled

    # Blend overlay with original frame into output
    cv2.addWeighted(overlay, opacity, frame, 1 - opacity, 0, output)

    return output


def draw_outline(
    frame: np.ndarray,
    region: Dict[str, Any],
    color: Tuple[int, int, int],
    opacity: float,
    thickness: int,
    width: int,
    height: int,
) -> np.ndarray:
    """
    Draw a thick outline (hollow rectangle) on the frame.

    Similar to bounding_box but typically with thicker lines for emphasis.

    Args:
        frame: Input frame (BGR format)
        region: Region dictionary with "type" and "coords"
        color: BGR color tuple
        opacity: Opacity value 0.0-1.0
        thickness: Line thickness in pixels (typically 5-10 for outlines)
        width: Frame width in pixels
        height: Frame height in pixels

    Returns:
        Frame with outline drawn

    Example:
        >>> frame = np.zeros((480, 640, 3), dtype=np.uint8)
        >>> region = {"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.3]}
        >>> result = draw_outline(frame, region, (255, 0, 0), 0.8, 8, 640, 480)
        >>> result.shape
        (480, 640, 3)
    """
    # Create output frame and overlay
    output = frame.copy()
    overlay = frame.copy()

    # Get pixel coordinates
    coords = region["coords"]
    x1, y1, x2, y2 = denormalize_coords(tuple(coords), width, height)

    # Draw thick rectangle on overlay
    cv2.rectangle(overlay, (x1, y1), (x2, y2), color, thickness)

    # Blend overlay with original frame into output
    cv2.addWeighted(overlay, opacity, frame, 1 - opacity, 0, output)

    return output


def parse_hex_color(hex_color: str) -> Tuple[int, int, int]:
    """
    Convert hex color string to BGR tuple for OpenCV.

    Args:
        hex_color: Hex color string (e.g., "#FF0000" or "FF0000")

    Returns:
        BGR color tuple (e.g., (0, 0, 255) for red)

    Example:
        >>> parse_hex_color("#FF0000")  # Red
        (0, 0, 255)
        >>> parse_hex_color("#00FF00")  # Green
        (0, 255, 0)
    """
    # Remove '#' if present
    hex_color = hex_color.lstrip("#")

    # Convert to RGB
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)

    # Return as BGR (OpenCV format)
    return (b, g, r)


if __name__ == "__main__":
    """
    Validation function with real data.

    Tests:
    1. Coordinate denormalization
    2. Hex color parsing
    3. Bounding box drawing
    4. Mask drawing
    5. Outline drawing
    """
    import sys

    all_validation_failures = []
    total_tests = 0

    # Test 1: Coordinate denormalization
    total_tests += 1
    try:
        coords = (0.5, 0.5, 0.2, 0.2)  # Center box, 20% of frame
        x1, y1, x2, y2 = denormalize_coords(coords, 640, 480)

        # Expected: center at 320, 240 with size 128x96
        # So x1 = 320 - 64 = 256, y1 = 240 - 48 = 192
        # x2 = 320 + 64 = 384, y2 = 240 + 48 = 288
        expected = (256, 192, 384, 288)

        if (x1, y1, x2, y2) != expected:
            all_validation_failures.append(
                f"Coordinate denormalization: Expected {expected}, got ({x1}, {y1}, {x2}, {y2})"
            )
        else:
            logger.info("✓ Coordinate denormalization successful")
    except Exception as e:
        all_validation_failures.append(f"Coordinate denormalization: {e}")

    # Test 2: Coordinate denormalization with edge case (boundary clamping)
    total_tests += 1
    try:
        coords = (0.95, 0.95, 0.3, 0.3)  # Near corner, extends beyond frame
        x1, y1, x2, y2 = denormalize_coords(coords, 640, 480)

        # Should be clamped to frame boundaries
        if not (0 <= x1 < 640 and 0 <= y1 < 480 and 0 <= x2 < 640 and 0 <= y2 < 480):
            all_validation_failures.append(
                f"Coordinate clamping: Coordinates out of bounds: ({x1}, {y1}, {x2}, {y2})"
            )
        else:
            logger.info("✓ Coordinate clamping successful")
    except Exception as e:
        all_validation_failures.append(f"Coordinate clamping: {e}")

    # Test 3: Hex color parsing (red)
    total_tests += 1
    try:
        bgr = parse_hex_color("#FF0000")
        expected = (0, 0, 255)  # Red in BGR

        if bgr != expected:
            all_validation_failures.append(
                f"Hex color parsing (red): Expected {expected}, got {bgr}"
            )
        else:
            logger.info("✓ Hex color parsing (red) successful")
    except Exception as e:
        all_validation_failures.append(f"Hex color parsing (red): {e}")

    # Test 4: Hex color parsing (green, without #)
    total_tests += 1
    try:
        bgr = parse_hex_color("00FF00")
        expected = (0, 255, 0)  # Green in BGR

        if bgr != expected:
            all_validation_failures.append(
                f"Hex color parsing (green): Expected {expected}, got {bgr}"
            )
        else:
            logger.info("✓ Hex color parsing (green) successful")
    except Exception as e:
        all_validation_failures.append(f"Hex color parsing (green): {e}")

    # Test 5: Bounding box drawing
    total_tests += 1
    try:
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        region = {"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.3]}
        color = (0, 255, 0)  # Green

        result = draw_bounding_box(frame, region, color, 0.7, 3, 640, 480)

        if result.shape != (480, 640, 3):
            all_validation_failures.append(
                f"Bounding box drawing: Unexpected shape {result.shape}"
            )
        elif result.dtype != np.uint8:
            all_validation_failures.append(
                f"Bounding box drawing: Unexpected dtype {result.dtype}"
            )
        # Check if any pixels were modified (box was drawn)
        elif np.array_equal(result, frame):
            all_validation_failures.append(
                "Bounding box drawing: Frame unchanged, no box drawn"
            )
        else:
            logger.info("✓ Bounding box drawing successful")
    except Exception as e:
        all_validation_failures.append(f"Bounding box drawing: {e}")

    # Test 6: Mask drawing
    total_tests += 1
    try:
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        region = {"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.3]}
        color = (255, 0, 0)  # Blue

        result = draw_mask(frame, region, color, 0.5, 640, 480)

        if result.shape != (480, 640, 3):
            all_validation_failures.append(
                f"Mask drawing: Unexpected shape {result.shape}"
            )
        elif np.array_equal(result, frame):
            all_validation_failures.append(
                "Mask drawing: Frame unchanged, no mask drawn"
            )
        else:
            logger.info("✓ Mask drawing successful")
    except Exception as e:
        all_validation_failures.append(f"Mask drawing: {e}")

    # Test 7: Outline drawing
    total_tests += 1
    try:
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        region = {"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.3]}
        color = (0, 0, 255)  # Red

        result = draw_outline(frame, region, color, 0.8, 8, 640, 480)

        if result.shape != (480, 640, 3):
            all_validation_failures.append(
                f"Outline drawing: Unexpected shape {result.shape}"
            )
        elif np.array_equal(result, frame):
            all_validation_failures.append(
                "Outline drawing: Frame unchanged, no outline drawn"
            )
        else:
            logger.info("✓ Outline drawing successful")
    except Exception as e:
        all_validation_failures.append(f"Outline drawing: {e}")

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
        print("Highlight renderer utilities are validated and ready for use")
        sys.exit(0)
