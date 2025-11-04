"""
Video Processing Utilities for Hands-On Coach AR Visualization Pipeline

This module provides common video processing functions for the pipeline,
including video information extraction, validation, frame extraction, and downloading.

Documentation:
- OpenCV: https://docs.opencv.org/5.x/
- httpx: https://www.python-httpx.org/

Sample Usage:
    from hands_on_coach.utils.video_utils import get_video_info, validate_video

    # Get video information
    info = get_video_info(Path("video.mp4"))
    print(f"FPS: {info['fps']}, Duration: {info['duration']}s")

    # Validate video file
    if validate_video(Path("video.mp4")):
        print("Video is valid")

Expected Output:
    {
        'fps': 24.0,
        'resolution': (1920, 1080),
        'width': 1920,
        'height': 1080,
        'duration': 30.5,
        'frame_count': 732,
        'codec': 'avc1'
    }
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
import cv2
import numpy as np
import httpx
from loguru import logger


def get_video_info(video_path: Path) -> Dict[str, Any]:
    """
    Extract comprehensive information from a video file.

    Args:
        video_path: Path to video file

    Returns:
        Dictionary containing:
        - fps: Frames per second
        - resolution: Tuple of (width, height)
        - width: Video width in pixels
        - height: Video height in pixels
        - duration: Duration in seconds
        - frame_count: Total number of frames
        - codec: Video codec fourcc code

    Raises:
        FileNotFoundError: If video file doesn't exist
        ValueError: If video file cannot be opened

    Example:
        >>> info = get_video_info(Path("test.mp4"))
        >>> print(info['fps'])
        24.0
    """
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError(f"Cannot open video file: {video_path}")

    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))

        # Convert fourcc code to string
        codec = "".join([chr((fourcc >> 8 * i) & 0xFF) for i in range(4)])

        # Calculate duration
        duration = frame_count / fps if fps > 0 else 0.0

        return {
            "fps": fps,
            "resolution": (width, height),
            "width": width,
            "height": height,
            "duration": duration,
            "frame_count": frame_count,
            "codec": codec,
        }
    finally:
        cap.release()


def validate_video(video_path: Path) -> bool:
    """
    Validate that a file is a readable video file.

    Args:
        video_path: Path to video file

    Returns:
        True if video is valid and readable, False otherwise

    Example:
        >>> if validate_video(Path("test.mp4")):
        ...     print("Video is valid")
    """
    if not video_path.exists():
        logger.error(f"Video file does not exist: {video_path}")
        return False

    if not video_path.is_file():
        logger.error(f"Path is not a file: {video_path}")
        return False

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        logger.error(f"Cannot open video file: {video_path}")
        cap.release()
        return False

    # Try to read first frame
    ret, frame = cap.read()
    cap.release()

    if not ret or frame is None:
        logger.error(f"Cannot read frames from video: {video_path}")
        return False

    return True


def extract_frames(
    video_path: Path,
    fps: int = 1,
    start_time: float = 0.0,
    end_time: Optional[float] = None,
) -> List[np.ndarray]:
    """
    Extract frames from a video at specified frame rate.

    Args:
        video_path: Path to video file
        fps: Target frames per second to extract (e.g., 1 = 1 frame per second)
        start_time: Start time in seconds (default: 0.0)
        end_time: End time in seconds (default: None = entire video)

    Returns:
        List of frames as numpy arrays (BGR format)

    Raises:
        FileNotFoundError: If video file doesn't exist
        ValueError: If video file cannot be opened

    Example:
        >>> frames = extract_frames(Path("video.mp4"), fps=1)
        >>> print(f"Extracted {len(frames)} frames")
    """
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise ValueError(f"Cannot open video file: {video_path}")

    try:
        video_fps = cap.get(cv2.CAP_PROP_FPS)
        if video_fps == 0:
            raise ValueError("Video FPS is 0, cannot extract frames")

        # Calculate frame interval
        frame_interval = int(video_fps / fps)
        if frame_interval == 0:
            frame_interval = 1

        frames = []
        frame_idx = 0

        # Set start position
        if start_time > 0:
            cap.set(cv2.CAP_PROP_POS_MSEC, start_time * 1000)

        while True:
            ret, frame = cap.read()

            if not ret:
                break

            # Check if we've reached end_time
            if end_time is not None:
                current_time = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
                if current_time > end_time:
                    break

            # Extract frame at specified interval
            if frame_idx % frame_interval == 0:
                frames.append(frame)

            frame_idx += 1

        logger.info(f"Extracted {len(frames)} frames from {video_path}")
        return frames

    finally:
        cap.release()


def download_video(url: str, output_path: Path, timeout: int = 300) -> Path:
    """
    Download a video from a URL to local storage.

    Args:
        url: URL of the video to download
        output_path: Path where video should be saved
        timeout: Download timeout in seconds (default: 300)

    Returns:
        Path to downloaded video file

    Raises:
        httpx.HTTPError: If download fails
        IOError: If file cannot be written

    Example:
        >>> path = download_video(
        ...     "https://example.com/video.mp4",
        ...     Path("downloads/video.mp4")
        ... )
        >>> print(f"Downloaded to {path}")
    """
    # Create parent directories if they don't exist
    output_path.parent.mkdir(parents=True, exist_ok=True)

    logger.info(f"Downloading video from {url}")

    try:
        with httpx.stream("GET", url, timeout=timeout, follow_redirects=True) as response:
            response.raise_for_status()

            total_size = int(response.headers.get("content-length", 0))
            downloaded = 0

            with open(output_path, "wb") as f:
                for chunk in response.iter_bytes(chunk_size=8192):
                    f.write(chunk)
                    downloaded += len(chunk)

                    # Log progress for every 10MB downloaded
                    if total_size > 0 and downloaded % (10 * 1024 * 1024) == 0:
                        progress = (downloaded / total_size) * 100
                        logger.info(f"Download progress: {progress:.1f}%")

        logger.info(f"Video downloaded successfully to {output_path}")
        return output_path

    except httpx.HTTPError as e:
        logger.error(f"HTTP error during download: {e}")
        # Clean up partial download
        if output_path.exists():
            output_path.unlink()
        raise
    except IOError as e:
        logger.error(f"IO error during download: {e}")
        raise


if __name__ == "__main__":
    """Validation function with real data."""
    import sys
    import tempfile

    all_validation_failures = []
    total_tests = 0

    # Test 1: Create a test video file
    total_tests += 1
    test_video_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            test_video_path = Path(tmp.name)

        # Create a simple test video using OpenCV
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(str(test_video_path), fourcc, 24.0, (640, 480))

        # Write 240 frames (10 seconds at 24 fps)
        for i in range(240):
            # Create a frame with varying colors
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            frame[:, :] = (i % 255, (i * 2) % 255, (i * 3) % 255)
            out.write(frame)

        out.release()

        if not test_video_path.exists():
            all_validation_failures.append("Test video creation: Video file was not created")

    except Exception as e:
        all_validation_failures.append(f"Test video creation: {e}")

    # Test 2: get_video_info
    total_tests += 1
    try:
        if test_video_path and test_video_path.exists():
            info = get_video_info(test_video_path)

            # Verify expected fields
            expected_fields = ["fps", "resolution", "width", "height", "duration", "frame_count", "codec"]
            for field in expected_fields:
                if field not in info:
                    all_validation_failures.append(f"get_video_info: Missing field '{field}'")

            # Verify values make sense
            if info["fps"] != 24.0:
                all_validation_failures.append(f"get_video_info: Expected FPS 24.0, got {info['fps']}")

            if info["resolution"] != (640, 480):
                all_validation_failures.append(f"get_video_info: Expected resolution (640, 480), got {info['resolution']}")

            if info["frame_count"] != 240:
                all_validation_failures.append(f"get_video_info: Expected 240 frames, got {info['frame_count']}")

            # Duration should be ~10 seconds
            expected_duration = 10.0
            if not (9.9 <= info["duration"] <= 10.1):
                all_validation_failures.append(f"get_video_info: Expected duration ~10s, got {info['duration']}")
        else:
            all_validation_failures.append("get_video_info: Test video not available")
    except Exception as e:
        all_validation_failures.append(f"get_video_info: {e}")

    # Test 3: validate_video
    total_tests += 1
    try:
        if test_video_path and test_video_path.exists():
            is_valid = validate_video(test_video_path)
            if not is_valid:
                all_validation_failures.append("validate_video: Valid video reported as invalid")

            # Test with non-existent file
            fake_path = Path("/tmp/nonexistent_video_12345.mp4")
            is_valid = validate_video(fake_path)
            if is_valid:
                all_validation_failures.append("validate_video: Non-existent file reported as valid")
        else:
            all_validation_failures.append("validate_video: Test video not available")
    except Exception as e:
        all_validation_failures.append(f"validate_video: {e}")

    # Test 4: extract_frames
    total_tests += 1
    try:
        if test_video_path and test_video_path.exists():
            # Extract 1 frame per second (should get ~10 frames)
            frames = extract_frames(test_video_path, fps=1)

            if len(frames) < 9 or len(frames) > 11:
                all_validation_failures.append(f"extract_frames: Expected ~10 frames, got {len(frames)}")

            # Verify frames are numpy arrays with correct shape
            if len(frames) > 0:
                if not isinstance(frames[0], np.ndarray):
                    all_validation_failures.append("extract_frames: Frame is not a numpy array")
                if frames[0].shape != (480, 640, 3):
                    all_validation_failures.append(f"extract_frames: Expected frame shape (480, 640, 3), got {frames[0].shape}")

            # Test with time range
            frames_partial = extract_frames(test_video_path, fps=1, start_time=2.0, end_time=5.0)
            if len(frames_partial) < 2 or len(frames_partial) > 4:
                all_validation_failures.append(f"extract_frames (time range): Expected ~3 frames, got {len(frames_partial)}")
        else:
            all_validation_failures.append("extract_frames: Test video not available")
    except Exception as e:
        all_validation_failures.append(f"extract_frames: {e}")

    # Test 5: Error handling
    total_tests += 1
    try:
        # Test get_video_info with non-existent file
        try:
            get_video_info(Path("/tmp/nonexistent_12345.mp4"))
            all_validation_failures.append("Error handling: get_video_info should raise FileNotFoundError")
        except FileNotFoundError:
            pass  # Expected

        # Test extract_frames with non-existent file
        try:
            extract_frames(Path("/tmp/nonexistent_12345.mp4"))
            all_validation_failures.append("Error handling: extract_frames should raise FileNotFoundError")
        except FileNotFoundError:
            pass  # Expected

    except Exception as e:
        all_validation_failures.append(f"Error handling: Unexpected exception: {e}")

    # Cleanup test video
    if test_video_path and test_video_path.exists():
        test_video_path.unlink()

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("Video utilities module is validated and ready for use")
        sys.exit(0)
