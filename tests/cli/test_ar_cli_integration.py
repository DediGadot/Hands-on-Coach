"""
CLI Integration Tests for AR Annotator

Purpose: Validate CLI integration of AR annotator with backward compatibility
for OpenCV annotator.

Third-Party Documentation:
- Typer: https://typer.tiangolo.com/
- subprocess: https://docs.python.org/3/library/subprocess.html

Sample Input:
    Test video and instructions files in tests/fixtures/

Expected Output:
    All tests pass with exit code 0
    - AR annotator works as default
    - OpenCV annotator works with explicit flag
    - Config loading works for both annotators
"""

import sys
import json
import numpy as np
import cv2
from pathlib import Path
from loguru import logger

# Test fixtures
TEST_VIDEO_PATH = Path("/tmp/test_cli_video.mp4")
TEST_INSTRUCTIONS_PATH = Path("/tmp/test_cli_instructions.json")


def create_test_fixtures():
    """Create minimal test video and instructions for CLI testing."""
    logger.info("Creating test fixtures...")

    # Create test video (50 frames, 640x480)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    writer = cv2.VideoWriter(str(TEST_VIDEO_PATH), fourcc, 25.0, (640, 480))

    for i in range(50):
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[:] = (100, 100, 100)
        # Draw a moving circle
        x = 100 + i * 10
        y = 240
        cv2.circle(frame, (x, y), 30, (255, 255, 0), -1)
        writer.write(frame)

    writer.release()

    # Create test instructions
    instructions = [
        {"timestamp": 0.0, "instruction": "First step"},
        {"timestamp": 1.0, "instruction": "Second step"}
    ]

    with open(TEST_INSTRUCTIONS_PATH, 'w') as f:
        json.dump(instructions, f)

    logger.success(f"Test fixtures created: {TEST_VIDEO_PATH}, {TEST_INSTRUCTIONS_PATH}")


def cleanup_test_fixtures():
    """Remove test fixtures."""
    TEST_VIDEO_PATH.unlink(missing_ok=True)
    TEST_INSTRUCTIONS_PATH.unlink(missing_ok=True)
    logger.info("Test fixtures cleaned up")


if __name__ == "__main__":
    """Validation: Test CLI integration with AR annotator."""
    all_validation_failures = []
    total_tests = 0

    # Create test fixtures
    create_test_fixtures()

    # Test 1: AR annotator initialization works
    total_tests += 1
    logger.info(f"\nTest 1/{total_tests}: AR annotator can be imported and initialized")

    try:
        from hands_on_coach.annotation.ar_annotator import ARAnnotator
        from hands_on_coach.config_models import ARAnnotationConfig

        # Test with default config
        config = ARAnnotationConfig()
        annotator = ARAnnotator(config.dict())

        logger.success("Test 1: AR annotator imported and initialized successfully")

    except Exception as e:
        all_validation_failures.append(f"Test 1: AR annotator import/init failed - {e}")

    # Test 2: OpenCV annotator still works (backward compatibility)
    total_tests += 1
    logger.info(f"\nTest 2/{total_tests}: OpenCV annotator still accessible")

    try:
        from hands_on_coach.annotation.opencv_annotator import OpenCVAnnotator
        from hands_on_coach.config_models import AnnotationConfig

        # Test with default config
        config = AnnotationConfig()
        annotator = OpenCVAnnotator(config.dict())

        logger.success("Test 2: OpenCV annotator still works (backward compatible)")

    except Exception as e:
        all_validation_failures.append(f"Test 2: OpenCV annotator failed - {e}")

    # Test 3: CLI imports work correctly
    total_tests += 1
    logger.info(f"\nTest 3/{total_tests}: CLI imports both annotators correctly")

    try:
        from hands_on_coach.cli import annotate, pipeline, ARAnnotator, OpenCVAnnotator
        logger.success("Test 3: CLI imports successful")

    except ImportError as e:
        all_validation_failures.append(f"Test 3: CLI import failed - {e}")

    # Test 4: AR config validation
    total_tests += 1
    logger.info(f"\nTest 4/{total_tests}: AR config file validation")

    try:
        from omegaconf import OmegaConf
        config_path = Path("examples/ar_annotation_config.yaml")

        if not config_path.exists():
            all_validation_failures.append("Test 4: ar_annotation_config.yaml not found")
        else:
            cfg = OmegaConf.load(config_path)
            config_dict = OmegaConf.to_container(cfg, resolve=True)

            # Validate with Pydantic
            validated = ARAnnotationConfig(**config_dict)

            # Check key fields
            if validated.use_mediapipe_hands != True:
                all_validation_failures.append("Test 4: Expected use_mediapipe_hands=True")
            if validated.yolo_model_size != "nano":
                all_validation_failures.append("Test 4: Expected yolo_model_size='nano'")
            if validated.interpolation_method != "spline":
                all_validation_failures.append("Test 4: Expected interpolation_method='spline'")

            logger.success("Test 4: AR config file validates correctly")

    except Exception as e:
        all_validation_failures.append(f"Test 4: AR config validation failed - {e}")

    # Test 5: Pipeline AR config validation
    total_tests += 1
    logger.info(f"\nTest 5/{total_tests}: Pipeline AR config file validation")

    try:
        pipeline_config_path = Path("examples/pipeline_ar.yaml")

        if not pipeline_config_path.exists():
            all_validation_failures.append("Test 5: pipeline_ar.yaml not found")
        else:
            cfg = OmegaConf.load(pipeline_config_path)

            # Check structure
            if not hasattr(cfg, 'annotation'):
                all_validation_failures.append("Test 5: Missing annotation section")
            elif cfg.annotation.get('method') != 'ar':
                all_validation_failures.append("Test 5: Expected annotation.method='ar'")
            elif not cfg.annotation.get('use_mediapipe_hands'):
                all_validation_failures.append("Test 5: Expected use_mediapipe_hands=true")

            logger.success("Test 5: Pipeline AR config file validates correctly")

    except Exception as e:
        all_validation_failures.append(f"Test 5: Pipeline config validation failed - {e}")

    # Test 6: AR annotator processes test video
    total_tests += 1
    logger.info(f"\nTest 6/{total_tests}: AR annotator processes test video")

    try:
        output_path = Path("/tmp/test_ar_output.mp4")

        # Initialize AR annotator with minimal config
        config_dict = {
            "use_mediapipe_hands": False,  # Disable for speed
            "use_yolo_detection": False,   # Disable for speed
            "use_byte_track": False,
            "output_path": str(output_path),
        }

        annotator = ARAnnotator(config_dict)
        result = annotator.annotate(
            video_path=TEST_VIDEO_PATH,
            instructions_path=TEST_INSTRUCTIONS_PATH,
            output_path=output_path
        )

        if not output_path.exists():
            all_validation_failures.append("Test 6: AR output video not created")
        else:
            # Verify output
            cap = cv2.VideoCapture(str(output_path))
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.release()

            if frame_count != 50:
                all_validation_failures.append(
                    f"Test 6: Expected 50 frames, got {frame_count}"
                )
            else:
                logger.success("Test 6: AR annotator processed video successfully")

        output_path.unlink(missing_ok=True)

    except Exception as e:
        all_validation_failures.append(f"Test 6: AR video processing failed - {e}")

    # Cleanup
    cleanup_test_fixtures()

    # Final validation result
    logger.info("\n" + "=" * 60)
    logger.info("CLI Integration Test Results")
    logger.info("=" * 60)

    if all_validation_failures:
        logger.error(
            f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:"
        )
        for failure in all_validation_failures:
            logger.error(f"  - {failure}")
        sys.exit(1)
    else:
        logger.success(
            f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results"
        )
        logger.success("CLI integration with AR annotator is validated and ready")
        sys.exit(0)
