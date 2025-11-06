"""
AR Annotator - Main entry point for AR-style video annotation.

Purpose: Integrate all AR components (detection, tracking, interpolation, rendering)
into a single high-level interface. Loads instructions from JSON and produces
annotated videos with professional AR overlays.

Third-Party Documentation:
- Pydantic: https://docs.pydantic.dev/
- OmegaConf: https://omegaconf.readthedocs.io/

Sample Input:
    video_path: Path("input.mp4")
    instructions_path: Path("instructions.json")
    config: ARAnnotationConfig with all settings

Expected Output:
    output_path: Path("output/ar_annotated.mp4")
    - Video with AR overlays
    - Hand skeletons
    - Motion trails
    - Drop-shadowed text instructions
"""

from pathlib import Path
from typing import Dict, Optional
import json
from loguru import logger

from hands_on_coach.annotation.single_pass_compositor import SinglePassCompositor
from hands_on_coach.annotation.ar_overlay_renderer import RenderConfig


class ARAnnotator:
    """Main AR-style video annotator.

    High-level interface that:
    1. Loads configuration and instructions
    2. Initializes all components
    3. Processes video with AR overlays
    4. Returns output path

    Example Usage:
        from hands_on_coach.config_models import ARAnnotationConfig

        config = ARAnnotationConfig(
            use_mediapipe_hands=True,
            use_yolo_detection=True,
            interpolation_method="spline"
        )

        annotator = ARAnnotator(config)
        output_path = annotator.annotate(
            video_path=Path("input.mp4"),
            instructions_path=Path("instructions.json"),
            output_path=Path("output.mp4")
        )
    """

    def __init__(self, config: Optional[Dict] = None):
        """Initialize AR annotator.

        Args:
            config: Configuration dictionary (ARAnnotationConfig validated)
                   If None, uses defaults
        """
        self.config = config or {}

        logger.info("Initializing AR Annotator")
        logger.info(f"  Hand tracking: {self.config.get('use_mediapipe_hands', True)}")
        logger.info(f"  Object detection: {self.config.get('use_yolo_detection', True)}")
        logger.info(f"  Interpolation: {self.config.get('interpolation_method', 'spline')}")
        logger.info(f"  Overlay style: {self.config.get('overlay_style', 'glowing_outline')}")

        # Create render config from settings
        render_config = self._create_render_config()

        # Initialize compositor
        self.compositor = SinglePassCompositor(
            use_hand_tracking=self.config.get('use_mediapipe_hands', True),
            use_object_detection=self.config.get('use_yolo_detection', True),
            use_byte_track=self.config.get('use_byte_track', True),
            use_interpolation=True,  # Always use interpolation for AR
            render_config=render_config
        )

        logger.success("AR Annotator initialized successfully")

    def _create_render_config(self) -> RenderConfig:
        """Create RenderConfig from ARAnnotationConfig settings.

        Returns:
            RenderConfig instance
        """
        # Parse hex colors to BGR tuples
        def hex_to_bgr(hex_color: str) -> tuple:
            """Convert hex color to BGR tuple."""
            hex_color = hex_color.lstrip('#')
            if len(hex_color) >= 6:
                r = int(hex_color[0:2], 16)
                g = int(hex_color[2:4], 16)
                b = int(hex_color[4:6], 16)
                return (b, g, r)  # OpenCV uses BGR
            return (255, 255, 255)  # Default white

        def hex_to_bgra(hex_color: str) -> tuple:
            """Convert hex color with alpha to BGRA tuple."""
            hex_color = hex_color.lstrip('#')
            if len(hex_color) >= 8:
                r = int(hex_color[0:2], 16)
                g = int(hex_color[2:4], 16)
                b = int(hex_color[4:6], 16)
                a = int(hex_color[6:8], 16)
                return (b, g, r, a)
            elif len(hex_color) >= 6:
                r = int(hex_color[0:2], 16)
                g = int(hex_color[2:4], 16)
                b = int(hex_color[4:6], 16)
                return (b, g, r, 170)  # Default alpha
            return (0, 0, 0, 170)

        return RenderConfig(
            overlay_style=self.config.get('overlay_style', 'glowing_outline'),
            animation_speed=self.config.get('animation_speed', 1.0),
            glow_intensity=self.config.get('glow_intensity', 0.7),
            feather_radius=self.config.get('feather_radius', 5),
            show_motion_trails=self.config.get('show_motion_trails', True),
            trail_length=self.config.get('trail_length', 30),
            hand_color=hex_to_bgr(self.config.get('hand_color', '#00BFFF')),
            tool_color=hex_to_bgr(self.config.get('tool_color', '#00FF7F')),
            part_color=hex_to_bgr(self.config.get('part_color', '#FF6347')),
            motion_trail_color=hex_to_bgr(self.config.get('motion_trail_color', '#FFD700')),
            text_font_size=self.config.get('text_font_size', 0.7),
            text_color=hex_to_bgr(self.config.get('text_color', '#FFFFFF')),
            text_bg_color=hex_to_bgra(self.config.get('text_bg_color', '#000000AA'))
        )

    def annotate(self,
                video_path: Path,
                instructions_path: Optional[Path] = None,
                output_path: Optional[Path] = None) -> Path:
        """Annotate video with AR overlays.

        Args:
            video_path: Path to input video
            instructions_path: Path to instructions JSON (optional)
            output_path: Path to output video (optional, auto-generated if None)

        Returns:
            Path to output video
        """
        logger.info("="*60)
        logger.info("AR Video Annotation")
        logger.info("="*60)
        logger.info(f"Input video: {video_path}")
        logger.info(f"Instructions: {instructions_path or 'None (no text overlays)'}")

        # Validate input
        if not video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")

        if instructions_path and not instructions_path.exists():
            raise FileNotFoundError(f"Instructions not found: {instructions_path}")

        # Determine output path
        if output_path is None:
            output_path = Path(self.config.get(
                'output_path',
                'output/ar_annotated_video.mp4'
            ))

        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        logger.info(f"Output video: {output_path}")

        # Load instructions
        instructions = self._load_instructions(instructions_path) if instructions_path else {}

        # Process video
        success = self.compositor.process_video(
            input_path=video_path,
            output_path=output_path,
            instructions=instructions
        )

        if not success:
            raise RuntimeError("Video processing failed")

        logger.success("="*60)
        logger.success(f"AR annotation complete: {output_path}")
        logger.success("="*60)

        return output_path

    def _load_instructions(self, instructions_path: Path) -> Dict[float, str]:
        """Load instructions from JSON file.

        Args:
            instructions_path: Path to instructions JSON

        Returns:
            Dict mapping timestamp (seconds) to instruction text
        """
        logger.info(f"Loading instructions from {instructions_path}")

        with open(instructions_path, 'r') as f:
            data = json.load(f)

        # Convert to timestamp -> text mapping
        instructions = {}

        if isinstance(data, list):
            # Array format: [{"timestamp": 0.0, "instruction": "..."}, ...]
            for item in data:
                timestamp = float(item.get('timestamp', 0.0))
                instruction = item.get('instruction', '')
                if instruction:
                    instructions[timestamp] = instruction

        elif isinstance(data, dict):
            # Dict format: {"0.0": "...", "5.0": "...", ...}
            for timestamp_str, instruction in data.items():
                try:
                    timestamp = float(timestamp_str)
                    if instruction:
                        instructions[timestamp] = instruction
                except ValueError:
                    logger.warning(f"Invalid timestamp: {timestamp_str}, skipping")

        logger.info(f"Loaded {len(instructions)} instructions")
        return instructions


if __name__ == "__main__":
    """Validation: Test AR annotator with synthetic data."""
    import sys
    import numpy as np
    import cv2

    logger.info("="*60)
    logger.info("AR Annotator Validation")
    logger.info("="*60)

    # Track all validation failures
    all_validation_failures = []
    total_tests = 0

    # Test 1: Initialize annotator with default config
    total_tests += 1
    logger.info(f"\nTest 1/{total_tests}: Initialize with defaults")

    try:
        annotator = ARAnnotator()
        logger.success("Test 1: Annotator initialized with defaults")
    except Exception as e:
        all_validation_failures.append(f"Test 1: Failed to initialize - {e}")
        logger.error("Test 1: Initialization failed")
        sys.exit(1)

    # Test 2: Initialize with custom config
    total_tests += 1
    logger.info(f"\nTest 2/{total_tests}: Initialize with custom config")

    try:
        custom_config = {
            'use_mediapipe_hands': True,
            'use_yolo_detection': False,  # Disable YOLO for speed
            'use_byte_track': False,
            'interpolation_method': 'kalman',
            'overlay_style': 'glowing_outline',
            'glow_intensity': 0.8,
            'hand_color': '#FF0000',  # Red
            'text_font_size': 1.0
        }
        annotator = ARAnnotator(custom_config)
        logger.success("Test 2: Annotator initialized with custom config")
    except Exception as e:
        all_validation_failures.append(f"Test 2: Custom config failed - {e}")

    # Test 3: Create test video and instructions
    total_tests += 1
    logger.info(f"\nTest 3/{total_tests}: Create test video and instructions")

    try:
        test_video_path = Path("/tmp/ar_annotator_test_video.mp4")
        test_instructions_path = Path("/tmp/ar_annotator_test_instructions.json")
        test_output_path = Path("/tmp/ar_annotator_test_output.mp4")

        # Create test video
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        writer = cv2.VideoWriter(str(test_video_path), fourcc, 25.0, (640, 480))
        for i in range(50):
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            frame[:] = (150, 150, 150)
            cv2.circle(frame, (200 + i*5, 240), 40, (255, 0, 0), -1)
            writer.write(frame)
        writer.release()

        # Create test instructions (array format)
        instructions = [
            {"timestamp": 0.0, "instruction": "First step: Position object"},
            {"timestamp": 1.0, "instruction": "Second step: Adjust position"}
        ]
        with open(test_instructions_path, 'w') as f:
            json.dump(instructions, f)

        logger.success("Test 3: Test files created")
    except Exception as e:
        all_validation_failures.append(f"Test 3: File creation failed - {e}")

    # Test 4: Annotate video without instructions
    total_tests += 1
    logger.info(f"\nTest 4/{total_tests}: Annotate video without instructions")

    try:
        output = annotator.annotate(
            video_path=test_video_path,
            instructions_path=None,
            output_path=Path("/tmp/ar_annotator_no_instructions.mp4")
        )
        if not output.exists():
            all_validation_failures.append("Test 4: Output video not created")
        else:
            logger.success("Test 4: Video annotated without instructions")
    except Exception as e:
        all_validation_failures.append(f"Test 4: Annotation failed - {e}")

    # Test 5: Annotate video with instructions
    total_tests += 1
    logger.info(f"\nTest 5/{total_tests}: Annotate video with instructions")

    try:
        output = annotator.annotate(
            video_path=test_video_path,
            instructions_path=test_instructions_path,
            output_path=test_output_path
        )
        if not output.exists():
            all_validation_failures.append("Test 5: Output video not created")
        else:
            # Verify output video
            cap = cv2.VideoCapture(str(output))
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.release()

            if frame_count != 50:
                all_validation_failures.append(
                    f"Test 5: Expected 50 frames, got {frame_count}"
                )
            else:
                logger.success("Test 5: Video annotated with instructions (50 frames)")
    except Exception as e:
        all_validation_failures.append(f"Test 5: Annotation with instructions failed - {e}")

    # Test 6: Load instructions (dict format)
    total_tests += 1
    logger.info(f"\nTest 6/{total_tests}: Load instructions dict format")

    try:
        test_dict_path = Path("/tmp/ar_annotator_dict_instructions.json")
        instructions_dict = {
            "0.0": "First instruction",
            "2.5": "Second instruction",
            "5.0": "Third instruction"
        }
        with open(test_dict_path, 'w') as f:
            json.dump(instructions_dict, f)

        loaded = annotator._load_instructions(test_dict_path)
        if len(loaded) != 3:
            all_validation_failures.append(
                f"Test 6: Expected 3 instructions, got {len(loaded)}"
            )
        elif 0.0 not in loaded or 2.5 not in loaded or 5.0 not in loaded:
            all_validation_failures.append("Test 6: Missing expected timestamps")
        else:
            logger.success("Test 6: Dict format instructions loaded correctly")
    except Exception as e:
        all_validation_failures.append(f"Test 6: Dict loading failed - {e}")

    # Cleanup test files
    try:
        test_video_path.unlink(missing_ok=True)
        test_instructions_path.unlink(missing_ok=True)
        test_output_path.unlink(missing_ok=True)
        test_dict_path.unlink(missing_ok=True)
        Path("/tmp/ar_annotator_no_instructions.mp4").unlink(missing_ok=True)
    except Exception:
        pass

    # Final validation result
    logger.info("\n" + "="*60)
    logger.info("Validation Results")
    logger.info("="*60)

    if all_validation_failures:
        logger.error(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            logger.error(f"  - {failure}")
        sys.exit(1)
    else:
        logger.success(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        logger.success("AR Annotator is validated and ready for integration")
        sys.exit(0)
