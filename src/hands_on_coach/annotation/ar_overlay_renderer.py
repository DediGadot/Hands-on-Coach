"""
AR Overlay Renderer - Professional AR-style visual effects for instructional videos.

Purpose: Render smooth, animated AR overlays including glowing outlines, hand skeletons,
motion trails, and drop-shadowed text using OpenCV.

Third-Party Documentation:
- OpenCV Drawing: https://docs.opencv.org/4.x/d6/d6e/group__imgproc__draw.html
- OpenCV Filtering: https://docs.opencv.org/4.x/d4/d86/group__imgproc__filter.html

Sample Input:
    frame: np.ndarray - BGR video frame (1920x1080x3)
    hands: List[HandData] - Hand detections with 21 landmarks each
    objects: List[TrackedObject] - Tracked objects with bounding boxes
    frame_idx: int - Current frame number for animation

Expected Output:
    Annotated frame with AR overlays:
    - Glowing outlines around hands and objects
    - Hand skeletons with connected landmarks
    - Motion trails showing object movement
    - Drop-shadowed text instructions
"""

from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict
import numpy as np
import cv2
from loguru import logger


@dataclass
class RenderConfig:
    """AR rendering configuration."""
    # Visual style
    overlay_style: str = "glowing_outline"  # glowing_outline, smooth_mask, animated
    animation_speed: float = 1.0
    glow_intensity: float = 0.7
    feather_radius: int = 5

    # Motion trails
    show_motion_trails: bool = True
    trail_length: int = 30

    # Colors (BGR format)
    hand_color: Tuple[int, int, int] = (255, 191, 0)  # Deep Sky Blue
    tool_color: Tuple[int, int, int] = (127, 255, 0)  # Spring Green
    part_color: Tuple[int, int, int] = (71, 99, 255)  # Tomato Red
    motion_trail_color: Tuple[int, int, int] = (0, 215, 255)  # Gold

    # Text
    text_font_size: float = 0.7
    text_color: Tuple[int, int, int] = (255, 255, 255)  # White
    text_bg_color: Optional[Tuple[int, int, int, int]] = (0, 0, 0, 170)  # Semi-transparent black


class AROverlayRenderer:
    """Render professional AR-style overlays for instructional videos.

    Features:
    - Glowing outlines with pulsing animation
    - Hand skeleton visualization
    - Motion trails for object tracking
    - Drop-shadowed text overlays
    - Animated breathing effects

    Example Usage:
        config = RenderConfig(
            glow_intensity=0.7,
            show_motion_trails=True,
            trail_length=30
        )
        renderer = AROverlayRenderer(config)

        # Render AR overlays on frame
        annotated_frame = renderer.render_frame(
            frame=frame,
            hands=hand_detections,
            objects=tracked_objects,
            instruction="Position hands on chain",
            frame_idx=42
        )
    """

    # MediaPipe hand landmark connections (21 landmarks)
    HAND_CONNECTIONS = [
        # Thumb
        (0, 1), (1, 2), (2, 3), (3, 4),
        # Index finger
        (0, 5), (5, 6), (6, 7), (7, 8),
        # Middle finger
        (0, 9), (9, 10), (10, 11), (11, 12),
        # Ring finger
        (0, 13), (13, 14), (14, 15), (15, 16),
        # Pinky
        (0, 17), (17, 18), (18, 19), (19, 20),
        # Palm
        (5, 9), (9, 13), (13, 17)
    ]

    def __init__(self, config: Optional[RenderConfig] = None):
        """Initialize AR overlay renderer.

        Args:
            config: Rendering configuration (uses defaults if None)
        """
        self.config = config or RenderConfig()
        self.motion_history: Dict[int, List[Tuple[float, float]]] = {}

        logger.info("AR Overlay Renderer initialized")
        logger.info(f"  Style: {self.config.overlay_style}")
        logger.info(f"  Glow intensity: {self.config.glow_intensity}")
        logger.info(f"  Motion trails: {self.config.show_motion_trails}")

    def render_frame(self,
                    frame: np.ndarray,
                    hands: Optional[List] = None,
                    objects: Optional[List] = None,
                    instruction: Optional[str] = None,
                    frame_idx: int = 0) -> np.ndarray:
        """Render complete AR overlay on a single frame.

        Args:
            frame: Input BGR frame
            hands: List of HandData detections
            objects: List of TrackedObject instances
            instruction: Instruction text to display
            frame_idx: Current frame number for animation

        Returns:
            Annotated frame with AR overlays
        """
        # Create overlay layer (same size as frame)
        overlay = frame.copy()

        # Render motion trails first (below other elements)
        if self.config.show_motion_trails and objects:
            overlay = self._render_motion_trails(overlay, objects, frame_idx)

        # Render object highlights
        if objects:
            overlay = self._render_objects(overlay, objects, frame_idx)

        # Render hand highlights and skeletons
        if hands:
            overlay = self._render_hands(overlay, hands, frame_idx)

        # Render instruction text with drop shadow
        if instruction:
            overlay = self._render_text(overlay, instruction, frame_idx)

        return overlay

    def _render_glowing_outline(self,
                                frame: np.ndarray,
                                points: np.ndarray,
                                color: Tuple[int, int, int],
                                frame_idx: int,
                                is_closed: bool = True) -> np.ndarray:
        """Render glowing outline effect with pulsing animation.

        Args:
            frame: Input frame
            points: Polygon points (Nx2 array)
            color: BGR color
            frame_idx: Current frame for animation
            is_closed: Whether polygon is closed

        Returns:
            Frame with glowing outline
        """
        # Calculate pulsing intensity (breathing effect)
        pulse = np.sin(frame_idx * 0.1 * self.config.animation_speed) * 0.3 + 0.7
        intensity = self.config.glow_intensity * pulse

        # Create glow mask
        glow_mask = np.zeros(frame.shape[:2], dtype=np.uint8)
        cv2.polylines(glow_mask, [points], is_closed, 255, thickness=3)

        # Apply Gaussian blur for glow effect
        blur_radius = self.config.feather_radius
        if blur_radius > 0:
            glow_mask = cv2.GaussianBlur(glow_mask, (blur_radius*2+1, blur_radius*2+1), 0)

        # Create colored glow layer
        glow_layer = np.zeros_like(frame)
        glow_layer[glow_mask > 0] = color

        # Blend glow with frame
        alpha = (glow_mask / 255.0 * intensity)[..., np.newaxis]
        frame = (frame * (1 - alpha) + glow_layer * alpha).astype(np.uint8)

        # Draw solid outline on top
        cv2.polylines(frame, [points], is_closed, color, thickness=2)

        return frame

    def _render_hands(self,
                     frame: np.ndarray,
                     hands: List,
                     frame_idx: int) -> np.ndarray:
        """Render hand skeletons and glowing outlines.

        Args:
            frame: Input frame
            hands: List of HandData objects with landmarks
            frame_idx: Current frame for animation

        Returns:
            Frame with hand overlays
        """
        h, w = frame.shape[:2]

        for hand in hands:
            # Get landmark pixel coordinates
            landmarks_px = []
            for landmark in hand.landmarks:
                x = int(landmark.x * w)
                y = int(landmark.y * h)
                landmarks_px.append((x, y))

            # Draw hand skeleton (connected lines)
            for connection in self.HAND_CONNECTIONS:
                start_idx, end_idx = connection
                start_point = landmarks_px[start_idx]
                end_point = landmarks_px[end_idx]

                # Draw connection line with glow
                cv2.line(frame, start_point, end_point, self.config.hand_color, 3)

            # Draw landmark points
            for point in landmarks_px:
                cv2.circle(frame, point, 4, self.config.hand_color, -1)
                cv2.circle(frame, point, 4, (255, 255, 255), 1)  # White border

            # Create convex hull for glowing outline
            hull_points = np.array(landmarks_px, dtype=np.int32)
            hull = cv2.convexHull(hull_points)

            # Render glowing outline around hand
            frame = self._render_glowing_outline(
                frame, hull, self.config.hand_color, frame_idx, is_closed=True
            )

        return frame

    def _render_objects(self,
                       frame: np.ndarray,
                       objects: List,
                       frame_idx: int) -> np.ndarray:
        """Render glowing outlines around tracked objects.

        Args:
            frame: Input frame
            objects: List of TrackedObject instances
            frame_idx: Current frame for animation

        Returns:
            Frame with object overlays
        """
        for obj in objects:
            # Get bounding box
            x1, y1, x2, y2 = obj.box

            # Determine color by class (semantic coloring)
            if obj.class_name in ["bicycle", "car", "motorcycle"]:
                color = self.config.part_color
            elif obj.class_name in ["bottle", "cup", "bowl", "scissors", "knife", "spoon"]:
                color = self.config.tool_color
            else:
                color = self.config.part_color

            # Create rectangle points
            points = np.array([
                [x1, y1], [x2, y1], [x2, y2], [x1, y2]
            ], dtype=np.int32)

            # Render glowing outline
            frame = self._render_glowing_outline(
                frame, points, color, frame_idx, is_closed=True
            )

            # Draw track ID label
            label = f"ID:{obj.track_id} {obj.class_name}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]

            # Label background
            cv2.rectangle(
                frame,
                (x1, y1 - label_size[1] - 10),
                (x1 + label_size[0] + 10, y1),
                color,
                -1
            )

            # Label text
            cv2.putText(
                frame,
                label,
                (x1 + 5, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1,
                cv2.LINE_AA
            )

        return frame

    def _render_motion_trails(self,
                             frame: np.ndarray,
                             objects: List,
                             frame_idx: int) -> np.ndarray:
        """Render motion trails showing object movement history.

        Args:
            frame: Input frame
            objects: List of TrackedObject instances
            frame_idx: Current frame for animation

        Returns:
            Frame with motion trails
        """
        for obj in objects:
            # Get object center
            x1, y1, x2, y2 = obj.box
            center = ((x1 + x2) // 2, (y1 + y2) // 2)

            # Update motion history
            if obj.track_id not in self.motion_history:
                self.motion_history[obj.track_id] = []

            self.motion_history[obj.track_id].append(center)

            # Keep only recent history
            if len(self.motion_history[obj.track_id]) > self.config.trail_length:
                self.motion_history[obj.track_id].pop(0)

            # Draw trail
            trail = self.motion_history[obj.track_id]
            if len(trail) > 1:
                for i in range(1, len(trail)):
                    # Fade alpha based on age
                    alpha = i / len(trail)
                    thickness = max(1, int(3 * alpha))

                    cv2.line(
                        frame,
                        trail[i-1],
                        trail[i],
                        self.config.motion_trail_color,
                        thickness,
                        cv2.LINE_AA
                    )

        return frame

    def _render_text(self,
                    frame: np.ndarray,
                    text: str,
                    frame_idx: int) -> np.ndarray:
        """Render instruction text with drop shadow.

        Args:
            frame: Input frame
            text: Instruction text
            frame_idx: Current frame for animation

        Returns:
            Frame with text overlay
        """
        h, w = frame.shape[:2]

        # Text settings
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = self.config.text_font_size
        thickness = 2

        # Get text size
        text_size = cv2.getTextSize(text, font, font_scale, thickness)[0]

        # Text position (centered at top)
        text_x = (w - text_size[0]) // 2
        text_y = 50

        # Background rectangle (if configured)
        if self.config.text_bg_color:
            padding = 10
            bg_rect = (
                text_x - padding,
                text_y - text_size[1] - padding,
                text_x + text_size[0] + padding,
                text_y + padding
            )

            # Semi-transparent background
            overlay = frame.copy()
            cv2.rectangle(
                overlay,
                (bg_rect[0], bg_rect[1]),
                (bg_rect[2], bg_rect[3]),
                self.config.text_bg_color[:3],
                -1
            )

            # Blend background
            alpha = self.config.text_bg_color[3] / 255.0 if len(self.config.text_bg_color) == 4 else 0.7
            frame = cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0)

        # Draw drop shadow
        shadow_offset = 2
        cv2.putText(
            frame,
            text,
            (text_x + shadow_offset, text_y + shadow_offset),
            font,
            font_scale,
            (0, 0, 0),  # Black shadow
            thickness + 1,
            cv2.LINE_AA
        )

        # Draw text
        cv2.putText(
            frame,
            text,
            (text_x, text_y),
            font,
            font_scale,
            self.config.text_color,
            thickness,
            cv2.LINE_AA
        )

        return frame

    def clear_motion_history(self):
        """Clear motion trail history (call when starting new video)."""
        self.motion_history.clear()


if __name__ == "__main__":
    """Validation: Test AR rendering with synthetic data."""
    import sys
    from pathlib import Path

    # Import TrackedObject and HandData structures
    from hands_on_coach.annotation.byte_tracker import TrackedObject
    from hands_on_coach.annotation.mediapipe_hand_tracker import HandData, Landmark

    logger.info("="*60)
    logger.info("AR Overlay Renderer Validation")
    logger.info("="*60)

    # Track all validation failures
    all_validation_failures = []
    total_tests = 0

    # Test 1: Initialize renderer
    total_tests += 1
    logger.info(f"\nTest 1/{total_tests}: Initialize AR renderer")

    try:
        config = RenderConfig(
            glow_intensity=0.7,
            show_motion_trails=True,
            trail_length=30
        )
        renderer = AROverlayRenderer(config)
        logger.success("Test 1: AR renderer initialized successfully")
    except Exception as e:
        all_validation_failures.append(f"Test 1: Failed to initialize renderer - {e}")
        logger.error("Test 1: Initialization failed")
        sys.exit(1)

    # Test 2: Render frame with synthetic hand data
    total_tests += 1
    logger.info(f"\nTest 2/{total_tests}: Render frame with hand data")

    try:
        # Create synthetic frame
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        test_frame[:] = (200, 200, 200)  # Gray background

        # Create synthetic hand data
        landmarks = []
        # Create a simple hand shape (5 fingers radiating from palm)
        center_x, center_y = 320, 240
        for i in range(21):
            angle = (i / 21.0) * 2 * np.pi
            radius = 50 + (i % 4) * 20
            x = center_x + int(radius * np.cos(angle))
            y = center_y + int(radius * np.sin(angle))
            landmarks.append(Landmark(
                x=x / 640.0,  # Normalize to 0-1
                y=y / 480.0,
                z=0.0,
                visibility=1.0
            ))

        fake_hand = HandData(
            landmarks=landmarks,
            world_landmarks=landmarks,
            handedness="Right",
            confidence=0.95,
            frame_idx=0
        )

        # Render frame
        rendered = renderer.render_frame(
            frame=test_frame,
            hands=[fake_hand],
            objects=None,
            instruction="Test instruction",
            frame_idx=0
        )

        if rendered.shape != test_frame.shape:
            all_validation_failures.append(
                f"Test 2: Frame shape mismatch: {rendered.shape} vs {test_frame.shape}"
            )
        elif np.array_equal(rendered, test_frame):
            all_validation_failures.append("Test 2: Frame unchanged after rendering")
        else:
            logger.success("Test 2: Frame rendered with hand data")

    except Exception as e:
        all_validation_failures.append(f"Test 2: Rendering failed - {e}")

    # Test 3: Render frame with synthetic object data
    total_tests += 1
    logger.info(f"\nTest 3/{total_tests}: Render frame with object tracking")

    try:
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        test_frame[:] = (200, 200, 200)

        # Create synthetic tracked objects
        fake_objects = [
            TrackedObject(
                track_id=1,
                box=(100, 100, 200, 200),
                confidence=0.9,
                class_id=0,
                class_name="bicycle",
                frame_idx=0,
                age=10,
                time_since_update=0
            ),
            TrackedObject(
                track_id=2,
                box=(300, 150, 400, 250),
                confidence=0.85,
                class_id=39,
                class_name="bottle",
                frame_idx=0,
                age=15,
                time_since_update=0
            )
        ]

        # Render multiple frames to test motion trails
        for frame_idx in range(10):
            # Move objects slightly
            for obj in fake_objects:
                x1, y1, x2, y2 = obj.box
                obj.box = (x1 + 2, y1 + 1, x2 + 2, y2 + 1)
                obj.frame_idx = frame_idx

            rendered = renderer.render_frame(
                frame=test_frame.copy(),
                hands=None,
                objects=fake_objects,
                instruction=None,
                frame_idx=frame_idx
            )

        # Check motion history was created
        if len(renderer.motion_history) != 2:
            all_validation_failures.append(
                f"Test 3: Expected 2 motion trails, got {len(renderer.motion_history)}"
            )
        else:
            logger.success("Test 3: Object tracking and motion trails working")

    except Exception as e:
        all_validation_failures.append(f"Test 3: Object rendering failed - {e}")

    # Test 4: Test text rendering
    total_tests += 1
    logger.info(f"\nTest 4/{total_tests}: Render text with drop shadow")

    try:
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        test_frame[:] = (200, 200, 200)

        rendered = renderer.render_frame(
            frame=test_frame,
            hands=None,
            objects=None,
            instruction="Test instruction with drop shadow",
            frame_idx=0
        )

        if np.array_equal(rendered, test_frame):
            all_validation_failures.append("Test 4: Text rendering had no effect")
        else:
            logger.success("Test 4: Text rendering with drop shadow works")

    except Exception as e:
        all_validation_failures.append(f"Test 4: Text rendering failed - {e}")

    # Test 5: Test glowing effect animation
    total_tests += 1
    logger.info(f"\nTest 5/{total_tests}: Test pulsing glow animation")

    try:
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        test_frame[:] = (200, 200, 200)

        fake_objects = [
            TrackedObject(
                track_id=1,
                box=(200, 200, 300, 300),
                confidence=0.9,
                class_id=0,
                class_name="test",
                frame_idx=0,
                age=1,
                time_since_update=0
            )
        ]

        # Render at different frame indices to test animation
        frames = []
        for frame_idx in [0, 10, 20, 30]:
            rendered = renderer.render_frame(
                frame=test_frame.copy(),
                hands=None,
                objects=fake_objects,
                instruction=None,
                frame_idx=frame_idx
            )
            frames.append(rendered)

        # Verify frames are different (animation working)
        if all(np.array_equal(frames[0], f) for f in frames[1:]):
            all_validation_failures.append("Test 5: No animation detected (all frames identical)")
        else:
            logger.success("Test 5: Pulsing glow animation working")

    except Exception as e:
        all_validation_failures.append(f"Test 5: Animation test failed - {e}")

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
        logger.success("AR Overlay Renderer is validated and ready for integration")
        sys.exit(0)
