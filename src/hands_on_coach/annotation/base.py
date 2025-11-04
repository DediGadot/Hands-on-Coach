"""
Abstract base class for video annotation systems.

This module defines the interface that all video annotators must implement.
Video annotators process instructional videos and add color-coded highlights
synchronized to step-by-step instructions.

**Purpose**:
Provide a uniform interface for different annotation methods (OpenCV, SAM 2,
Roboflow) to add visual highlights and text overlays to instructional videos.

**Third-Party Documentation**:
- Abstract Base Classes: https://docs.python.org/3/library/abc.html

**Sample Input**:
```python
config = {
    "method": "opencv",
    "highlight_style": "bounding_box",
    "colors": {
        "step_1": "#FF0000",
        "step_2": "#00FF00"
    },
    "text_overlay": True,
    "text_position": "bottom",
    "opacity": 0.7,
    "output_path": "output/annotated_video.mp4"
}
video_path = Path("generated_video.mp4")
instructions_path = Path("instructions.json")
```

**Expected Output**:
```python
# Returns path to annotated video file
Path("output/annotated_video.mp4")

# The annotated video contains:
# - Color-coded bounding boxes/masks/outlines highlighting regions of interest
# - Text overlays showing instruction text
# - Synchronized to instruction timestamps
```
"""

from abc import ABC, abstractmethod
from typing import Dict, Any
from pathlib import Path


class VideoAnnotator(ABC):
    """
    Abstract base class for video annotation providers.

    All video annotators must inherit from this class and implement
    the required abstract methods.

    Attributes:
        config (Dict[str, Any]): Provider-specific configuration including:
            - method: Annotation method name
            - highlight_style: "bounding_box", "mask", or "outline"
            - colors: Color mapping for different steps
            - text_overlay: Whether to add text overlays
            - opacity: Highlight opacity (0.0-1.0)
            - output_path: Path to save annotated video
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize video annotator.

        Args:
            config: Provider-specific configuration dictionary
        """
        self.config = config

    @abstractmethod
    def annotate(
        self, video_path: Path, instructions_path: Path, **kwargs
    ) -> Path:
        """
        Annotate video with color-coded highlights and instructions.

        This method processes the video frame-by-frame, adding visual highlights
        and text overlays based on the instruction timestamps and regions.

        Args:
            video_path: Path to input video file
            instructions_path: Path to instructions JSON file containing:
                [
                    {
                        "timestamp": float,  # Time in seconds
                        "instruction": str,  # Instruction text
                        "objects": List[str],  # Objects involved
                        "regions": [  # Regions to highlight
                            {
                                "type": "bounding_box",
                                "coords": [x, y, w, h]  # Normalized 0-1
                            }
                        ]
                    },
                    ...
                ]
            **kwargs: Provider-specific parameters

        Returns:
            Path to annotated video file

        Raises:
            ValueError: If video or instructions file doesn't exist
            RuntimeError: If annotation processing fails

        Example:
            >>> annotator = OpenCVAnnotator(config)
            >>> output = annotator.annotate(
            ...     Path("video.mp4"),
            ...     Path("instructions.json")
            ... )
            >>> print(output)
            Path("output/annotated_video.mp4")
        """
        pass


if __name__ == "__main__":
    """
    Validation function for VideoAnnotator abstract base class.

    Tests:
    1. Verify abstract class cannot be instantiated
    2. Verify subclass must implement abstract methods
    3. Verify base class structure is correct
    """
    import sys

    all_validation_failures = []
    total_tests = 0

    # Test 1: Abstract class cannot be instantiated
    total_tests += 1
    try:
        annotator = VideoAnnotator({"method": "test"})
        all_validation_failures.append(
            "Abstract instantiation: VideoAnnotator should not be instantiable directly"
        )
    except TypeError as e:
        # Expected - abstract class cannot be instantiated
        if "abstract" in str(e).lower():
            pass  # Test passes
        else:
            all_validation_failures.append(
                f"Abstract instantiation: Got TypeError but not for abstract methods: {e}"
            )
    except Exception as e:
        all_validation_failures.append(
            f"Abstract instantiation: Unexpected error: {e}"
        )

    # Test 2: Subclass without implementation should fail
    total_tests += 1
    try:
        class IncompleteAnnotator(VideoAnnotator):
            """Incomplete subclass missing abstract method implementations."""
            pass

        incomplete = IncompleteAnnotator({"method": "test"})
        all_validation_failures.append(
            "Incomplete subclass: Should not be instantiable without implementing abstract methods"
        )
    except TypeError as e:
        # Expected - abstract methods not implemented
        if "abstract" in str(e).lower():
            pass  # Test passes
        else:
            all_validation_failures.append(
                f"Incomplete subclass: Got TypeError but not for abstract methods: {e}"
            )
    except Exception as e:
        all_validation_failures.append(
            f"Incomplete subclass: Unexpected error: {e}"
        )

    # Test 3: Complete subclass should instantiate successfully
    total_tests += 1
    try:
        class CompleteAnnotator(VideoAnnotator):
            """Complete subclass with all abstract methods implemented."""

            def annotate(
                self, video_path: Path, instructions_path: Path, **kwargs
            ) -> Path:
                return Path("output.mp4")

        complete = CompleteAnnotator({"method": "test"})

        # Verify instance attributes
        if not hasattr(complete, "config"):
            all_validation_failures.append(
                "Complete subclass: Missing 'config' attribute"
            )

        # Verify annotate method works
        result = complete.annotate(Path("test.mp4"), Path("instructions.json"))
        expected_result = Path("output.mp4")
        if result != expected_result:
            all_validation_failures.append(
                f"Complete subclass: annotate() returned {result}, expected {expected_result}"
            )
    except Exception as e:
        all_validation_failures.append(
            f"Complete subclass: Failed to instantiate or use: {e}"
        )

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("VideoAnnotator abstract base class is properly defined")
        sys.exit(0)
