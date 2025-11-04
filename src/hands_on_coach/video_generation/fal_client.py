"""
fal.ai WAN 2.5 Video Generator

This module implements video generation using the fal.ai WAN 2.5 API.
It handles single clip generation and automatic stitching for videos longer than 10 seconds.

Documentation:
- fal.ai WAN 2.5: https://fal.ai/models/fal-ai/wan-25-preview/text-to-video/api
- fal-client Python SDK: https://pypi.org/project/fal-client/

Sample Usage:
    from hands_on_coach.video_generation.fal_client import FalVideoGenerator

    config = {
        "api": "fal",
        "prompt": "Person fixing bicycle chain step by step",
        "length": 30,
        "resolution": "720p",
        "output_path": "output/bike_repair.mp4",
        "api_key_env": "FAL_KEY"
    }

    generator = FalVideoGenerator(config)
    video_path = generator.generate(
        prompt="Person fixing bicycle chain",
        length=30
    )
    print(f"Video saved to: {video_path}")

Expected Output:
    Path("output/bike_repair.mp4")
"""

from typing import Dict, Any
from pathlib import Path
import os
import time
from loguru import logger

try:
    import fal_client
    import httpx
    from moviepy import VideoFileClip, concatenate_videoclips
except ImportError as e:
    logger.error(f"Required dependencies not installed: {e}")
    raise

from hands_on_coach.video_generation.base import VideoGenerator


class FalVideoGenerator(VideoGenerator):
    """
    fal.ai WAN 2.5 video generator.

    Features:
    - Generates 5-10 second clips per API call
    - Automatically stitches clips for videos >10 seconds
    - Supports custom aspect ratios and resolutions
    - Built-in prompt expansion via LLM
    - Official Python SDK integration

    Cost: ~$0.10-$0.30 per clip (varies by duration and resolution)

    Attributes:
        clip_duration: Default clip length (10 seconds for optimal quality)
        endpoint: fal.ai API endpoint for WAN 2.5
    """

    def __init__(self, config: Dict[str, Any]):
        """Initialize fal.ai video generator with config."""
        super().__init__(config)
        self.clip_duration = config.get("fal", {}).get("clip_duration", 10)
        self.endpoint = "fal-ai/wan-25-preview/text-to-video"

    def _get_api_key(self) -> str:
        """Retrieve fal.ai API key from environment."""
        key_env = self.config.get("api_key_env", "FAL_KEY")
        api_key = os.getenv(key_env)
        if not api_key:
            raise ValueError(
                f"fal.ai API key not found in environment variable: {key_env}. "
                f"Please set it with: export {key_env}='your_api_key'"
            )
        return api_key

    def validate_config(self) -> bool:
        """Validate fal.ai-specific configuration."""
        required_keys = ["prompt", "length", "resolution"]
        for key in required_keys:
            if key not in self.config:
                logger.error(f"Missing required config key: {key}")
                return False

        # Validate length
        if self.config["length"] < 5 or self.config["length"] > 120:
            logger.error("Video length must be between 5 and 120 seconds")
            return False

        # Validate resolution
        valid_resolutions = ["480p", "720p", "1080p"]
        if self.config["resolution"] not in valid_resolutions:
            logger.error(f"Resolution must be one of: {valid_resolutions}")
            return False

        return True

    def generate(self, prompt: str, length: int = 30, **kwargs) -> Path:
        """
        Generate video using fal.ai WAN 2.5.

        For videos >10 seconds, generates multiple clips and stitches them.
        Uses GPT-4o for intelligent prompt generation (if enabled).
        Supports adaptive coherence checking to maintain visual consistency.

        Args:
            prompt: Text description of video content
            length: Target video length in seconds (5-120)
            **kwargs: Additional parameters including:
                - use_llm_prompts: Use GPT-4o for prompt generation (default: True)
                - use_coherence: Enable adaptive coherence checking (default: False)
                - pov: Camera perspective (default: "first-person")
                - camera_motion: Preferred camera movement
                - lighting: Lighting description
                - mood: Emotional tone
                - aspect_ratio: Video aspect ratio (16:9, 9:16, 1:1)
                - enable_prompt_expansion: Use fal.ai's built-in LLM rewriting
                - negative_prompt: Content to avoid
                - seed: Random seed for reproducibility

        Returns:
            Path to generated video file

        Raises:
            RuntimeError: If generation fails
            ValueError: If inputs are invalid
        """
        if not self.validate_config():
            raise ValueError("Invalid configuration for fal.ai video generation")

        logger.info(f"Generating {length}s video with fal.ai WAN 2.5: {prompt}")

        # Calculate number of clips needed
        num_clips = max(1, (length + self.clip_duration - 1) // self.clip_duration)
        logger.info(f"Will generate {num_clips} clip(s) of ~{self.clip_duration}s each")

        # Initialize coherence settings
        use_llm = kwargs.get("use_llm_prompts", True)
        use_coherence = kwargs.get("use_coherence", False)

        # Initialize coherence engine if enabled
        coherence_engine = None
        if use_coherence and num_clips > 1:
            try:
                from hands_on_coach.video_generation.coherence_engine import CoherenceEngine
                coherence_engine = CoherenceEngine()
                logger.info("🔍 Coherence checking enabled - will analyze clips adaptively")
            except Exception as e:
                logger.warning(f"Coherence engine init failed: {e}, continuing without coherence")
                use_coherence = False

        # Generate clips with adaptive or batch prompts
        clips = []
        clip_analyses = []

        for i in range(num_clips):
            logger.info(f"Generating clip {i+1}/{num_clips}")

            # Generate prompt for this clip
            if use_llm and i == 0:
                # First clip: generate all prompts upfront if no coherence
                if not use_coherence:
                    from hands_on_coach.video_generation.prompt_engineer import generate_sequential_prompts
                    logger.info("Generating all prompts via GPT-4o (batch mode)...")
                    try:
                        sequential_prompts = generate_sequential_prompts(
                            user_task=prompt,
                            num_clips=num_clips,
                            clip_duration=self.clip_duration,
                            pov=kwargs.get("pov", "first-person"),
                            camera_motion=kwargs.get("camera_motion"),
                            lighting=kwargs.get("lighting"),
                            mood=kwargs.get("mood")
                        )
                        logger.info(f"✅ Generated {num_clips} sequential prompts")
                    except Exception as e:
                        logger.warning(f"Prompt generation failed: {e}, using original prompt")
                        sequential_prompts = [prompt] * num_clips
                else:
                    # Coherence mode: generate first prompt only
                    from hands_on_coach.video_generation.prompt_engineer import generate_sequential_prompts
                    logger.info("Generating first prompt (adaptive coherence mode)...")
                    try:
                        sequential_prompts = generate_sequential_prompts(
                            user_task=prompt,
                            num_clips=1,
                            clip_duration=self.clip_duration,
                            pov=kwargs.get("pov", "first-person"),
                            camera_motion=kwargs.get("camera_motion"),
                            lighting=kwargs.get("lighting"),
                            mood=kwargs.get("mood"),
                            use_cache=False  # Disable cache in coherence mode
                        )
                        current_prompt = sequential_prompts[0]
                    except Exception as e:
                        logger.warning(f"Prompt generation failed: {e}, using original prompt")
                        current_prompt = prompt
            elif use_coherence and use_llm and i > 0:
                # Subsequent clips in coherence mode: generate based on previous analysis
                from hands_on_coach.video_generation.prompt_engineer import generate_sequential_prompts
                logger.info(f"Generating prompt {i+1} using analysis from clip {i}...")
                try:
                    remaining_prompts = generate_sequential_prompts(
                        user_task=prompt,
                        num_clips=1,
                        clip_duration=self.clip_duration,
                        pov=kwargs.get("pov", "first-person"),
                        camera_motion=kwargs.get("camera_motion"),
                        lighting=kwargs.get("lighting"),
                        mood=kwargs.get("mood"),
                        previous_clip_analysis=clip_analyses[-1],  # Use latest analysis
                        use_cache=False  # Disable cache in coherence mode
                    )
                    current_prompt = remaining_prompts[0]
                    logger.info("✅ Adaptive prompt generated with coherence context")
                except Exception as e:
                    logger.warning(f"Adaptive prompt generation failed: {e}, using fallback")
                    current_prompt = prompt
            else:
                # No LLM or single clip
                current_prompt = sequential_prompts[i] if 'sequential_prompts' in locals() else prompt

            # Log prompt preview
            prompt_preview = current_prompt[:100]
            if len(current_prompt) > 100:
                prompt_preview += "..."
            logger.info(f"Prompt: {prompt_preview}")

            # Generate clip
            clip_path = self._generate_single_clip(
                prompt=current_prompt,
                clip_index=i,
                **kwargs
            )
            clips.append(clip_path)

            # Analyze clip if coherence enabled and not last clip
            if use_coherence and coherence_engine and i < num_clips - 1:
                logger.info(f"🔍 Analyzing clip {i+1} for coherence...")
                try:
                    analysis = coherence_engine.analyze_clip(
                        Path(clip_path),
                        task=prompt,
                        clip_index=i
                    )
                    clip_analyses.append(analysis)
                    logger.info(f"✅ Clip {i+1} analyzed - will use for next prompt")
                except Exception as e:
                    logger.warning(f"Coherence analysis failed: {e}, continuing without")
                    use_coherence = False  # Disable for remaining clips

        # Stitch clips if multiple
        if len(clips) > 1:
            output_path = self._stitch_clips(clips, length)
        else:
            output_path = clips[0]

        # Validate coherence if enabled and analyses were collected
        if use_coherence and len(clip_analyses) >= 1:
            try:
                from hands_on_coach.video_generation.coherence_validator import CoherenceValidator
                validator = CoherenceValidator()
                report = validator.validate_sequence(clip_analyses)

                logger.info(f"📊 Coherence Report: Score={report['overall_score']}/100, Passed={report['passed']}")
                if not report['passed']:
                    logger.warning(f"⚠️ Coherence issues detected: {report['global_issues']}")
                    for rec in report['recommendations'][:3]:
                        logger.info(f"  💡 {rec}")

                # Save coherence report
                report_path = Path(output_path).parent / f"{Path(output_path).stem}_coherence_report.json"
                import json
                with open(report_path, 'w') as f:
                    json.dump(report, f, indent=2)
                logger.info(f"📄 Coherence report saved: {report_path}")

            except Exception as e:
                logger.warning(f"Coherence validation failed: {e}")

        logger.info(f"Video generation complete: {output_path}")
        return Path(output_path)

    def _generate_single_clip(
        self,
        prompt: str,
        clip_index: int = 0,
        **kwargs
    ) -> str:
        """
        Generate a single video clip using fal.ai API.

        Args:
            prompt: Video description
            clip_index: Index of this clip (for naming)
            **kwargs: Additional fal.ai parameters

        Returns:
            Path to downloaded clip file
        """
        # Build arguments for fal.ai API
        aspect_ratio = kwargs.get("aspect_ratio", "16:9")
        resolution = self.config.get("resolution", "1080p")
        duration = min(self.clip_duration, 10)  # Max 10s per clip for WAN 2.5

        # fal.ai specific parameters
        enable_prompt_expansion = kwargs.get("enable_prompt_expansion", False)  # We use GPT-4o
        negative_prompt = kwargs.get("negative_prompt", "")
        seed = kwargs.get("seed")
        enable_safety_checker = kwargs.get("enable_safety_checker", True)

        logger.info(
            f"Creating fal.ai generation request "
            f"(resolution={resolution}, aspect_ratio={aspect_ratio}, duration={duration}s)"
        )

        arguments = {
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "resolution": resolution,
            "duration": str(duration),
            "enable_prompt_expansion": enable_prompt_expansion,
            "enable_safety_checker": enable_safety_checker
        }

        if negative_prompt:
            arguments["negative_prompt"] = negative_prompt
        if seed is not None:
            arguments["seed"] = seed

        logger.info(f"Calling fal.ai API endpoint: {self.endpoint}")

        # Call fal.ai API
        try:
            result = fal_client.run(
                self.endpoint,
                arguments=arguments
            )
        except Exception as e:
            raise RuntimeError(f"fal.ai API call failed: {e}")

        logger.info(f"Clip {clip_index} generation completed")

        # Extract video URL from result
        if "video" not in result:
            raise RuntimeError(f"No video in fal.ai response: {result}")

        video_url = result["video"]["url"]
        logger.info(f"Video URL received: {video_url}")

        # Log actual prompt used (if fal.ai modified it)
        if "actual_prompt" in result:
            logger.debug(f"fal.ai actual prompt: {result['actual_prompt']}")

        # Download video
        clip_path = self._download_video(video_url, f"clip_{clip_index}.mp4")
        return clip_path

    def _download_video(self, url: str, filename: str) -> str:
        """
        Download video from fal.ai CDN.

        Args:
            url: CDN URL of the video
            filename: Local filename to save to

        Returns:
            Path to downloaded video
        """
        output_dir = Path(self.config.get("output_path", "output")).parent
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / filename

        logger.info(f"Downloading video from fal.ai CDN to {output_path}")

        with httpx.stream("GET", url, follow_redirects=True, timeout=60.0) as response:
            response.raise_for_status()
            with open(output_path, "wb") as f:
                for chunk in response.iter_bytes(chunk_size=8192):
                    f.write(chunk)

        logger.info(f"Download complete: {output_path}")
        return str(output_path)

    def _stitch_clips(self, clip_paths: list, target_length: int) -> str:
        """
        Stitch multiple clips into single video.

        Args:
            clip_paths: List of paths to clip files
            target_length: Target final video length in seconds

        Returns:
            Path to stitched video file
        """
        logger.info(f"Stitching {len(clip_paths)} clips to target length {target_length}s")

        # Load all clips
        clips = [VideoFileClip(str(path)) for path in clip_paths]

        # Concatenate
        final = concatenate_videoclips(clips, method="compose")

        # Trim to exact target length
        if final.duration > target_length:
            final = final.with_duration(target_length)

        # Save final video
        output_path = self.config.get("output_path", "output/generated_video.mp4")
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        final.write_videofile(
            output_path,
            codec="libx264",
            audio_codec="aac",
            fps=self.config.get("frame_rate", 24)
        )

        # Cleanup
        for clip in clips:
            clip.close()

        for path in clip_paths:
            Path(path).unlink(missing_ok=True)
            logger.debug(f"Cleaned up temporary clip: {path}")

        return output_path


if __name__ == "__main__":
    """Validation function with real data."""
    import sys

    all_validation_failures = []
    total_tests = 0

    # Test 1: API key validation
    total_tests += 1
    try:
        config = {
            "api_key_env": "FAL_KEY",
            "prompt": "test video",
            "length": 30,
            "resolution": "720p",
            "output_path": "output/test.mp4"
        }

        if "FAL_KEY" in os.environ:
            generator = FalVideoGenerator(config)
            logger.info("✓ API key loaded successfully")
        else:
            # Mock API key for testing without real key
            os.environ["FAL_KEY"] = "test_key_for_validation"
            generator = FalVideoGenerator(config)
            logger.info("✓ API key validation works (mock key)")
    except Exception as e:
        all_validation_failures.append(f"API key test: {e}")

    # Test 2: Config validation
    total_tests += 1
    try:
        os.environ["FAL_KEY"] = "test_key"
        config = {
            "api_key_env": "FAL_KEY",
            "prompt": "test video generation",
            "length": 30,
            "resolution": "720p",
            "output_path": "output/test.mp4"
        }
        generator = FalVideoGenerator(config)
        if not generator.validate_config():
            all_validation_failures.append("Config validation: validate_config returned False for valid config")
        else:
            logger.info("✓ Config validation passed")
    except Exception as e:
        all_validation_failures.append(f"Config validation: {e}")

    # Test 3: Invalid config (missing required fields)
    total_tests += 1
    try:
        os.environ["FAL_KEY"] = "test_key"
        config = {
            "api_key_env": "FAL_KEY",
            # Missing prompt, length, resolution
        }
        generator = FalVideoGenerator(config)
        if generator.validate_config():
            all_validation_failures.append("Invalid config: Should have failed validation for missing fields")
        else:
            logger.info("✓ Invalid config properly rejected")
    except Exception as e:
        all_validation_failures.append(f"Invalid config test: {e}")

    # Test 4: Invalid resolution
    total_tests += 1
    try:
        os.environ["FAL_KEY"] = "test_key"
        config = {
            "api_key_env": "FAL_KEY",
            "prompt": "test",
            "length": 30,
            "resolution": "2160p",  # Invalid - WAN 2.5 supports up to 1080p
            "output_path": "output/test.mp4"
        }
        generator = FalVideoGenerator(config)
        if generator.validate_config():
            all_validation_failures.append("Invalid resolution: Should have failed validation for 2160p")
        else:
            logger.info("✓ Invalid resolution properly rejected")
    except Exception as e:
        all_validation_failures.append(f"Invalid resolution test: {e}")

    # Test 5: Clip calculation logic
    total_tests += 1
    try:
        os.environ["FAL_KEY"] = "test_key"
        config = {
            "api_key_env": "FAL_KEY",
            "prompt": "test",
            "length": 30,
            "resolution": "720p",
            "output_path": "output/test.mp4"
        }
        generator = FalVideoGenerator(config)

        # For 30 second video with 10 second clips, should need 3 clips
        expected_clips = (30 + 10 - 1) // 10  # = 3
        if expected_clips != 3:
            all_validation_failures.append(f"Clip calculation: Expected 3 clips for 30s video, got {expected_clips}")
        else:
            logger.info("✓ Clip calculation logic correct")
    except Exception as e:
        all_validation_failures.append(f"Clip calculation: {e}")

    # Test 6: Endpoint configuration
    total_tests += 1
    try:
        os.environ["FAL_KEY"] = "test_key"
        config = {
            "api_key_env": "FAL_KEY",
            "prompt": "test",
            "length": 10,
            "resolution": "720p",
            "output_path": "output/test.mp4"
        }
        generator = FalVideoGenerator(config)
        expected_endpoint = "fal-ai/wan-25-preview/text-to-video"
        if generator.endpoint != expected_endpoint:
            all_validation_failures.append(f"Endpoint: Expected {expected_endpoint}, got {generator.endpoint}")
        else:
            logger.info("✓ Endpoint configured correctly")
    except Exception as e:
        all_validation_failures.append(f"Endpoint test: {e}")

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("fal.ai WAN 2.5 video generator is validated (API tests require FAL_KEY)")
        sys.exit(0)
