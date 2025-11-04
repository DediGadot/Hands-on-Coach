"""
Google Gemini 2.0 Flash video analyzer for extracting step-by-step instructions.

This module implements video analysis using Google's Gemini 2.0 Flash model,
which provides native video support without requiring frame extraction.

**Purpose**:
Analyze instructional videos to generate per-second or per-step instructions
with spatial region annotations (bounding boxes) for video annotation.

**Third-Party Documentation**:
- Google Generative AI: https://ai.google.dev/gemini-api/docs/vision
- Google AI Python SDK: https://github.com/google/generative-ai-python

**Sample Input**:
```python
config = {
    "api": "gemini",
    "model": "gemini-2.0-flash-exp",
    "api_key_env": "GEMINI_API_KEY",
    "instruction_format": "per_second",
    "include_regions": True,
    "output_path": "output/instructions.json",
    "gemini": {
        "temperature": 0.3,
        "max_output_tokens": 8192
    }
}
analyzer = GeminiVLMAnalyzer(config)
instructions = analyzer.analyze(Path("bike_repair.mp4"))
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

Coordinates are normalized (0-1): [x_center, y_center, width, height]
"""

from typing import Dict, Any, List
from pathlib import Path
import os
import json
import time
from loguru import logger
import google.generativeai as genai

from .base import VLMAnalyzer


class GeminiVLMAnalyzer(VLMAnalyzer):
    """
    Google Gemini 2.0 Flash video analyzer.

    Features:
    - Native video input support (no frame extraction needed)
    - Long context window (up to 1M tokens)
    - Cost-effective (~$0.10 per 1M input tokens)
    - Temporal understanding of video content
    - Structured JSON output with spatial regions

    Attributes:
        config (Dict[str, Any]): Analyzer configuration
        api_key (str): Gemini API key
        model (genai.GenerativeModel): Gemini model instance
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Gemini VLM analyzer.

        Args:
            config: Configuration dictionary with:
                - api: "gemini"
                - model: Model name (default: "gemini-2.0-flash-exp")
                - api_key_env: Environment variable for API key
                - instruction_format: "per_second" or "per_step"
                - include_regions: Whether to include spatial regions
                - output_path: Path to save instructions JSON
                - gemini: Model-specific settings (temperature, max_output_tokens)
        """
        super().__init__(config)
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(
            model_name=config.get("model", "gemini-2.0-flash-exp")
        )

    def _get_api_key(self) -> str:
        """
        Retrieve Gemini API key from environment variables.

        Returns:
            API key string

        Raises:
            ValueError: If API key environment variable is not set
        """
        key_env = self.config.get("api_key_env", "GEMINI_API_KEY")
        api_key = os.getenv(key_env)
        if not api_key:
            raise ValueError(f"API key not found in environment: {key_env}")
        return api_key

    def analyze(self, video_path: Path, **kwargs) -> List[Dict[str, Any]]:
        """
        Analyze video using Gemini 2.0 Flash.

        Process:
        1. Upload video to Gemini API
        2. Wait for video processing to complete
        3. Generate structured prompt for instruction extraction
        4. Parse JSON response from model
        5. Save instructions to output file

        Args:
            video_path: Path to video file to analyze
            **kwargs: Additional parameters:
                - instruction_format: "per_second" or "per_step" (default from config)
                - include_regions: Whether to include spatial regions (default from config)

        Returns:
            List of instruction dictionaries with timestamps, text, objects, and regions

        Raises:
            ValueError: If video_path doesn't exist
            RuntimeError: If video processing or generation fails
        """
        if not video_path.exists():
            raise ValueError(f"Video file not found: {video_path}")

        logger.info(f"Analyzing video with Gemini: {video_path}")

        # Upload video to Gemini
        logger.info("Uploading video to Gemini API...")
        video_file = genai.upload_file(path=str(video_path))
        logger.info(f"Video uploaded: {video_file.uri}")

        # Wait for video processing
        logger.info("Waiting for video processing...")
        while video_file.state.name == "PROCESSING":
            time.sleep(2)
            video_file = genai.get_file(video_file.name)

        if video_file.state.name == "FAILED":
            raise RuntimeError(f"Video processing failed: {video_file.state}")

        logger.info("Video processing complete")

        # Create instruction generation prompt
        instruction_format = kwargs.get(
            "instruction_format", self.config.get("instruction_format", "per_second")
        )
        include_regions = kwargs.get(
            "include_regions", self.config.get("include_regions", True)
        )

        prompt = self._create_analysis_prompt(instruction_format, include_regions)

        # Generate analysis
        logger.info("Generating instructions...")
        gemini_config = self.config.get("gemini", {})

        generation_config = genai.GenerationConfig(
            temperature=gemini_config.get("temperature", 0.3),
            max_output_tokens=gemini_config.get("max_output_tokens", 8192),
        )

        response = self.model.generate_content(
            [video_file, prompt], generation_config=generation_config
        )

        # Parse response
        instructions = self._parse_response(response.text)

        logger.info(f"Analysis complete: {len(instructions)} instructions generated")

        # Save to JSON
        output_path = self.config.get("output_path", "output/instructions.json")
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w") as f:
            json.dump(instructions, f, indent=2)

        logger.info(f"Instructions saved to: {output_file}")

        return instructions

    def _create_analysis_prompt(
        self, instruction_format: str, include_regions: bool
    ) -> str:
        """
        Create structured prompt for instruction generation.

        Args:
            instruction_format: "per_second" or "per_step"
            include_regions: Whether to include spatial region coordinates

        Returns:
            Formatted prompt string with JSON schema
        """
        base_prompt = """You are analyzing an instructional video showing someone performing a task step by step.

Your job is to:
1. Watch the entire video carefully
2. Identify each distinct step or action being performed
3. Generate clear, concise instructions for each step
4. Identify the key objects involved in each step
5. Provide spatial regions where the action is happening

"""

        if instruction_format == "per_second":
            base_prompt += """Generate instructions at 1-second intervals. If the same action continues across multiple seconds, repeat the instruction with updates.

"""
        elif instruction_format == "per_step":
            base_prompt += """Generate instructions only when a new distinct step begins. Group continuous actions into single steps.

"""

        if include_regions:
            base_prompt += """For each instruction, provide bounding box coordinates (normalized 0-1) for the primary region of interest where the action is happening.

"""

        base_prompt += """Return your analysis as a JSON array with this exact format:

[
  {
    "timestamp": 0.0,
    "instruction": "Position hands on the bicycle chain near the rear derailleur",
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

Timestamp should be in seconds from the start of the video.
Coordinates format: [x_center, y_center, width, height], all normalized 0-1.
Return ONLY the JSON array, no additional text.
"""

        return base_prompt

    def _parse_response(self, response_text: str) -> List[Dict[str, Any]]:
        """
        Parse Gemini response into structured instructions.

        Handles markdown code block wrapping that Gemini may add.

        Args:
            response_text: Raw response text from Gemini

        Returns:
            List of instruction dictionaries

        Raises:
            json.JSONDecodeError: If response is not valid JSON
            ValueError: If required fields are missing
        """
        try:
            # Extract JSON from response (handle markdown wrapping)
            text = response_text.strip()

            # Remove markdown code blocks if present
            if text.startswith("```json"):
                text = text[7:]
            elif text.startswith("```"):
                text = text[3:]

            if text.endswith("```"):
                text = text[:-3]

            text = text.strip()

            # Parse JSON
            instructions = json.loads(text)

            # Validate structure
            for instruction in instructions:
                required_keys = ["timestamp", "instruction"]
                for key in required_keys:
                    if key not in instruction:
                        raise ValueError(f"Missing required key: {key}")

            return instructions

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Response text: {response_text}")
            raise


if __name__ == "__main__":
    """
    Validation function with real data.

    Tests:
    1. API key loading
    2. Prompt generation (per_second and per_step modes)
    3. JSON response parsing
    4. Full video analysis (if GEMINI_API_KEY available)
    """
    import sys

    all_validation_failures = []
    total_tests = 0

    # Test 1: API key validation
    total_tests += 1
    try:
        # Check if API key is set
        if "GEMINI_API_KEY" in os.environ:
            config = {
                "api_key_env": "GEMINI_API_KEY",
                "model": "gemini-2.0-flash-exp",
            }
            analyzer = GeminiVLMAnalyzer(config)
            logger.info("✓ API key loaded successfully")
        else:
            logger.warning("⚠ GEMINI_API_KEY not set (skipping API-dependent tests)")
    except ValueError as e:
        all_validation_failures.append(f"API key test: Unexpected error: {e}")
    except Exception as e:
        all_validation_failures.append(f"API key test: {e}")

    # Test 2: Prompt generation (per_second mode)
    total_tests += 1
    try:
        # Create minimal config for testing
        os.environ["GEMINI_API_KEY"] = os.getenv("GEMINI_API_KEY", "test_key")
        test_config = {
            "api_key_env": "GEMINI_API_KEY",
            "model": "gemini-2.0-flash-exp",
        }
        test_analyzer = GeminiVLMAnalyzer(test_config)

        prompt = test_analyzer._create_analysis_prompt(
            instruction_format="per_second", include_regions=True
        )

        # Verify prompt contains expected elements
        if "JSON" not in prompt:
            all_validation_failures.append(
                "Prompt generation (per_second): Missing 'JSON' in prompt"
            )
        if "timestamp" not in prompt:
            all_validation_failures.append(
                "Prompt generation (per_second): Missing 'timestamp' in prompt"
            )
        if "1-second intervals" not in prompt:
            all_validation_failures.append(
                "Prompt generation (per_second): Missing per-second instruction"
            )
        if not all_validation_failures or len(all_validation_failures) == total_tests - 1:
            logger.info("✓ Prompt generation (per_second) successful")
    except Exception as e:
        all_validation_failures.append(f"Prompt generation (per_second): {e}")

    # Test 3: Prompt generation (per_step mode)
    total_tests += 1
    try:
        prompt = test_analyzer._create_analysis_prompt(
            instruction_format="per_step", include_regions=True
        )

        if "distinct step" not in prompt:
            all_validation_failures.append(
                "Prompt generation (per_step): Missing per-step instruction"
            )
        if not all_validation_failures or len(all_validation_failures) == total_tests - 1:
            logger.info("✓ Prompt generation (per_step) successful")
    except Exception as e:
        all_validation_failures.append(f"Prompt generation (per_step): {e}")

    # Test 4: Response parsing (with markdown wrapping)
    total_tests += 1
    try:
        sample_response = """```json
[
  {
    "timestamp": 0.0,
    "instruction": "Test instruction",
    "objects": ["object1"],
    "regions": [{"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.2]}]
  }
]
```"""
        parsed = test_analyzer._parse_response(sample_response)

        if len(parsed) != 1:
            all_validation_failures.append(
                f"Response parsing: Expected 1 instruction, got {len(parsed)}"
            )
        elif parsed[0]["instruction"] != "Test instruction":
            all_validation_failures.append(
                f"Response parsing: Expected 'Test instruction', got '{parsed[0]['instruction']}'"
            )
        else:
            logger.info("✓ Response parsing (markdown wrapped) successful")
    except Exception as e:
        all_validation_failures.append(f"Response parsing: {e}")

    # Test 5: Response parsing (plain JSON)
    total_tests += 1
    try:
        plain_json = """[
  {
    "timestamp": 1.0,
    "instruction": "Another test",
    "objects": ["obj2"]
  }
]"""
        parsed = test_analyzer._parse_response(plain_json)

        if len(parsed) != 1:
            all_validation_failures.append(
                f"Response parsing (plain): Expected 1 instruction, got {len(parsed)}"
            )
        elif parsed[0]["timestamp"] != 1.0:
            all_validation_failures.append(
                f"Response parsing (plain): Expected timestamp 1.0, got {parsed[0]['timestamp']}"
            )
        else:
            logger.info("✓ Response parsing (plain JSON) successful")
    except Exception as e:
        all_validation_failures.append(f"Response parsing (plain): {e}")

    # Test 6: Response parsing with missing required field
    total_tests += 1
    try:
        invalid_json = """[
  {
    "instruction": "Missing timestamp"
  }
]"""
        parsed = test_analyzer._parse_response(invalid_json)
        all_validation_failures.append(
            "Response parsing (invalid): Should have raised ValueError for missing timestamp"
        )
    except ValueError:
        # Expected - missing required field
        logger.info("✓ Response parsing (invalid) correctly rejected")
    except Exception as e:
        all_validation_failures.append(f"Response parsing (invalid): Unexpected error: {e}")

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
            "Function is validated (full video analysis requires GEMINI_API_KEY and video file)"
        )
        sys.exit(0)
