"""
Abstract Base Class for Video Generators

This module defines the interface that all video generation providers must implement.
It ensures consistent behavior across different providers (Luma AI, Runway, Google Veo).

Documentation:
- Python ABC: https://docs.python.org/3/library/abc.html

Sample Usage:
    from hands_on_coach.video_generation.base import VideoGenerator
    from hands_on_coach.video_generation.luma_client import LumaVideoGenerator

    # Instantiate a specific generator
    config = {"api": "luma", "prompt": "...", "length": 30}
    generator = LumaVideoGenerator(config)

    # Generate video
    video_path = generator.generate(prompt="Person fixing bike", length=30)

Expected Output:
    Path object pointing to generated video file (e.g., Path("output/generated_video.mp4"))
"""

from abc import ABC, abstractmethod
from typing import Dict, Any
from pathlib import Path


class VideoGenerator(ABC):
    """
    Abstract base class for video generation providers.

    All video generators must inherit from this class and implement:
    - generate(): Main method to generate videos from text prompts
    - _get_api_key(): Retrieve API credentials from environment
    - validate_config(): Validate provider-specific configuration

    Attributes:
        config: Provider-specific configuration dictionary
        api_key: API key retrieved from environment
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize video generator.

        Args:
            config: Provider-specific configuration dictionary.
                    Must include at minimum:
                    - api: Provider name (str)
                    - prompt: Video description (str)
                    - length: Video duration in seconds (int)
                    - output_path: Where to save video (str)
        """
        self.config = config
        self.api_key = self._get_api_key()

    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> Path:
        """
        Generate video from text prompt.

        This is the main method that subclasses must implement. It should:
        1. Validate inputs
        2. Call the provider's API to generate video
        3. Handle multi-clip generation and stitching if needed
        4. Download and save the video
        5. Return the path to the saved video

        Args:
            prompt: Text description of desired video content
            **kwargs: Provider-specific parameters (e.g., aspect_ratio, style)

        Returns:
            Path to generated video file

        Raises:
            RuntimeError: If video generation fails
            ValueError: If inputs are invalid

        Example:
            >>> generator = LumaVideoGenerator(config)
            >>> video_path = generator.generate("Person fixing bike chain", length=30)
            >>> print(f"Video saved to: {video_path}")
        """
        pass

    @abstractmethod
    def _get_api_key(self) -> str:
        """
        Retrieve API key from environment variables.

        Subclasses should implement this to get their specific API key from
        the environment variable specified in config["api_key_env"].

        Returns:
            API key string

        Raises:
            ValueError: If API key not found in environment

        Example:
            >>> def _get_api_key(self) -> str:
            ...     key_env = self.config.get("api_key_env", "LUMA_API_KEY")
            ...     api_key = os.getenv(key_env)
            ...     if not api_key:
            ...         raise ValueError(f"API key not found: {key_env}")
            ...     return api_key
        """
        pass

    @abstractmethod
    def validate_config(self) -> bool:
        """
        Validate provider-specific configuration.

        Subclasses should check that all required fields are present and valid
        for their specific API requirements.

        Returns:
            True if configuration is valid, False otherwise

        Example:
            >>> def validate_config(self) -> bool:
            ...     required = ["prompt", "length", "resolution"]
            ...     for key in required:
            ...         if key not in self.config:
            ...             return False
            ...     return True
        """
        pass


if __name__ == "__main__":
    """Validation function with real data."""
    import sys

    all_validation_failures = []
    total_tests = 0

    # Test 1: Abstract class cannot be instantiated
    total_tests += 1
    try:
        VideoGenerator({"api": "test"})
        all_validation_failures.append("Abstract class: Should not be able to instantiate VideoGenerator directly")
    except TypeError:
        pass  # Expected - cannot instantiate abstract class
    except Exception as e:
        all_validation_failures.append(f"Abstract class: Unexpected error: {e}")

    # Test 2: Create a concrete implementation for testing
    total_tests += 1
    try:
        class TestVideoGenerator(VideoGenerator):
            """Test implementation of VideoGenerator."""

            def generate(self, prompt: str, **kwargs) -> Path:
                return Path("test_video.mp4")

            def _get_api_key(self) -> str:
                return "test_api_key"

            def validate_config(self) -> bool:
                return True

        # This should work
        test_gen = TestVideoGenerator({"api": "test", "prompt": "test", "length": 30})
        if test_gen.api_key != "test_api_key":
            all_validation_failures.append(f"Concrete implementation: Expected api_key='test_api_key', got {test_gen.api_key}")

        # Test generate method
        result = test_gen.generate("test prompt")
        if not isinstance(result, Path):
            all_validation_failures.append(f"Concrete implementation: generate() should return Path, got {type(result)}")

        # Test validate_config
        if not test_gen.validate_config():
            all_validation_failures.append("Concrete implementation: validate_config() returned False")

    except Exception as e:
        all_validation_failures.append(f"Concrete implementation: {e}")

    # Test 3: Incomplete implementation should fail
    total_tests += 1
    try:
        class IncompleteGenerator(VideoGenerator):
            """Incomplete implementation missing required methods."""

            def generate(self, prompt: str, **kwargs) -> Path:
                return Path("test.mp4")

            # Missing _get_api_key and validate_config

        try:
            IncompleteGenerator({"api": "test"})
            all_validation_failures.append("Incomplete implementation: Should not be able to instantiate without all abstract methods")
        except TypeError:
            pass  # Expected
    except Exception as e:
        all_validation_failures.append(f"Incomplete implementation test: {e}")

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("VideoGenerator abstract base class is validated and ready for use")
        sys.exit(0)
