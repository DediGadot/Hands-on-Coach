"""
Abstract base class for Vision Language Model (VLM) video analysis.

This module defines the interface that all VLM analyzers must implement.
VLM analyzers process instructional videos and generate step-by-step
instructions with spatial region annotations.

**Purpose**:
Provide a uniform interface for different VLM providers (Gemini, Claude,
Twelve Labs) to analyze videos and extract structured instruction data.

**Third-Party Documentation**:
- Abstract Base Classes: https://docs.python.org/3/library/abc.html

**Sample Input**:
```python
config = {
    "api": "gemini",
    "model": "gemini-2.0-flash-exp",
    "api_key_env": "GEMINI_API_KEY",
    "output_path": "output/instructions.json"
}
video_path = Path("bike_repair.mp4")
```

**Expected Output**:
```python
[
    {
        "timestamp": 0.0,
        "instruction": "Position hands on bicycle chain near the rear derailleur",
        "objects": ["hands", "bicycle_chain", "rear_derailleur"],
        "regions": [
            {"type": "bounding_box", "coords": [0.4, 0.5, 0.2, 0.3]}
        ]
    },
    {
        "timestamp": 1.0,
        "instruction": "Grasp the chain link and pull gently outward",
        "objects": ["hands", "chain_link"],
        "regions": [
            {"type": "bounding_box", "coords": [0.45, 0.55, 0.15, 0.25]}
        ]
    }
]
```

Where coordinates are normalized (0-1): [x_center, y_center, width, height]
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
from pathlib import Path


class VLMAnalyzer(ABC):
    """
    Abstract base class for VLM video analysis providers.

    All VLM analyzers must inherit from this class and implement
    the required abstract methods.

    Attributes:
        config (Dict[str, Any]): Provider-specific configuration
        api_key (str): API authentication key
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize VLM analyzer.

        Args:
            config: Provider-specific configuration dictionary containing:
                - api: Provider name (e.g., "gemini", "claude")
                - model: Model identifier
                - api_key_env: Environment variable name for API key
                - output_path: Path to save instruction JSON
                - Other provider-specific settings
        """
        self.config = config
        self.api_key = self._get_api_key()

    @abstractmethod
    def analyze(self, video_path: Path, **kwargs) -> List[Dict[str, Any]]:
        """
        Analyze video and generate step-by-step instructions.

        This method processes the video using the VLM provider and returns
        structured instructions with spatial region annotations.

        Args:
            video_path: Path to video file to analyze
            **kwargs: Provider-specific parameters such as:
                - instruction_format: "per_second" or "per_step"
                - include_regions: Whether to include spatial regions
                - temperature: Model temperature for generation
                - max_output_tokens: Maximum tokens in response

        Returns:
            List of instruction dictionaries with the following structure:
            [
                {
                    "timestamp": float,  # Time in seconds from video start
                    "instruction": str,  # Human-readable instruction text
                    "objects": List[str],  # Objects involved in this step
                    "regions": [  # Spatial regions (optional)
                        {
                            "type": "bounding_box",
                            "coords": [x_center, y_center, width, height]
                            # All coordinates normalized 0-1
                        }
                    ]
                },
                ...
            ]

        Raises:
            ValueError: If video_path doesn't exist or is invalid
            RuntimeError: If VLM processing fails
            Exception: For provider-specific errors
        """
        pass

    @abstractmethod
    def _get_api_key(self) -> str:
        """
        Retrieve API key from environment variables.

        Returns:
            API key string

        Raises:
            ValueError: If API key environment variable is not set
        """
        pass


if __name__ == "__main__":
    """
    Validation function for VLMAnalyzer abstract base class.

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
        analyzer = VLMAnalyzer({"api": "test"})
        all_validation_failures.append(
            "Abstract instantiation: VLMAnalyzer should not be instantiable directly"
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
        class IncompleteAnalyzer(VLMAnalyzer):
            """Incomplete subclass missing abstract method implementations."""
            pass

        incomplete = IncompleteAnalyzer({"api": "test"})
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
        class CompleteAnalyzer(VLMAnalyzer):
            """Complete subclass with all abstract methods implemented."""

            def analyze(self, video_path: Path, **kwargs) -> List[Dict[str, Any]]:
                return [{"timestamp": 0.0, "instruction": "test"}]

            def _get_api_key(self) -> str:
                return "test_key"

        complete = CompleteAnalyzer({"api": "test"})

        # Verify instance attributes
        if not hasattr(complete, "config"):
            all_validation_failures.append(
                "Complete subclass: Missing 'config' attribute"
            )
        if not hasattr(complete, "api_key"):
            all_validation_failures.append(
                "Complete subclass: Missing 'api_key' attribute"
            )
        if complete.api_key != "test_key":
            all_validation_failures.append(
                f"Complete subclass: Expected api_key='test_key', got '{complete.api_key}'"
            )

        # Verify analyze method works
        result = complete.analyze(Path("test.mp4"))
        expected_result = [{"timestamp": 0.0, "instruction": "test"}]
        if result != expected_result:
            all_validation_failures.append(
                f"Complete subclass: analyze() returned {result}, expected {expected_result}"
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
        print("VLMAnalyzer abstract base class is properly defined")
        sys.exit(0)
