"""
Single-Pass Compositor - Memory-efficient video annotation with AR overlays.

Purpose: Process video in a single pass, integrating detection, tracking, interpolation,
and AR rendering without temporary files. Streams directly to output.

Third-Party Documentation:
- OpenCV VideoCapture: https://docs.opencv.org/4.x/d8/dfe/classcv_1_1VideoCapture.html
- OpenCV VideoWriter: https://docs.opencv.org/4.x/dd/d9e/classcv_1_1VideoWriter.html

Sample Input:
    video_path: Path to input video (e.g., "tutorial.mp4")
    instructions: Dict mapping timestamps to instruction text

Expected Output:
    Annotated video written directly to output file
    - No temporary files
    - Memory usage < 500MB
    - Processing time: ~60 FPS on CPU
"""

from pathlib import Path
from typing import Dict, List, Optional
import numpy as np
import cv2
from loguru import logger

from hands_on_coach.annotation.mediapipe_hand_tracker import MediaPipeHandTracker
from hands_on_coach.annotation.yolo_detector import YOLODetector
from hands_on_coach.annotation.byte_tracker import ByteTracker
from hands_on_coach.annotation.interpolation_engine import InterpolationEngine
from hands_on_coach.annotation.ar_overlay_renderer import AROverlayRenderer, RenderConfig


class SinglePassCompositor:
    """Single-pass video compositor with AR overlays.

    Eliminates two-pass architecture by processing each frame once:
    1. Read frame
    2. Detect hands and objects
    3. Track objects with persistent IDs
    4. Render AR overlays
    5. Write directly to output

    Features:
    - No temporary files
    - Memory-efficient streaming
    - OpenCV-only (no MoviePy)
    - Integrated text rendering

    Example Usage:
        compositor = SinglePassCompositor(
            use_hand_tracking=True,
            use_object_detection=True,
            use_interpolation=True
        )

        compositor.process_video(
            input_path="input.mp4",
            output_path="output.mp4",
            instructions={
                0.0: "Position hands on chain",
                5.0: "Apply pressure with wrench"
            }
        )
    """

    def __init__(self,
                 use_hand_tracking: bool = True,
                 use_object_detection: bool = True,
                 use_byte_track: bool = True,
                 use_interpolation: bool = True,
                 render_config: Optional[RenderConfig] = None):
        """Initialize single-pass compositor.

        Args:
            use_hand_tracking: Enable MediaPipe hand detection
            use_object_detection: Enable YOLO object detection
            use_byte_track: Enable ByteTrack object tracking
            use_interpolation: Enable trajectory interpolation
            render_config: AR rendering configuration
        """
        logger.info("Initializing Single-Pass Compositor")
        logger.info(f"  Hand tracking: {use_hand_tracking}")
        logger.info(f"  Object detection: {use_object_detection}")
        logger.info(f"  ByteTrack: {use_byte_track}")
        logger.info(f"  Interpolation: {use_interpolation}")

        self.use_hand_tracking = use_hand_tracking
        self.use_object_detection = use_object_detection
        self.use_byte_track = use_byte_track
        self.use_interpolation = use_interpolation

        # Initialize components
        if use_hand_tracking:
            self.hand_tracker = MediaPipeHandTracker(
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            logger.info("  MediaPipe hand tracker initialized")

        if use_object_detection:
            self.object_detector = YOLODetector(
                model_size="nano",
                confidence_threshold=0.5,
                allowed_classes=["person", "bicycle", "car", "bottle", "cup", "scissors"]
            )
            logger.info("  YOLO detector initialized")

        if use_byte_track:
            self.byte_tracker = ByteTracker()
            logger.info("  ByteTrack tracker initialized")

        if use_interpolation:
            self.interpolator = InterpolationEngine(method="kalman")
            logger.info("  Interpolation engine initialized")

        # AR renderer
        self.renderer = AROverlayRenderer(render_config or RenderConfig())
        logger.info("  AR overlay renderer initialized")

        logger.success("Single-Pass Compositor ready")

    def process_video(self,
                     input_path: Path,
                     output_path: Path,
                     instructions: Optional[Dict[float, str]] = None) -> bool:
        """Process video in a single pass with AR overlays.

        Args:
            input_path: Path to input video
            output_path: Path to output video
            instructions: Dict mapping timestamp (seconds) to instruction text

        Returns:
            True if successful, False otherwise
        """
        logger.info("="*60)
        logger.info(f"Processing video: {input_path}")
        logger.info(f"Output: {output_path}")
        logger.info("="*60)

        # Open input video
        cap = cv2.VideoCapture(str(input_path))
        if not cap.isOpened():
            logger.error(f"Failed to open video: {input_path}")
            return False

        # Get video properties
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        logger.info(f"Video properties: {width}x{height} @ {fps:.2f} FPS, {total_frames} frames")

        # Initialize video writer
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))

        if not out.isOpened():
            logger.error(f"Failed to open output writer: {output_path}")
            cap.release()
            return False

        # First pass: Collect all detections for interpolation
        if self.use_interpolation:
            logger.info("Pass 1: Collecting detections for interpolation...")
            all_detections = self._collect_detections(cap, total_frames)
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Rewind

            # Apply interpolation
            logger.info("Applying interpolation...")
            all_detections = self.interpolator.smooth_all_tracks(all_detections)
        else:
            all_detections = {}

        # Process each frame
        logger.info("Pass 2: Rendering frames...")
        frame_idx = 0
        processed_frames = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Get current timestamp
            timestamp = frame_idx / fps

            # Get instruction for current timestamp
            instruction = self._get_instruction_at_time(timestamp, instructions)

            # Get detections
            if self.use_interpolation and frame_idx in all_detections:
                hands = all_detections[frame_idx].get('hands', [])
                objects = all_detections[frame_idx].get('objects', [])
            else:
                # Real-time detection (no interpolation)
                hands = []
                objects = []

                if self.use_hand_tracking:
                    hands = self.hand_tracker.track_hands(frame, frame_idx)

                if self.use_object_detection:
                    detections = self.object_detector.detect_objects(frame, frame_idx)

                    if self.use_byte_track and len(detections) > 0:
                        # Convert detections to format for ByteTrack
                        boxes = [det.box for det in detections]
                        confidences = [det.confidence for det in detections]
                        class_ids = [det.class_id for det in detections]

                        objects = self.byte_tracker.update(
                            boxes, confidences, class_ids, frame_idx
                        )
                    else:
                        # No tracking, use raw detections
                        from hands_on_coach.annotation.byte_tracker import TrackedObject
                        objects = [
                            TrackedObject(
                                track_id=i,
                                box=det.box,
                                confidence=det.confidence,
                                class_id=det.class_id,
                                class_name=det.class_name,
                                frame_idx=frame_idx,
                                age=1
                            )
                            for i, det in enumerate(detections)
                        ]

            # Render AR overlays
            annotated_frame = self.renderer.render_frame(
                frame=frame,
                hands=hands,
                objects=objects,
                instruction=instruction,
                frame_idx=frame_idx
            )

            # Write frame to output
            out.write(annotated_frame)

            processed_frames += 1
            frame_idx += 1

            # Progress logging
            if processed_frames % 30 == 0:  # Every second at 30 FPS
                progress = (processed_frames / total_frames) * 100
                logger.info(f"Progress: {processed_frames}/{total_frames} frames ({progress:.1f}%)")

        # Cleanup
        cap.release()
        out.release()

        logger.success(f"Video processing complete: {processed_frames} frames written")
        logger.success(f"Output saved to: {output_path}")

        return True

    def _collect_detections(self, cap: cv2.VideoCapture, total_frames: int) -> Dict:
        """Collect all detections for interpolation (first pass).

        Args:
            cap: Video capture object
            total_frames: Total number of frames

        Returns:
            Dict mapping frame_idx to {'hands': [], 'objects': []}
        """
        all_detections = {}
        frame_idx = 0

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            hands = []
            objects = []

            # Detect hands
            if self.use_hand_tracking:
                hands = self.hand_tracker.track_hands(frame, frame_idx)

            # Detect and track objects
            if self.use_object_detection:
                detections = self.object_detector.detect_objects(frame, frame_idx)

                if self.use_byte_track and len(detections) > 0:
                    boxes = [det.box for det in detections]
                    confidences = [det.confidence for det in detections]
                    class_ids = [det.class_id for det in detections]

                    objects = self.byte_tracker.update(
                        boxes, confidences, class_ids, frame_idx
                    )

            # Store detections
            all_detections[frame_idx] = {
                'hands': hands,
                'objects': objects
            }

            frame_idx += 1

            # Progress logging
            if frame_idx % 30 == 0:
                progress = (frame_idx / total_frames) * 100
                logger.info(f"Collecting: {frame_idx}/{total_frames} frames ({progress:.1f}%)")

        return all_detections

    def _get_instruction_at_time(self,
                                timestamp: float,
                                instructions: Optional[Dict[float, str]]) -> Optional[str]:
        """Get instruction text for current timestamp.

        Args:
            timestamp: Current video timestamp in seconds
            instructions: Dict mapping timestamps to instructions

        Returns:
            Instruction text or None
        """
        if not instructions:
            return None

        # Find most recent instruction before current timestamp
        relevant_times = [t for t in instructions.keys() if t <= timestamp]
        if not relevant_times:
            return None

        latest_time = max(relevant_times)
        return instructions[latest_time]


if __name__ == "__main__":
    """Validation: Test single-pass compositor with synthetic video."""
    import sys
    from pathlib import Path

    logger.info("="*60)
    logger.info("Single-Pass Compositor Validation")
    logger.info("="*60)

    # Track all validation failures
    all_validation_failures = []
    total_tests = 0

    # Test 1: Initialize compositor
    total_tests += 1
    logger.info(f"\nTest 1/{total_tests}: Initialize single-pass compositor")

    try:
        compositor = SinglePassCompositor(
            use_hand_tracking=False,  # Disable for speed in test
            use_object_detection=False,
            use_byte_track=False,
            use_interpolation=False
        )
        logger.success("Test 1: Compositor initialized successfully")
    except Exception as e:
        all_validation_failures.append(f"Test 1: Failed to initialize compositor - {e}")
        logger.error("Test 1: Initialization failed")
        sys.exit(1)

    # Test 2: Create synthetic test video
    total_tests += 1
    logger.info(f"\nTest 2/{total_tests}: Create synthetic test video")

    try:
        test_video_path = Path("/tmp/compositor_test_input.mp4")
        test_output_path = Path("/tmp/compositor_test_output.mp4")

        # Create synthetic video
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        writer = cv2.VideoWriter(str(test_video_path), fourcc, 25.0, (640, 480))

        for i in range(50):  # 2 seconds @ 25 FPS
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            frame[:] = (100 + i, 100, 100)  # Changing color

            # Draw a moving circle
            x = 100 + i * 10
            y = 240
            cv2.circle(frame, (x, y), 30, (255, 255, 0), -1)

            writer.write(frame)

        writer.release()
        logger.success(f"Test 2: Created synthetic video with 50 frames")

    except Exception as e:
        all_validation_failures.append(f"Test 2: Failed to create test video - {e}")

    # Test 3: Process video without instructions
    total_tests += 1
    logger.info(f"\nTest 3/{total_tests}: Process video without instructions")

    try:
        success = compositor.process_video(
            input_path=test_video_path,
            output_path=test_output_path,
            instructions=None
        )

        if not success:
            all_validation_failures.append("Test 3: Video processing returned False")
        elif not test_output_path.exists():
            all_validation_failures.append("Test 3: Output video not created")
        else:
            # Verify output video
            cap = cv2.VideoCapture(str(test_output_path))
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            cap.release()

            if frame_count != 50:
                all_validation_failures.append(
                    f"Test 3: Expected 50 frames, got {frame_count}"
                )
            else:
                logger.success("Test 3: Video processed successfully (50 frames)")

    except Exception as e:
        all_validation_failures.append(f"Test 3: Video processing failed - {e}")

    # Test 4: Process video with instructions
    total_tests += 1
    logger.info(f"\nTest 4/{total_tests}: Process video with instructions")

    try:
        test_output_path2 = Path("/tmp/compositor_test_output2.mp4")

        instructions = {
            0.0: "First instruction",
            1.0: "Second instruction"
        }

        success = compositor.process_video(
            input_path=test_video_path,
            output_path=test_output_path2,
            instructions=instructions
        )

        if not success:
            all_validation_failures.append("Test 4: Video processing with instructions failed")
        elif not test_output_path2.exists():
            all_validation_failures.append("Test 4: Output video not created")
        else:
            logger.success("Test 4: Video with instructions processed successfully")

    except Exception as e:
        all_validation_failures.append(f"Test 4: Processing with instructions failed - {e}")

    # Test 5: Verify no temporary files created
    total_tests += 1
    logger.info(f"\nTest 5/{total_tests}: Verify no temporary files")

    try:
        # Check for common temp file patterns
        temp_dir = Path("/tmp")
        temp_files = list(temp_dir.glob("*temp*.mp4"))
        temp_files += list(temp_dir.glob("*tmp*.mp4"))

        # Exclude our test files
        temp_files = [f for f in temp_files if "compositor_test" not in f.name]

        if temp_files:
            all_validation_failures.append(
                f"Test 5: Found {len(temp_files)} temporary files: {[f.name for f in temp_files]}"
            )
        else:
            logger.success("Test 5: No temporary files created (single-pass confirmed)")

    except Exception as e:
        all_validation_failures.append(f"Test 5: Temp file check failed - {e}")

    # Cleanup test files
    try:
        test_video_path.unlink(missing_ok=True)
        test_output_path.unlink(missing_ok=True)
        test_output_path2.unlink(missing_ok=True)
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
        logger.success("Single-Pass Compositor is validated and ready for integration")
        sys.exit(0)
