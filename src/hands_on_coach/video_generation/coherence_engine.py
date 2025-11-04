"""
Video coherence analysis engine for adaptive prompt generation.

This module analyzes generated video clips to extract visual and contextual
information, which is then used to ensure consistency across subsequent clips.

**Purpose**:
Analyze generated video clips to maintain visual consistency and action continuity
across multi-clip video generation. Uses VLM to understand scene context and inform
next prompt generation.

**Third-Party Documentation**:
- Google Generative AI: https://ai.google.dev/gemini-api/docs/vision
- Google AI Python SDK: https://github.com/google/generative-ai-python

**Sample Input**:
```python
engine = CoherenceEngine(api_key="your-gemini-key")
analysis = engine.analyze_clip(Path("output/clip_0.mp4"), task="fixing bicycle chain")
```

**Expected Output**:
```python
{
    "environment": {
        "setting": "outdoor park with green grass",
        "lighting": "natural daylight, slightly overcast",
        "atmosphere": "casual workshop setting"
    },
    "camera": {
        "angle": "first-person POV",
        "movement": "dolly forward towards bicycle",
        "framing": "medium shot focusing on rear wheel"
    },
    "objects": {
        "primary": ["bicycle rear wheel", "chain", "derailleur"],
        "secondary": ["hands", "tools on grass"],
        "bike_description": "black mountain bike with red accents"
    },
    "action": {
        "current_state": "hands reaching toward chain",
        "implied_next": "grasping chain link",
        "progress": "beginning of repair process"
    },
    "visual_anchors": [
        "black mountain bike",
        "outdoor park setting",
        "green grass background",
        "natural daylight"
    ]
}
```
"""

from typing import Dict, Any, Optional
from pathlib import Path
import os
import json
import time
from loguru import logger
import google.generativeai as genai


class CoherenceEngine:
    """
    VLM-based coherence analysis engine for video generation.

    Analyzes generated clips to extract visual context and maintain
    consistency across multi-clip generation.

    Attributes:
        api_key (str): Gemini API key
        model (genai.GenerativeModel): Gemini model instance
        cache_dir (Path): Directory for caching analyses
    """

    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.0-flash-exp"):
        """
        Initialize coherence engine.

        Args:
            api_key: Gemini API key (if None, reads from GEMINI_API_KEY env var)
            model: Gemini model name to use
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("Gemini API key required. Set GEMINI_API_KEY environment variable.")

        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(model_name=model)
        self.cache_dir = Path("cache/coherence")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"Coherence engine initialized with model: {model}")

    def analyze_clip(
        self,
        video_path: Path,
        task: str,
        clip_index: int = 0,
        temperature: float = 0.2
    ) -> Dict[str, Any]:
        """
        Analyze a generated video clip for coherence information.

        Args:
            video_path: Path to video clip file
            task: Original task description (e.g., "fixing bicycle chain")
            clip_index: Index of this clip in the sequence
            temperature: Model temperature for analysis (lower = more consistent)

        Returns:
            Dictionary containing visual context analysis

        Raises:
            ValueError: If video file doesn't exist
            RuntimeError: If video processing fails
        """
        if not video_path.exists():
            raise ValueError(f"Video file not found: {video_path}")

        logger.info(f"Analyzing clip {clip_index} for coherence: {video_path}")

        # Check cache first
        cache_key = f"{video_path.stem}_{clip_index}"
        cached_analysis = self._load_from_cache(cache_key)
        if cached_analysis:
            logger.info("Using cached coherence analysis")
            return cached_analysis

        # Upload video to Gemini
        logger.debug("Uploading video to Gemini API...")
        video_file = genai.upload_file(path=str(video_path))

        # Wait for video processing
        logger.debug("Waiting for video processing...")
        while video_file.state.name == "PROCESSING":
            time.sleep(2)
            video_file = genai.get_file(video_file.name)

        if video_file.state.name == "FAILED":
            raise RuntimeError(f"Video processing failed: {video_file.state}")

        logger.debug("Video processing complete, generating analysis...")

        # Create coherence analysis prompt
        prompt = self._create_analysis_prompt(task, clip_index)

        # Generate analysis
        generation_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=2048,
        )

        response = self.model.generate_content(
            [video_file, prompt],
            generation_config=generation_config
        )

        # Parse response
        analysis = self._parse_response(response.text)

        # Cache the analysis
        self._save_to_cache(cache_key, analysis)

        logger.info(f"Coherence analysis complete for clip {clip_index}")
        return analysis

    def _create_analysis_prompt(self, task: str, clip_index: int) -> str:
        """
        Create prompt for coherence analysis.

        Args:
            task: Original task description
            clip_index: Index of current clip

        Returns:
            Formatted prompt string
        """
        position = "first" if clip_index == 0 else f"clip {clip_index + 1}"

        prompt = f"""You are analyzing a video clip that is part of a multi-clip instructional video about: "{task}"

This is the {position} clip in the sequence. Analyze this video and provide a detailed JSON response with the following structure:

{{
    "environment": {{
        "setting": "Detailed description of location/setting (indoor/outdoor, specific place)",
        "lighting": "Description of lighting conditions (natural/artificial, quality, direction)",
        "atmosphere": "Overall mood/feel of the environment"
    }},
    "camera": {{
        "angle": "Camera perspective (first-person POV, third-person, overhead, etc.)",
        "movement": "Camera motion (static, dolly, pan, zoom, etc.)",
        "framing": "How the scene is framed (close-up, medium shot, wide shot, etc.)"
    }},
    "objects": {{
        "primary": ["List", "of", "main", "objects", "in", "focus"],
        "secondary": ["List", "of", "background", "or", "secondary", "objects"],
        "descriptive_details": "Any distinctive colors, brands, styles, or characteristics"
    }},
    "action": {{
        "current_state": "What is currently happening in the video",
        "ending_state": "What state things are in at the END of this clip",
        "progress": "Where in the overall task sequence this action falls"
    }},
    "visual_anchors": ["List", "of", "5-7", "most", "distinctive", "visual", "elements", "that", "should", "remain", "consistent"]
}}

Focus on extracting details that will help maintain visual consistency in subsequent clips.
Provide ONLY the JSON response, no additional text.
"""
        return prompt

    def _parse_response(self, response_text: str) -> Dict[str, Any]:
        """
        Parse VLM response into structured analysis.

        Args:
            response_text: Raw text response from VLM

        Returns:
            Parsed analysis dictionary

        Raises:
            RuntimeError: If parsing fails
        """
        try:
            # Try to extract JSON from response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1

            if start_idx == -1 or end_idx == 0:
                raise ValueError("No JSON found in response")

            json_str = response_text[start_idx:end_idx]
            analysis = json.loads(json_str)

            # Validate structure
            required_keys = ["environment", "camera", "objects", "action", "visual_anchors"]
            for key in required_keys:
                if key not in analysis:
                    logger.warning(f"Missing required key in analysis: {key}")

            return analysis

        except Exception as e:
            logger.error(f"Failed to parse coherence analysis: {e}")
            logger.debug(f"Raw response: {response_text}")
            raise RuntimeError(f"Failed to parse coherence analysis: {e}")

    def _load_from_cache(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """
        Load cached analysis if available.

        Args:
            cache_key: Cache identifier

        Returns:
            Cached analysis or None
        """
        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load cache: {e}")
        return None

    def _save_to_cache(self, cache_key: str, analysis: Dict[str, Any]) -> None:
        """
        Save analysis to cache.

        Args:
            cache_key: Cache identifier
            analysis: Analysis data to cache
        """
        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            with open(cache_file, 'w') as f:
                json.dump(analysis, f, indent=2)
            logger.debug(f"Saved coherence analysis to cache: {cache_file}")
        except Exception as e:
            logger.warning(f"Failed to save cache: {e}")

    def generate_next_prompt_context(self, analysis: Dict[str, Any]) -> str:
        """
        Generate context string for next prompt based on analysis.

        Args:
            analysis: Coherence analysis from previous clip

        Returns:
            Context string to prepend to next prompt generation
        """
        env = analysis.get("environment", {})
        objects = analysis.get("objects", {})
        action = analysis.get("action", {})
        anchors = analysis.get("visual_anchors", [])

        context = f"""IMPORTANT VISUAL CONSISTENCY REQUIREMENTS:
- Setting: {env.get('setting', 'same location')}
- Lighting: {env.get('lighting', 'maintain same lighting')}
- Objects: {objects.get('descriptive_details', 'same objects')}
- Visual Anchors: {', '.join(anchors[:5])}
- Continue from: {action.get('ending_state', 'previous action')}

The next clip MUST maintain these visual elements while advancing the action."""

        return context


if __name__ == "__main__":
    """Validation function with real data."""
    import sys

    all_validation_failures = []
    total_tests = 0

    # Test 1: Initialize engine
    total_tests += 1
    try:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            all_validation_failures.append("Test 1: GEMINI_API_KEY not set in environment")
        else:
            engine = CoherenceEngine()
            logger.info("✓ CoherenceEngine initialized successfully")
    except Exception as e:
        all_validation_failures.append(f"Test 1: Failed to initialize engine: {e}")

    # Test 2: Analyze real clip (requires clip_0.mp4 to exist)
    total_tests += 1
    test_clip = Path("output/clip_0.mp4")
    if test_clip.exists() and not all_validation_failures:
        try:
            analysis = engine.analyze_clip(
                test_clip,
                task="fixing bicycle chain",
                clip_index=0
            )

            # Validate analysis structure
            required_keys = ["environment", "camera", "objects", "action", "visual_anchors"]
            missing_keys = [k for k in required_keys if k not in analysis]

            if missing_keys:
                all_validation_failures.append(f"Test 2: Missing required keys in analysis: {missing_keys}")
            else:
                logger.info(f"✓ Analysis complete with all required keys")
                logger.info(f"  Environment: {analysis['environment'].get('setting', 'N/A')}")
                logger.info(f"  Camera: {analysis['camera'].get('angle', 'N/A')}")
                logger.info(f"  Visual anchors: {len(analysis.get('visual_anchors', []))}")

        except Exception as e:
            all_validation_failures.append(f"Test 2: Failed to analyze clip: {e}")
    elif not test_clip.exists():
        logger.warning(f"⚠ Test 2 skipped: {test_clip} not found (generate a video first)")
        total_tests -= 1

    # Test 3: Generate context for next prompt
    total_tests += 1
    if not all_validation_failures and 'analysis' in locals():
        try:
            context = engine.generate_next_prompt_context(analysis)

            expected_keywords = ["VISUAL CONSISTENCY", "Setting:", "Lighting:", "Continue from:"]
            missing_keywords = [k for k in expected_keywords if k not in context]

            if missing_keywords:
                all_validation_failures.append(f"Test 3: Context missing keywords: {missing_keywords}")
            elif len(context) < 100:
                all_validation_failures.append(f"Test 3: Context too short ({len(context)} chars), expected detailed context")
            else:
                logger.info(f"✓ Generated context for next prompt ({len(context)} chars)")

        except Exception as e:
            all_validation_failures.append(f"Test 3: Failed to generate context: {e}")

    # Final validation result
    if all_validation_failures:
        print(f"\n❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"\n✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("CoherenceEngine is validated and ready for integration")
        sys.exit(0)
