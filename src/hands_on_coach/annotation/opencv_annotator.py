"""
OpenCV + MoviePy video annotator for adding color-coded highlights.

This module implements video annotation using OpenCV for frame processing
and MoviePy for text overlays, providing a cost-effective annotation solution.

**Purpose**:
Annotate instructional videos with color-coded bounding boxes/masks/outlines
synchronized to step-by-step instructions, plus text overlays.

**Third-Party Documentation**:
- OpenCV: https://docs.opencv.org/4.9.0/
- MoviePy: https://github.com/Zulko/moviepy

**Sample Input**:
```python
config = {
    "method": "opencv",
    "highlight_style": "bounding_box",
    "colors": {"step_1": "#FF0000", "step_2": "#00FF00"},
    "text_overlay": True,
    "text_position": "bottom",
    "text_size": 24,
    "opacity": 0.7,
    "output_path": "output/annotated_video.mp4",
    "opencv": {
        "line_thickness": 3,
        "font": "FONT_HERSHEY_SIMPLEX"
    }
}
video_path = Path("generated_video.mp4")
instructions_path = Path("instructions.json")
annotator = OpenCVAnnotator(config)
```

**Expected Output**:
```python
# Returns Path to annotated video with:
# - Color-coded highlights at correct timestamps
# - Text overlays showing instructions
# - Synchronized to instruction timing
Path("output/annotated_video.mp4")
```
"""

from typing import Dict, Any, List, Tuple, Optional
from pathlib import Path
import json
import cv2
import numpy as np
from loguru import logger
from moviepy import VideoFileClip, TextClip, CompositeVideoClip

from .base import VideoAnnotator
from .highlight_renderer import (
    draw_bounding_box,
    draw_mask,
    draw_outline,
    parse_hex_color,
)


class OpenCVAnnotator(VideoAnnotator):
    """
    OpenCV + MoviePy video annotator.

    Features:
    - Frame-by-frame processing with OpenCV
    - Multiple highlight styles (bounding_box, mask, outline)
    - Color-coded regions per instruction step
    - Text overlays via MoviePy
    - Cost-effective (free, open-source)

    Attributes:
        config (Dict[str, Any]): Annotator configuration
        colors (Dict[str, Tuple[int, int, int]]): BGR color mapping
        opacity (float): Highlight opacity (0.0-1.0)
        text_size (int): Font size for text overlays
        text_position (str): Text position ("top", "bottom", "center")
        highlight_style (str): Highlight style ("bounding_box", "mask", "outline")
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize OpenCV annotator.

        Args:
            config: Configuration dictionary with:
                - method: "opencv"
                - highlight_style: "bounding_box", "mask", or "outline"
                - colors: Color mapping (hex strings)
                - text_overlay: Whether to add text
                - text_position: "top", "bottom", or "center"
                - text_size: Font size for text
                - opacity: Highlight opacity (0.0-1.0)
                - output_path: Path to save annotated video
                - opencv: OpenCV-specific settings
        """
        super().__init__(config)
        self.colors = self._parse_colors(config.get("colors", {}))
        self.opacity = config.get("opacity", 0.7)
        self.text_size = config.get("text_size", 24)
        self.text_position = config.get("text_position", "bottom")
        self.highlight_style = config.get("highlight_style", "bounding_box")

    def _parse_colors(
        self, color_config: Dict[str, str]
    ) -> Dict[str, Tuple[int, int, int]]:
        """
        Convert hex colors to BGR tuples for OpenCV.

        Args:
            color_config: Dictionary mapping step keys to hex color strings

        Returns:
            Dictionary mapping step keys to BGR tuples

        Example:
            >>> colors = {"step_1": "#FF0000", "step_2": "#00FF00"}
            >>> parsed = annotator._parse_colors(colors)
            >>> parsed["step_1"]
            (0, 0, 255)
        """
        colors = {}
        for key, hex_color in color_config.items():
            colors[key] = parse_hex_color(hex_color)
        return colors

    def annotate(
        self, video_path: Path, instructions_path: Path, **kwargs
    ) -> Path:
        """
        Annotate video with color-coded highlights and instructions.

        Process:
        1. Load instructions from JSON
        2. Open video with OpenCV
        3. Process frame-by-frame:
           - Find relevant instruction for timestamp
           - Draw colored highlights on regions
        4. Save temporary video with highlights
        5. Add text overlays with MoviePy
        6. Return final annotated video path

        Args:
            video_path: Path to input video file
            instructions_path: Path to instructions JSON file
            **kwargs: Additional parameters

        Returns:
            Path to annotated video file

        Raises:
            ValueError: If video or instructions file doesn't exist
            RuntimeError: If video processing fails
        """
        if not video_path.exists():
            raise ValueError(f"Video file not found: {video_path}")

        if not instructions_path.exists():
            raise ValueError(f"Instructions file not found: {instructions_path}")

        logger.info(f"Annotating video: {video_path}")

        # Load instructions
        with open(instructions_path, "r") as f:
            instructions = json.load(f)

        logger.info(f"Loaded {len(instructions)} instructions")

        # Open video
        cap = cv2.VideoCapture(str(video_path))
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        logger.info(f"Video: {width}x{height} @ {fps}fps, {total_frames} frames")

        # Create temporary output video writer (for highlights only)
        output_path = self.config.get("output_path", "output/annotated_video.mp4")
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # Create temporary file for highlights
        temp_path = output_file.parent / f"{output_file.stem}_temp.mp4"

        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        out = cv2.VideoWriter(str(temp_path), fourcc, fps, (width, height))

        # Process frame by frame
        frame_idx = 0
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Get current timestamp
            timestamp = frame_idx / fps

            # Find relevant instruction for this timestamp
            instruction = self._get_instruction_at_timestamp(instructions, timestamp)

            if instruction:
                # Draw highlights
                frame = self._draw_highlights(
                    frame, instruction.get("regions", []), instruction, width, height
                )

            out.write(frame)
            frame_idx += 1

            if frame_idx % 100 == 0:
                logger.info(f"Processed {frame_idx}/{total_frames} frames")

        cap.release()
        out.release()

        logger.info(f"Frame processing complete: {temp_path}")

        # Add text overlays using MoviePy
        if self.config.get("text_overlay", True):
            logger.info("Adding text overlays...")
            final_path = self._add_text_overlays(temp_path, instructions, fps)

            # Clean up temporary file
            temp_path.unlink(missing_ok=True)
        else:
            final_path = temp_path

        logger.info(f"Annotation complete: {final_path}")
        return Path(final_path)

    def _get_instruction_at_timestamp(
        self, instructions: List[Dict[str, Any]], timestamp: float
    ) -> Optional[Dict[str, Any]]:
        """
        Find instruction for given timestamp.

        Finds the instruction with the closest timestamp <= current time.

        Args:
            instructions: List of instruction dictionaries
            timestamp: Current timestamp in seconds

        Returns:
            Relevant instruction dictionary or None

        Example:
            >>> instructions = [
            ...     {"timestamp": 0.0, "instruction": "Step 1"},
            ...     {"timestamp": 5.0, "instruction": "Step 2"}
            ... ]
            >>> inst = annotator._get_instruction_at_timestamp(instructions, 3.0)
            >>> inst["instruction"]
            'Step 1'
        """
        relevant = None
        for instruction in instructions:
            if instruction["timestamp"] <= timestamp:
                if not relevant or instruction["timestamp"] > relevant["timestamp"]:
                    relevant = instruction
            else:
                break

        return relevant

    def _draw_highlights(
        self,
        frame: np.ndarray,
        regions: List[Dict[str, Any]],
        instruction: Dict[str, Any],
        width: int,
        height: int,
    ) -> np.ndarray:
        """
        Draw colored highlights on frame.

        Args:
            frame: Input frame (BGR format)
            regions: List of region dictionaries to highlight
            instruction: Full instruction dictionary (for step number)
            width: Frame width in pixels
            height: Frame height in pixels

        Returns:
            Frame with highlights drawn
        """
        # Determine step number for color selection
        step = instruction.get("step", 1)
        step_key = f"step_{step}"
        color = self.colors.get(step_key, self.colors.get("default", (255, 255, 255)))

        # Get OpenCV-specific settings
        opencv_config = self.config.get("opencv", {})
        thickness = opencv_config.get("line_thickness", 3)

        # Draw each region
        for region in regions:
            if self.highlight_style == "bounding_box":
                frame = draw_bounding_box(
                    frame, region, color, self.opacity, thickness, width, height
                )
            elif self.highlight_style == "mask":
                frame = draw_mask(frame, region, color, self.opacity, width, height)
            elif self.highlight_style == "outline":
                # Outlines typically use thicker lines
                outline_thickness = opencv_config.get("line_thickness", 5)
                frame = draw_outline(
                    frame, region, color, self.opacity, outline_thickness, width, height
                )

        return frame

    def _add_text_overlays(
        self, video_path: Path, instructions: List[Dict[str, Any]], fps: float
    ) -> str:
        """
        Add instruction text overlays using MoviePy.

        Args:
            video_path: Path to video with highlights
            instructions: List of instruction dictionaries
            fps: Video frame rate

        Returns:
            Path to final annotated video (as string)
        """
        # Load video
        video = VideoFileClip(str(video_path))

        # Create text clips for each instruction
        text_clips = []
        for i, instruction in enumerate(instructions):
            start_time = instruction["timestamp"]

            # Determine end time (next instruction or end of video)
            if i < len(instructions) - 1:
                end_time = instructions[i + 1]["timestamp"]
            else:
                end_time = video.duration

            duration = end_time - start_time

            # Skip if duration is too short
            if duration < 0.1:
                continue

            # Create text clip
            try:
                txt_clip = TextClip(
                    text=instruction["instruction"],
                    font_size=self.text_size,
                    color="white",
                    bg_color="black",
                    size=(int(video.w * 0.8), None),
                    method="caption",
                )
                txt_clip = txt_clip.with_duration(duration).with_start(start_time)

                # Position text
                if self.text_position == "bottom":
                    txt_clip = txt_clip.with_position(("center", video.h - 100))
                elif self.text_position == "top":
                    txt_clip = txt_clip.with_position(("center", 50))
                elif self.text_position == "center":
                    txt_clip = txt_clip.with_position("center")

                text_clips.append(txt_clip)
            except Exception as e:
                logger.warning(f"Failed to create text clip for instruction {i}: {e}")
                continue

        # Composite video with text
        if text_clips:
            final = CompositeVideoClip([video] + text_clips)
        else:
            final = video

        # Write final video
        output_path = self.config.get("output_path", "output/annotated_video.mp4")
        final.write_videofile(str(output_path), codec="libx264", audio_codec="aac", fps=fps)

        # Cleanup
        video.close()

        return output_path


if __name__ == "__main__":
    """
    Validation function with real data.

    Tests:
    1. Color parsing (hex to BGR)
    2. Timestamp lookup for instructions
    3. Frame highlighting (with dummy frame)
    4. Full annotation (with test data if available)
    """
    import sys

    all_validation_failures = []
    total_tests = 0

    # Test 1: Color parsing
    total_tests += 1
    try:
        config = {
            "colors": {"step_1": "#FF0000", "step_2": "#00FF00"},
            "highlight_style": "bounding_box",
        }
        annotator = OpenCVAnnotator(config)
        colors = annotator._parse_colors(config["colors"])

        # Red in BGR: (0, 0, 255)
        if colors["step_1"] != (0, 0, 255):
            all_validation_failures.append(
                f"Color parsing: Expected (0, 0, 255), got {colors['step_1']}"
            )
        # Green in BGR: (0, 255, 0)
        elif colors["step_2"] != (0, 255, 0):
            all_validation_failures.append(
                f"Color parsing: Expected (0, 255, 0), got {colors['step_2']}"
            )
        else:
            logger.info("✓ Color parsing successful")
    except Exception as e:
        all_validation_failures.append(f"Color parsing: {e}")

    # Test 2: Instruction timestamp lookup
    total_tests += 1
    try:
        instructions = [
            {"timestamp": 0.0, "instruction": "Step 1"},
            {"timestamp": 5.0, "instruction": "Step 2"},
            {"timestamp": 10.0, "instruction": "Step 3"},
        ]
        instruction = annotator._get_instruction_at_timestamp(instructions, 7.5)

        if instruction is None:
            all_validation_failures.append(
                "Timestamp lookup: No instruction found for timestamp 7.5"
            )
        elif instruction["instruction"] != "Step 2":
            all_validation_failures.append(
                f"Timestamp lookup: Expected 'Step 2', got '{instruction['instruction']}'"
            )
        else:
            logger.info("✓ Timestamp lookup successful")
    except Exception as e:
        all_validation_failures.append(f"Timestamp lookup: {e}")

    # Test 3: Instruction lookup at exact boundary
    total_tests += 1
    try:
        instruction = annotator._get_instruction_at_timestamp(instructions, 5.0)

        if instruction is None:
            all_validation_failures.append(
                "Timestamp lookup (boundary): No instruction found"
            )
        elif instruction["instruction"] != "Step 2":
            all_validation_failures.append(
                f"Timestamp lookup (boundary): Expected 'Step 2', got '{instruction['instruction']}'"
            )
        else:
            logger.info("✓ Timestamp lookup (boundary) successful")
    except Exception as e:
        all_validation_failures.append(f"Timestamp lookup (boundary): {e}")

    # Test 4: Frame highlighting with bounding box
    total_tests += 1
    try:
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        regions = [{"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.2]}]
        instruction_data = {"step": 1, "instruction": "Test"}

        highlighted = annotator._draw_highlights(frame, regions, instruction_data, 640, 480)

        if highlighted.shape != (480, 640, 3):
            all_validation_failures.append(
                f"Frame highlighting: Unexpected shape {highlighted.shape}"
            )
        # Check if frame was actually modified (not all zeros)
        elif np.all(highlighted == 0):
            all_validation_failures.append(
                "Frame highlighting: Frame not modified, all zeros"
            )
        else:
            logger.info("✓ Frame highlighting (bounding_box) successful")
    except Exception as e:
        all_validation_failures.append(f"Frame highlighting: {e}")

    # Test 5: Frame highlighting with mask style
    total_tests += 1
    try:
        config_mask = {
            "colors": {"step_1": "#0000FF"},
            "highlight_style": "mask",
            "opacity": 0.5,
        }
        annotator_mask = OpenCVAnnotator(config_mask)

        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        regions = [{"type": "bounding_box", "coords": [0.5, 0.5, 0.3, 0.3]}]
        instruction_data = {"step": 1}

        highlighted = annotator_mask._draw_highlights(
            frame, regions, instruction_data, 640, 480
        )

        if highlighted.shape != (480, 640, 3):
            all_validation_failures.append(
                f"Frame highlighting (mask): Unexpected shape {highlighted.shape}"
            )
        elif np.all(highlighted == 0):
            all_validation_failures.append(
                "Frame highlighting (mask): Frame not modified"
            )
        else:
            logger.info("✓ Frame highlighting (mask) successful")
    except Exception as e:
        all_validation_failures.append(f"Frame highlighting (mask): {e}")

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
        print(
            "OpenCV annotator is validated (full annotation requires video file and instructions)"
        )
        sys.exit(0)
