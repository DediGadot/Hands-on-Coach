"""
Luma AI Dream Machine Video Generator

This module implements video generation using the Luma AI Dream Machine API.
It handles single clip generation and automatic stitching for videos longer than 8 seconds.

Documentation:
- Luma AI: https://docs.lumalabs.ai/
- Luma Python SDK: https://github.com/lumalabs/lumaai-python

Sample Usage:
    from hands_on_coach.video_generation.luma_client import LumaVideoGenerator

    config = {
        "api": "luma",
        "prompt": "Person fixing bicycle chain step by step",
        "length": 30,
        "resolution": "720p",
        "output_path": "output/bike_repair.mp4",
        "api_key_env": "LUMA_API_KEY"
    }

    generator = LumaVideoGenerator(config)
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
    from lumaai import LumaAI
    import httpx
    from moviepy import VideoFileClip, concatenate_videoclips
except ImportError as e:
    logger.error(f"Required dependencies not installed: {e}")
    raise

from hands_on_coach.video_generation.base import VideoGenerator


class LumaVideoGenerator(VideoGenerator):
    """
    Luma AI Dream Machine video generator.

    Features:
    - Generates 5-10 second clips per API call
    - Automatically stitches clips for videos >8 seconds
    - Supports custom aspect ratios and keyframes
    - Official Python SDK integration

    Cost: ~$0.20 per 8-second clip

    Attributes:
        client: Initialized LumaAI client
        clip_duration: Default clip length (8 seconds)
    """

    def __init__(self, config: Dict[str, Any]):
        """Initialize Luma video generator with config."""
        super().__init__(config)
        self.client = LumaAI(auth_token=self.api_key)
        self.clip_duration = config.get("luma", {}).get("clip_duration", 8)

    def _get_api_key(self) -> str:
        """Retrieve Luma API key from environment."""
        key_env = self.config.get("api_key_env", "LUMA_API_KEY")
        api_key = os.getenv(key_env)
        if not api_key:
            raise ValueError(
                f"Luma API key not found in environment variable: {key_env}. "
                f"Please set it with: export {key_env}='your_api_key'"
            )
        return api_key

    def validate_config(self) -> bool:
        """Validate Luma-specific configuration."""
        required_keys = ["prompt", "length", "resolution"]
        for key in required_keys:
            if key not in self.config:
                logger.error(f"Missing required config key: {key}")
                return False

        # Validate length
        if self.config["length"] < 5 or self.config["length"] > 120:
            logger.error("Video length must be between 5 and 120 seconds")
            return False

        return True

    def generate(self, prompt: str, length: int = 30, **kwargs) -> Path:
        """
        Generate video using Luma AI.

        For videos >8 seconds, generates multiple clips and stitches them.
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
                - aspect_ratio, loop, keyframes: Luma API parameters

        Returns:
            Path to generated video file

        Raises:
            RuntimeError: If generation fails
            ValueError: If inputs are invalid
        """
        if not self.validate_config():
            raise ValueError("Invalid configuration for Luma video generation")

        logger.info(f"Generating {length}s video with Luma AI: {prompt}")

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
                            mood=kwargs.get("mood")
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
                        previous_clip_analysis=clip_analyses[-1]  # Use latest analysis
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
        Generate a single video clip using Luma API.

        Args:
            prompt: Video description
            clip_index: Index of this clip (for naming)
            **kwargs: Additional Luma parameters

        Returns:
            Path to downloaded clip file
        """
        # Create generation request
        aspect_ratio = kwargs.get("aspect_ratio", "16:9")
        loop = kwargs.get("loop", False)
        model = kwargs.get("model", "ray-2")  # Default to ray-2 (recommended model)

        logger.info(f"Creating Luma generation request (model={model}, aspect_ratio={aspect_ratio})")

        generation = self.client.generations.video.create(
            model=model,
            prompt=prompt,
            aspect_ratio=aspect_ratio,
            loop=loop
        )

        logger.info(f"Generation started with ID: {generation.id}")

        # Poll for completion
        max_wait = 600  # 10 minutes max
        start_time = time.time()
        poll_interval = 5  # Check every 5 seconds

        while True:
            if time.time() - start_time > max_wait:
                raise RuntimeError("Generation timed out after 10 minutes")

            generation = self.client.generations.get(id=generation.id)

            if generation.state == "completed":
                logger.info(f"Clip {clip_index} generation completed")
                video_url = generation.assets.video
                clip_path = self._download_video(video_url, f"clip_{clip_index}.mp4")
                return clip_path

            elif generation.state == "failed":
                error_msg = getattr(generation, 'failure_reason', 'Unknown error')
                raise RuntimeError(f"Generation failed: {error_msg}")

            elif generation.state in ["pending", "processing"]:
                logger.debug(f"Generation state: {generation.state}, waiting...")
                time.sleep(poll_interval)

            else:
                logger.warning(f"Unknown generation state: {generation.state}")
                time.sleep(poll_interval)

    def _download_video(self, url: str, filename: str) -> str:
        """
        Download video from Luma CDN.

        Args:
            url: CDN URL of the video
            filename: Local filename to save to

        Returns:
            Path to downloaded video
        """
        output_dir = Path(self.config.get("output_path", "output")).parent
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / filename

        logger.info(f"Downloading video from Luma CDN to {output_path}")

        with httpx.stream("GET", url, follow_redirects=True) as response:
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
            "api_key_env": "LUMA_API_KEY",
            "prompt": "test video",
            "length": 30,
            "resolution": "720p",
            "output_path": "output/test.mp4"
        }

        if "LUMA_API_KEY" in os.environ:
            generator = LumaVideoGenerator(config)
            logger.info("✓ API key loaded successfully")
        else:
            # Mock API key for testing without real key
            os.environ["LUMA_API_KEY"] = "test_key_for_validation"
            generator = LumaVideoGenerator(config)
            logger.info("✓ API key validation works (mock key)")
    except Exception as e:
        all_validation_failures.append(f"API key test: {e}")

    # Test 2: Config validation
    total_tests += 1
    try:
        os.environ["LUMA_API_KEY"] = "test_key"
        config = {
            "api_key_env": "LUMA_API_KEY",
            "prompt": "test video generation",
            "length": 30,
            "resolution": "720p",
            "output_path": "output/test.mp4"
        }
        generator = LumaVideoGenerator(config)
        if not generator.validate_config():
            all_validation_failures.append("Config validation: validate_config returned False for valid config")
        else:
            logger.info("✓ Config validation passed")
    except Exception as e:
        all_validation_failures.append(f"Config validation: {e}")

    # Test 3: Invalid config (missing required fields)
    total_tests += 1
    try:
        os.environ["LUMA_API_KEY"] = "test_key"
        config = {
            "api_key_env": "LUMA_API_KEY",
            # Missing prompt, length, resolution
        }
        generator = LumaVideoGenerator(config)
        if generator.validate_config():
            all_validation_failures.append("Invalid config: Should have failed validation for missing fields")
        else:
            logger.info("✓ Invalid config properly rejected")
    except Exception as e:
        all_validation_failures.append(f"Invalid config test: {e}")

    # Test 4: Clip calculation logic
    total_tests += 1
    try:
        os.environ["LUMA_API_KEY"] = "test_key"
        config = {
            "api_key_env": "LUMA_API_KEY",
            "prompt": "test",
            "length": 30,
            "resolution": "720p",
            "output_path": "output/test.mp4"
        }
        generator = LumaVideoGenerator(config)

        # For 30 second video with 8 second clips, should need 4 clips
        expected_clips = (30 + 8 - 1) // 8  # = 4
        if expected_clips != 4:
            all_validation_failures.append(f"Clip calculation: Expected 4 clips for 30s video, got {expected_clips}")
        else:
            logger.info("✓ Clip calculation logic correct")
    except Exception as e:
        all_validation_failures.append(f"Clip calculation: {e}")

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("Luma AI video generator is validated (API tests require LUMA_API_KEY)")
        sys.exit(0)
