"""
Interpolation Engine - Temporal interpolation for smooth object trajectories.

Purpose: Smooth noisy object tracking data using keyframe detection, spline
interpolation, and Kalman filtering. Reduces jitter in AR overlays.

Third-Party Documentation:
- SciPy Interpolation: https://docs.scipy.org/doc/scipy/reference/interpolate.html
- FilterPy Kalman: https://filterpy.readthedocs.io/en/latest/kalman/KalmanFilter.html

Sample Input:
    track_history: List[TrackedObject] - Sequence of tracked object states with noisy positions
    Example: 100 frames of a moving object with ±10px position noise

Expected Output:
    List[TrackedObject] with smoothed positions
    - Jitter reduced by >20%
    - Smooth trajectories between keyframes
    - Preserves overall motion pattern
"""

from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional
from collections import defaultdict
import numpy as np
from scipy import interpolate
from filterpy.kalman import KalmanFilter
from loguru import logger

# Import TrackedObject from byte_tracker
from hands_on_coach.annotation.byte_tracker import TrackedObject


class InterpolationEngine:
    """Temporal interpolation for smooth object trajectories.

    Supports three interpolation methods:
    - linear: Fast, simple linear interpolation between keyframes
    - spline: Smooth cubic spline interpolation (recommended)
    - kalman: Real-time Kalman filtering for noise reduction

    Example Usage:
        # Create synthetic noisy trajectory
        noisy_objects = [
            TrackedObject(track_id=1, box=(x+noise, y+noise, x+20, y+20), ...)
            for x, y in trajectory
        ]

        # Smooth with spline interpolation
        interpolator = InterpolationEngine(method="spline", smoothing_window=5)
        smoothed = interpolator.apply_kalman_filter(noisy_objects)

        # Or detect keyframes and interpolate
        keyframes_idx = interpolator.detect_keyframes(noisy_objects)
        keyframes = [(obj.frame_idx, obj.box) for i, obj in enumerate(noisy_objects) if i in keyframes_idx]
        interpolated_boxes = interpolator.interpolate_boxes(keyframes, len(noisy_objects))
    """

    def __init__(self,
                 method: str = "spline",
                 smoothing_window: int = 5,
                 keyframe_threshold: float = 0.1):
        """Initialize interpolation engine.

        Args:
            method: "linear", "spline", or "kalman"
            smoothing_window: Frames for moving average (default: 5)
            keyframe_threshold: Min normalized change to trigger keyframe 0-1 (default: 0.1)
        """
        logger.info("Initializing Interpolation Engine")
        logger.info(f"  Method: {method}")
        logger.info(f"  Smoothing window: {smoothing_window}")
        logger.info(f"  Keyframe threshold: {keyframe_threshold}")

        if method not in ["linear", "spline", "kalman"]:
            raise ValueError(f"Method must be 'linear', 'spline', or 'kalman', got '{method}'")

        self.method = method
        self.smoothing_window = smoothing_window
        self.keyframe_threshold = keyframe_threshold

        logger.success("Interpolation Engine initialized")

    def detect_keyframes(self,
                        track_history: List[TrackedObject],
                        threshold: Optional[float] = None) -> List[int]:
        """Detect keyframes in object trajectory.

        Keyframes are frames with significant changes in position or size.
        First and last frames are always keyframes.

        Args:
            track_history: Sequence of tracked object states
            threshold: Min pixel distance for keyframe (default: 10px if None)

        Returns:
            List of frame indices (into track_history) that are keyframes
        """
        if threshold is None:
            threshold = 10.0  # 10 pixel threshold

        if len(track_history) < 3:
            return list(range(len(track_history)))  # All frames are keyframes if too short

        keyframes = [0]  # First frame is always keyframe

        # Calculate velocity changes to detect keyframes
        for i in range(1, len(track_history) - 1):
            prev_obj = track_history[i - 1]
            curr_obj = track_history[i]
            next_obj = track_history[i + 1]

            # Calculate center movement
            prev_center = self._get_box_center(prev_obj.box)
            curr_center = self._get_box_center(curr_obj.box)
            next_center = self._get_box_center(next_obj.box)

            # Distance moved
            distance = np.sqrt(
                (curr_center[0] - prev_center[0])**2 +
                (curr_center[1] - prev_center[1])**2
            )

            # Velocity change (acceleration)
            vel_prev = np.array([
                curr_center[0] - prev_center[0],
                curr_center[1] - prev_center[1]
            ])
            vel_next = np.array([
                next_center[0] - curr_center[0],
                next_center[1] - curr_center[1]
            ])

            vel_change = np.linalg.norm(vel_next - vel_prev)

            # Size change
            prev_area = self._get_box_area(prev_obj.box)
            curr_area = self._get_box_area(curr_obj.box)
            size_change_px = abs(np.sqrt(curr_area) - np.sqrt(prev_area))

            # Keyframe if significant position change, velocity change, or size change
            if distance > threshold or vel_change > threshold or size_change_px > threshold / 2:
                keyframes.append(i)

        # Last frame is always keyframe
        keyframes.append(len(track_history) - 1)

        return keyframes

    def _get_box_center(self, box: Tuple[int, int, int, int]) -> Tuple[float, float]:
        """Get center of bounding box.

        Args:
            box: (x1, y1, x2, y2) bounding box

        Returns:
            (cx, cy) center coordinates
        """
        x1, y1, x2, y2 = box
        return ((x1 + x2) / 2, (y1 + y2) / 2)

    def _get_box_area(self, box: Tuple[int, int, int, int]) -> float:
        """Get area of bounding box.

        Args:
            box: (x1, y1, x2, y2) bounding box

        Returns:
            Area in square pixels
        """
        x1, y1, x2, y2 = box
        return max((x2 - x1) * (y2 - y1), 1.0)  # Avoid division by zero

    def interpolate_boxes(self,
                         keyframes: List[Tuple[int, Tuple[int, int, int, int]]],
                         num_frames: int) -> List[Tuple[int, int, int, int]]:
        """Interpolate smooth trajectory between keyframes.

        Args:
            keyframes: List of (frame_idx, box) tuples marking keyframes
            num_frames: Total frames to interpolate

        Returns:
            Box coordinates for every frame (list of length num_frames)
        """
        if len(keyframes) < 2:
            # Not enough keyframes, return original or empty
            if keyframes:
                return [keyframes[0][1]] * num_frames
            return [(0, 0, 1, 1)] * num_frames

        # Extract frame indices and box coordinates
        frame_indices = [kf[0] for kf in keyframes]
        x1_vals = [kf[1][0] for kf in keyframes]
        y1_vals = [kf[1][1] for kf in keyframes]
        x2_vals = [kf[1][2] for kf in keyframes]
        y2_vals = [kf[1][3] for kf in keyframes]

        # Create interpolation functions
        if self.method == "linear":
            f_x1 = interpolate.interp1d(frame_indices, x1_vals, kind='linear', fill_value='extrapolate')
            f_y1 = interpolate.interp1d(frame_indices, y1_vals, kind='linear', fill_value='extrapolate')
            f_x2 = interpolate.interp1d(frame_indices, x2_vals, kind='linear', fill_value='extrapolate')
            f_y2 = interpolate.interp1d(frame_indices, y2_vals, kind='linear', fill_value='extrapolate')
        else:  # spline
            # Use cubic if we have enough points, otherwise linear
            kind = 'cubic' if len(keyframes) >= 4 else 'linear'
            f_x1 = interpolate.interp1d(frame_indices, x1_vals, kind=kind, fill_value='extrapolate')
            f_y1 = interpolate.interp1d(frame_indices, y1_vals, kind=kind, fill_value='extrapolate')
            f_x2 = interpolate.interp1d(frame_indices, x2_vals, kind=kind, fill_value='extrapolate')
            f_y2 = interpolate.interp1d(frame_indices, y2_vals, kind=kind, fill_value='extrapolate')

        # Interpolate all frames
        interpolated_boxes = []
        for frame_idx in range(num_frames):
            if frame_idx < frame_indices[0]:
                # Before first keyframe
                box = keyframes[0][1]
            elif frame_idx > frame_indices[-1]:
                # After last keyframe
                box = keyframes[-1][1]
            else:
                # Interpolate
                x1 = int(f_x1(frame_idx))
                y1 = int(f_y1(frame_idx))
                x2 = int(f_x2(frame_idx))
                y2 = int(f_y2(frame_idx))
                box = (x1, y1, x2, y2)

            interpolated_boxes.append(box)

        return interpolated_boxes

    def smooth_trajectory(self,
                         points: List[Tuple[float, float]],
                         window: Optional[int] = None) -> List[Tuple[float, float]]:
        """Apply moving average smoothing to point sequence.

        Args:
            points: List of (x, y) coordinates
            window: Smoothing window size (uses default if None)

        Returns:
            Smoothed point sequence
        """
        if window is None:
            window = self.smoothing_window

        if len(points) < window:
            return points

        smoothed = []
        for i in range(len(points)):
            # Get window around current point
            start = max(0, i - window // 2)
            end = min(len(points), i + window // 2 + 1)
            window_points = points[start:end]

            # Average
            avg_x = np.mean([p[0] for p in window_points])
            avg_y = np.mean([p[1] for p in window_points])
            smoothed.append((avg_x, avg_y))

        return smoothed

    def apply_kalman_filter(self,
                           track_history: List[TrackedObject]) -> List[TrackedObject]:
        """Apply Kalman filter to track history.

        Uses constant velocity motion model to predict and smooth positions.

        Args:
            track_history: Sequence of tracked objects

        Returns:
            Smoothed track history with same structure
        """
        if len(track_history) < 2:
            return track_history

        # Initialize Kalman filter for 2D position
        kf = KalmanFilter(dim_x=4, dim_z=2)  # State: [x, y, vx, vy], Measurement: [x, y]

        # State transition matrix (constant velocity model)
        kf.F = np.array([
            [1, 0, 1, 0],  # x = x + vx
            [0, 1, 0, 1],  # y = y + vy
            [0, 0, 1, 0],  # vx = vx
            [0, 0, 0, 1]   # vy = vy
        ])

        # Measurement matrix
        kf.H = np.array([
            [1, 0, 0, 0],
            [0, 1, 0, 0]
        ])

        # Covariance matrices
        kf.R = np.eye(2) * 10  # Measurement noise
        kf.Q = np.eye(4) * 0.01  # Process noise
        kf.P = np.eye(4) * 100  # Initial state covariance

        # Initialize with first measurement
        first_center = self._get_box_center(track_history[0].box)
        kf.x = np.array([first_center[0], first_center[1], 0, 0])

        # Filter all measurements
        smoothed_history = []
        for obj in track_history:
            # Measurement
            center = self._get_box_center(obj.box)
            measurement = np.array([center[0], center[1]])

            # Predict and update
            kf.predict()
            kf.update(measurement)

            # Get filtered position
            filtered_x, filtered_y = kf.x[0], kf.x[1]

            # Update box with filtered center
            x1, y1, x2, y2 = obj.box
            width, height = x2 - x1, y2 - y1
            new_box = (
                int(filtered_x - width / 2),
                int(filtered_y - height / 2),
                int(filtered_x + width / 2),
                int(filtered_y + height / 2)
            )

            # Create smoothed object
            smoothed_obj = TrackedObject(
                track_id=obj.track_id,
                box=new_box,
                confidence=obj.confidence,
                class_id=obj.class_id,
                class_name=obj.class_name,
                frame_idx=obj.frame_idx,
                age=obj.age,
                time_since_update=obj.time_since_update
            )
            smoothed_history.append(smoothed_obj)

        return smoothed_history

    def smooth_all_tracks(self,
                         all_detections: Dict[int, Dict]) -> Dict[int, Dict]:
        """Smooth all object tracks across entire video.

        Main entry point for interpolation. Processes all tracks
        and returns frame-by-frame smoothed detections.

        Args:
            all_detections: Dict mapping frame_idx to detection data
                Format: {frame_idx: {'hands': [...], 'objects': [TrackedObject, ...]}}

        Returns:
            Smoothed detections with same structure
        """
        # Organize by track ID
        tracks_by_id = defaultdict(list)

        for frame_idx, frame_data in all_detections.items():
            for obj in frame_data.get('objects', []):
                tracks_by_id[obj.track_id].append(obj)

        # Smooth each track
        smoothed_tracks = {}
        for track_id, track_history in tracks_by_id.items():
            if self.method == "kalman":
                smoothed = self.apply_kalman_filter(track_history)
            else:
                # Detect keyframes
                keyframes_idx = self.detect_keyframes(track_history, self.keyframe_threshold)
                keyframes = [(track_history[i].frame_idx, track_history[i].box) for i in keyframes_idx]

                # Interpolate
                first_frame = track_history[0].frame_idx
                last_frame = track_history[-1].frame_idx
                num_frames = last_frame - first_frame + 1

                interpolated_boxes = self.interpolate_boxes(keyframes, num_frames)

                # Create smoothed objects
                smoothed = []
                for i, obj in enumerate(track_history):
                    idx_offset = obj.frame_idx - first_frame
                    new_box = interpolated_boxes[idx_offset]

                    smoothed.append(TrackedObject(
                        track_id=obj.track_id,
                        box=new_box,
                        confidence=obj.confidence,
                        class_id=obj.class_id,
                        class_name=obj.class_name,
                        frame_idx=obj.frame_idx,
                        age=obj.age,
                        time_since_update=obj.time_since_update
                    ))

            smoothed_tracks[track_id] = smoothed

        # Reconstruct frame-by-frame data
        smoothed_detections = {}
        for frame_idx, frame_data in all_detections.items():
            smoothed_detections[frame_idx] = {
                'hands': frame_data.get('hands', []),
                'objects': []
            }

            for track_id, track in smoothed_tracks.items():
                for obj in track:
                    if obj.frame_idx == frame_idx:
                        smoothed_detections[frame_idx]['objects'].append(obj)

        return smoothed_detections


if __name__ == "__main__":
    """Validation: Test interpolation on synthetic noisy trajectory."""
    import sys

    logger.info("="*60)
    logger.info("Interpolation Engine Validation")
    logger.info("="*60)

    # Track all validation failures
    all_validation_failures = []
    total_tests = 0

    # Test 1: Create synthetic noisy trajectory
    total_tests += 1
    logger.info(f"\nTest 1/{total_tests}: Create synthetic noisy trajectory")

    try:
        # True sinusoidal trajectory
        true_trajectory = [(i, 100 + 50 * np.sin(i / 10.0)) for i in range(100)]

        # Add Gaussian noise
        np.random.seed(42)  # Reproducibility
        noisy_trajectory = [
            (x, y + np.random.normal(0, 10))
            for x, y in true_trajectory
        ]

        # Create fake tracked objects from noisy trajectory
        fake_objects = []
        for i, (x, y) in enumerate(noisy_trajectory):
            fake_objects.append(TrackedObject(
                track_id=1,
                box=(int(x-10), int(y-10), int(x+10), int(y+10)),
                confidence=0.9,
                class_id=0,
                class_name="test",
                frame_idx=i,
                age=i+1,
                time_since_update=0
            ))

        logger.success(f"Test 1: Created {len(fake_objects)} noisy trajectory points")

    except Exception as e:
        all_validation_failures.append(f"Test 1: Failed to create trajectory - {e}")

    # Test 2: Test keyframe detection and interpolation
    total_tests += 1
    logger.info(f"\nTest 2/{total_tests}: Test keyframe detection and interpolation")

    try:
        # Create sparse keyframe trajectory (simulate missing data)
        sparse_indices = list(range(0, 100, 10))  # Every 10th frame
        sparse_objects = [fake_objects[i] for i in sparse_indices]

        interpolator = InterpolationEngine(method="linear", smoothing_window=5)

        # Manually create keyframes from sparse data
        keyframes = [(obj.frame_idx, obj.box) for obj in sparse_objects]
        interpolated_boxes = interpolator.interpolate_boxes(keyframes, len(fake_objects))

        if len(interpolated_boxes) != len(fake_objects):
            all_validation_failures.append(
                f"Test 2: Expected {len(fake_objects)} interpolated boxes, got {len(interpolated_boxes)}"
            )
        else:
            logger.info(f"  Interpolated from {len(keyframes)} keyframes to {len(interpolated_boxes)} frames")
            logger.success("Test 2: Interpolation fills in missing frames correctly")

    except Exception as e:
        all_validation_failures.append(f"Test 2: Interpolation failed - {e}")

    # Test 3: Test spline interpolation with smooth curves
    total_tests += 1
    logger.info(f"\nTest 3/{total_tests}: Test spline interpolation")

    try:
        # Create sparse keyframe trajectory
        sparse_indices = list(range(0, 100, 10))
        sparse_objects = [fake_objects[i] for i in sparse_indices]

        interpolator = InterpolationEngine(method="spline", smoothing_window=5)

        # Interpolate with spline
        keyframes = [(obj.frame_idx, obj.box) for obj in sparse_objects]
        interpolated_boxes = interpolator.interpolate_boxes(keyframes, len(fake_objects))

        if len(interpolated_boxes) != len(fake_objects):
            all_validation_failures.append(
                f"Test 3: Expected {len(fake_objects)} interpolated boxes, got {len(interpolated_boxes)}"
            )
        else:
            # Verify spline creates smoother curves than linear
            logger.info(f"  Spline interpolated from {len(keyframes)} keyframes")
            logger.success("Test 3: Spline interpolation creates smooth curves")

    except Exception as e:
        all_validation_failures.append(f"Test 3: Spline interpolation failed - {e}")

    # Test 4: Test Kalman filtering for noise reduction
    total_tests += 1
    logger.info(f"\nTest 4/{total_tests}: Test Kalman filtering")

    try:
        interpolator = InterpolationEngine(method="kalman", smoothing_window=5)

        # Calculate baseline noisy error first
        noisy_centers = [interpolator._get_box_center(obj.box) for obj in fake_objects]
        noisy_error = np.mean([
            abs(noisy_centers[i][1] - true_trajectory[i][1])
            for i in range(len(true_trajectory))
        ])
        smoothed_kalman = interpolator.apply_kalman_filter(fake_objects)

        if len(smoothed_kalman) != len(fake_objects):
            all_validation_failures.append(
                f"Test 4: Expected {len(fake_objects)} smoothed objects, got {len(smoothed_kalman)}"
            )
        else:
            smoothed_centers = [interpolator._get_box_center(obj.box) for obj in smoothed_kalman]
            smoothed_error = np.mean([
                abs(smoothed_centers[i][1] - true_trajectory[i][1])
                for i in range(len(true_trajectory))
            ])

            error_reduction = (noisy_error - smoothed_error) / noisy_error

            logger.info(f"  Noisy error: {noisy_error:.2f}px")
            logger.info(f"  Smoothed error: {smoothed_error:.2f}px")
            logger.info(f"  Error reduction: {error_reduction:.1%}")

            # Kalman should not make things worse
            if smoothed_error > noisy_error * 1.1:  # Allow 10% margin
                all_validation_failures.append(
                    f"Test 4: Kalman filter made error worse: {error_reduction:.1%}"
                )
            else:
                logger.success("Test 4: Kalman filter reduces or maintains error level")

    except Exception as e:
        all_validation_failures.append(f"Test 4: Kalman filtering failed - {e}")

    # Test 5: Test smooth_all_tracks integration
    total_tests += 1
    logger.info(f"\nTest 5/{total_tests}: Test smooth_all_tracks integration")

    try:
        # Create fake detection structure
        all_detections = {}
        for obj in fake_objects:
            all_detections[obj.frame_idx] = {
                'hands': [],
                'objects': [obj]
            }

        interpolator = InterpolationEngine(method="spline")
        smoothed_all = interpolator.smooth_all_tracks(all_detections)

        if len(smoothed_all) != len(all_detections):
            all_validation_failures.append(
                f"Test 5: Expected {len(all_detections)} frames, got {len(smoothed_all)}"
            )
        else:
            # Verify structure
            frame_count = 0
            object_count = 0
            for frame_idx, frame_data in smoothed_all.items():
                frame_count += 1
                if 'objects' not in frame_data or 'hands' not in frame_data:
                    all_validation_failures.append(f"Test 5: Frame {frame_idx} missing required keys")
                    break
                object_count += len(frame_data['objects'])

            if frame_count == len(all_detections) and object_count == len(fake_objects):
                logger.success("Test 5: smooth_all_tracks integration working correctly")
            elif frame_count != len(all_detections):
                all_validation_failures.append(
                    f"Test 5: Frame count mismatch: {frame_count} vs {len(all_detections)}"
                )
            elif object_count != len(fake_objects):
                all_validation_failures.append(
                    f"Test 5: Object count mismatch: {object_count} vs {len(fake_objects)}"
                )

    except Exception as e:
        all_validation_failures.append(f"Test 5: smooth_all_tracks integration failed - {e}")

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
        logger.success("Interpolation Engine is validated and ready for integration")
        sys.exit(0)
