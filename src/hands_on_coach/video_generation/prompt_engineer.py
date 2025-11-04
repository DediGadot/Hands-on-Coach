"""
Prompt Engineering Module for Luma AI Video Generation

Uses GPT-4o to transform generic task descriptions into cinematic,
first-person POV video prompts optimized for Luma Dream Machine.

Documentation:
- OpenAI API: https://platform.openai.com/docs
- GPT-4o Models: https://platform.openai.com/docs/models/gpt-4o

Sample Usage:
    from hands_on_coach.video_generation.prompt_engineer import generate_sequential_prompts

    prompts = generate_sequential_prompts(
        user_task="fixing bicycle chain",
        num_clips=4,
        pov="first-person",
        lighting="soft workshop lighting"
    )
    # Returns: ["camera: dolly forward, First-person POV: ...", ...]

Expected Output:
    List of 4 unique, optimized prompts for Luma API
"""

from openai import OpenAI
import os
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from loguru import logger

# Initialize OpenAI client
client = None

def _get_client() -> OpenAI:
    """Lazy initialization of OpenAI client"""
    global client
    if client is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.warning("OPENAI_API_KEY not found, GPT-4o features will be disabled")
            return None
        client = OpenAI(api_key=api_key)
    return client

# System prompt for GPT-4o
LUMA_PROMPT_SYSTEM = """You are an expert prompt engineer for Luma AI Dream Machine video generation.

Your task: Transform user descriptions into cinematic, first-person POV video prompts optimized for Luma's ray-2 model.

REQUIREMENTS:
1. First-Person POV: All prompts must show viewer's hands performing actions
2. Sequential: For multi-clip videos, each prompt shows next step (no repetition)
3. Camera Motion: Use Luma's motion syntax: "camera: [motion]" where motion = zoom in, pan across, dolly shot, tilt, static, etc.
4. Lighting: Specify lighting for consistency: "soft morning light," "warm workshop glow," etc.
5. Temporal Markers: Use "Beginning:" "Continuing:" "Building on:" "Final step:"
6. Luma Syntax: Start with camera directive, then POV, then action

LUMA CAMERA MOTIONS (choose appropriate):
- zoom in / zoom out
- pan left / pan right / pan across
- tilt up / tilt down
- dolly forward / dolly backward
- orbit around
- static (no motion)
- slow push in / pull back

FORMAT PER CLIP (8 seconds each):
camera: [motion], First-person POV: [hands doing specific action], [environment/objects], [lighting], [temporal position]

EXAMPLE INPUT:
Task: "fixing bicycle chain"
Clips: 4 (30 seconds)

EXAMPLE OUTPUT:
{
  "clip_1": "camera: establishing dolly forward, First-person POV: hands reaching toward bicycle rear wheel with chain visible at derailleur, garage workshop with tools on bench, soft morning light, beginning chain repair",

  "clip_2": "camera: slow zoom in, First-person POV: hands using chain tool to separate quick-release link, continuing from previous clip, focused on chain mechanism detail, methodical repair process",

  "clip_3": "camera: static medium shot, First-person POV: hands threading new chain through derailleur pulleys and around cassette sprockets, building on previous installation step, workshop ambient lighting",

  "clip_4": "camera: close-up detail, First-person POV: hands connecting master link on new chain and testing tension by rotating pedals, final step of repair, satisfaction of completed work"
}

CRITICAL TEMPORAL PROGRESSION RULES:
- BREAK DOWN the task into DISTINCT PHYSICAL STEPS (e.g., "chopping" → "throwing into pan" → "stirring")
- Each clip must show a DIFFERENT action that happens AFTER the previous one
- For cooking: separate prep steps (chopping) from cooking steps (adding to heat) from finishing steps (plating)
- For assembly: separate layout steps from connection steps from testing steps
- NEVER use vague progression like "continuing the action" - specify WHAT ACTION is happening
- Think: "What specific thing do the hands do in THIS step that's different from the last?"
- Example progression: "chopping vegetables" → "hands tossing chopped vegetables into hot wok" → "hands stirring ingredients with spatula"

IMPORTANT:
- NEVER repeat the same action across clips
- ALWAYS maintain first-person perspective
- EACH clip must show progression from previous
- USE specific camera motions (not generic "showing")
- INCLUDE environmental details for immersion
- EMPHASIZE the specific action difference in each clip
"""

# Cache directory
CACHE_DIR = Path("cache/prompts")
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def generate_sequential_prompts(
    user_task: str,
    num_clips: int = 4,
    clip_duration: int = 8,
    pov: str = "first-person",
    camera_motion: Optional[str] = None,
    lighting: Optional[str] = None,
    mood: Optional[str] = None,
    temperature: float = 0.7,
    use_cache: bool = True,
    previous_clip_analysis: Optional[Dict[str, Any]] = None
) -> List[str]:
    """
    Generate sequential first-person POV prompts via GPT-4o.

    Args:
        user_task: User's description of the task (e.g., "fixing bicycle chain")
        num_clips: Number of clips to generate prompts for (default 4)
        clip_duration: Duration of each clip in seconds (default 8)
        pov: Camera perspective (default "first-person")
        camera_motion: Preferred camera movement (optional)
        lighting: Lighting description (optional)
        mood: Emotional tone (optional)
        temperature: GPT-4o creativity level (0.7 = balanced)
        use_cache: Whether to use cached prompts if available
        previous_clip_analysis: Analysis from previous clip for coherence (optional)

    Returns:
        List of num_clips enhanced prompts ready for Luma API

    Raises:
        ValueError: If inputs are invalid
        RuntimeError: If GPT-4o fails and fallback also fails
    """

    # Validate inputs
    if not user_task or not user_task.strip():
        raise ValueError("user_task cannot be empty")

    if num_clips < 1 or num_clips > 20:
        raise ValueError("num_clips must be between 1 and 20")

    # Check cache first
    if use_cache:
        cached = get_cached_prompts(user_task, num_clips, pov)
        if cached:
            logger.info(f"Using cached prompts for: {user_task}")
            return cached

    # Try GPT-4o first
    client_instance = _get_client()
    if client_instance:
        try:
            prompts = _generate_with_gpt4o(
                client_instance,
                user_task,
                num_clips,
                clip_duration,
                pov,
                camera_motion,
                lighting,
                mood,
                temperature,
                previous_clip_analysis
            )

            # Validate quality
            if validate_prompt_quality(prompts):
                logger.info(f"✅ Generated {num_clips} sequential prompts via GPT-4o")

                # Cache for future use
                if use_cache:
                    cache_prompts(user_task, num_clips, prompts, pov)

                return prompts
            else:
                logger.warning("Prompts failed validation, using fallback")

        except Exception as e:
            logger.error(f"GPT-4o error: {e}, falling back to templates")

    # Fallback to rule-based templates
    logger.info("Using fallback template-based prompts")
    return fallback_to_templates(user_task, num_clips, pov, camera_motion, lighting)


def _generate_with_gpt4o(
    client_instance: OpenAI,
    user_task: str,
    num_clips: int,
    clip_duration: int,
    pov: str,
    camera_motion: Optional[str],
    lighting: Optional[str],
    mood: Optional[str],
    temperature: float,
    previous_clip_analysis: Optional[Dict[str, Any]] = None
) -> List[str]:
    """Generate prompts using GPT-4o API"""

    # Build coherence context if previous clip analysis provided
    coherence_context = ""
    if previous_clip_analysis:
        env = previous_clip_analysis.get("environment", {})
        objects = previous_clip_analysis.get("objects", {})
        action = previous_clip_analysis.get("action", {})
        anchors = previous_clip_analysis.get("visual_anchors", [])

        coherence_context = f"""
CRITICAL - MAINTAIN VISUAL COHERENCE:
Previous clip analysis shows:
- Setting: {env.get('setting', 'unknown')}
- Lighting: {env.get('lighting', 'unknown')}
- Objects: {objects.get('descriptive_details', 'unknown')}
- Visual Anchors: {', '.join(anchors[:5])}
- Action ended with: {action.get('ending_state', 'unknown')}

ALL PROMPTS MUST maintain these visual elements while progressing the action forward.
The next clip MUST continue from where the previous ended, in the SAME environment.
"""

    # Build user prompt
    user_prompt = f"""
Generate {num_clips} sequential first-person POV video prompts for Luma AI Dream Machine.

Task Description: {user_task}
Video Length: {num_clips * clip_duration} seconds ({num_clips} clips × {clip_duration}s each)

{coherence_context}
Perspective: {pov}
{f"Camera Motion Preference: {camera_motion}" if camera_motion else ""}
{f"Lighting: {lighting}" if lighting else ""}
{f"Mood: {mood}" if mood else ""}

Requirements:
- First-person perspective (viewer's hands visible)
- Each clip shows next logical step
- No repetition of actions
- Include camera motion directives
- Specify lighting/atmosphere
- Use temporal progression markers

Output as JSON with keys: clip_1, clip_2, clip_3, ..., clip_{num_clips}
"""

    # Call GPT-4o
    logger.debug(f"Calling GPT-4o for {num_clips} prompts...")
    response = client_instance.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": LUMA_PROMPT_SYSTEM},
            {"role": "user", "content": user_prompt}
        ],
        temperature=temperature,
        response_format={"type": "json_object"}
    )

    # Parse response
    prompts_dict = json.loads(response.choices[0].message.content)
    prompts = [prompts_dict[f"clip_{i+1}"] for i in range(num_clips)]

    return prompts


def validate_prompt_quality(prompts: List[str]) -> bool:
    """
    Validate GPT-4o generated prompts meet requirements.

    Checks:
    - All prompts contain "First-person POV:"
    - All prompts contain camera directives
    - No two prompts are identical
    - All prompts have reasonable length (50-300 chars)

    Args:
        prompts: List of generated prompts

    Returns:
        True if all prompts pass validation
    """

    if not prompts or len(prompts) == 0:
        logger.warning("No prompts to validate")
        return False

    for i, prompt in enumerate(prompts):
        # Check 1: POV declaration
        if "First-person POV:" not in prompt and "first-person" not in prompt.lower():
            logger.warning(f"Clip {i+1} missing first-person POV declaration")
            return False

        # Check 2: Camera directive
        if "camera:" not in prompt.lower():
            logger.warning(f"Clip {i+1} missing camera directive")
            return False

        # Check 3: Length
        if not (50 <= len(prompt) <= 500):
            logger.warning(f"Clip {i+1} prompt length invalid: {len(prompt)} chars")
            return False

    # Check 4: Uniqueness (no exact duplicates)
    unique_prompts = set(prompts)
    if len(unique_prompts) != len(prompts):
        logger.warning("Duplicate prompts detected")
        return False

    logger.debug("All prompts passed quality validation")
    return True


def fallback_to_templates(
    user_task: str,
    num_clips: int,
    pov: str = "first-person",
    camera_motion: Optional[str] = None,
    lighting: Optional[str] = "natural light"
) -> List[str]:
    """
    Rule-based fallback if GPT-4o unavailable.

    Generates simple sequential prompts using templates.

    Args:
        user_task: Task description
        num_clips: Number of clips needed
        pov: Camera perspective
        camera_motion: Camera motion preference
        lighting: Lighting description

    Returns:
        List of template-based prompts
    """

    # Default camera motions sequence
    default_motions = ["dolly forward", "zoom in", "static", "close-up"]

    # Temporal markers
    temporal_markers = [
        "beginning",
        "continuing from previous",
        "building on previous step",
        "final step"
    ]

    prompts = []
    for i in range(num_clips):
        motion = camera_motion if camera_motion else default_motions[i % len(default_motions)]
        temporal = temporal_markers[min(i, len(temporal_markers) - 1)]

        # Simple template
        prompt = (
            f"camera: {motion}, "
            f"First-person POV: hands working on {user_task}, "
            f"{temporal}, "
            f"{lighting}"
        )
        prompts.append(prompt)

    logger.info(f"Generated {num_clips} fallback prompts")
    return prompts


def get_cached_prompts(
    user_task: str,
    num_clips: int,
    pov: str
) -> Optional[List[str]]:
    """
    Check if prompts for this task are cached.

    Args:
        user_task: Task description
        num_clips: Number of clips
        pov: Camera perspective

    Returns:
        Cached prompts if found, None otherwise
    """

    cache_key = hashlib.md5(
        f"{user_task}_{num_clips}_{pov}".encode()
    ).hexdigest()

    cache_file = CACHE_DIR / f"{cache_key}.json"

    if cache_file.exists():
        try:
            with open(cache_file) as f:
                data = json.load(f)
                return data.get("prompts")
        except Exception as e:
            logger.warning(f"Failed to load cached prompts: {e}")
            return None

    return None


def cache_prompts(
    user_task: str,
    num_clips: int,
    prompts: List[str],
    pov: str
):
    """
    Save prompts to cache.

    Args:
        user_task: Task description
        num_clips: Number of clips
        prompts: Generated prompts
        pov: Camera perspective
    """

    cache_key = hashlib.md5(
        f"{user_task}_{num_clips}_{pov}".encode()
    ).hexdigest()

    cache_file = CACHE_DIR / f"{cache_key}.json"

    try:
        with open(cache_file, 'w') as f:
            json.dump({
                "task": user_task,
                "num_clips": num_clips,
                "pov": pov,
                "prompts": prompts,
                "timestamp": datetime.now().isoformat()
            }, f, indent=2)

        logger.debug(f"Cached prompts for: {user_task}")
    except Exception as e:
        logger.warning(f"Failed to cache prompts: {e}")


if __name__ == "__main__":
    """Validation function with real data"""
    import sys

    all_validation_failures = []
    total_tests = 0

    # Test 1: Fallback template generation (no API key needed)
    total_tests += 1
    try:
        prompts = fallback_to_templates(
            user_task="fixing bicycle chain",
            num_clips=4,
            pov="first-person"
        )

        if len(prompts) != 4:
            all_validation_failures.append(f"Fallback test: Expected 4 prompts, got {len(prompts)}")
        elif not all("First-person POV:" in p for p in prompts):
            all_validation_failures.append("Fallback test: Not all prompts have first-person POV")
        elif not all("camera:" in p for p in prompts):
            all_validation_failures.append("Fallback test: Not all prompts have camera directive")
        else:
            logger.info("✓ Fallback template generation works")
    except Exception as e:
        all_validation_failures.append(f"Fallback test: {e}")

    # Test 2: Prompt validation
    total_tests += 1
    try:
        good_prompts = [
            "camera: dolly forward, First-person POV: hands reaching for tools, workshop setting, soft light, beginning",
            "camera: zoom in, First-person POV: hands using wrench, continuing work, natural light",
            "camera: static, First-person POV: hands assembling parts, building on previous, warm glow",
            "camera: close-up, First-person POV: hands testing result, final step, bright light"
        ]

        if not validate_prompt_quality(good_prompts):
            all_validation_failures.append("Validation test: Good prompts failed validation")
        else:
            logger.info("✓ Prompt validation works correctly")
    except Exception as e:
        all_validation_failures.append(f"Validation test: {e}")

    # Test 3: Validation catches bad prompts
    total_tests += 1
    try:
        bad_prompts = [
            "A person fixing a bike",  # Missing camera, POV
            "Some generic description",
            "Another bad prompt"
        ]

        if validate_prompt_quality(bad_prompts):
            all_validation_failures.append("Validation test: Bad prompts should have failed validation")
        else:
            logger.info("✓ Validation correctly rejects bad prompts")
    except Exception as e:
        all_validation_failures.append(f"Validation rejection test: {e}")

    # Test 4: Cache operations
    total_tests += 1
    try:
        test_prompts = ["prompt 1", "prompt 2", "prompt 3"]
        cache_prompts("test_task", 3, test_prompts, "first-person")

        retrieved = get_cached_prompts("test_task", 3, "first-person")
        if retrieved != test_prompts:
            all_validation_failures.append(f"Cache test: Expected {test_prompts}, got {retrieved}")
        else:
            logger.info("✓ Cache operations work correctly")
    except Exception as e:
        all_validation_failures.append(f"Cache test: {e}")

    # Test 5: GPT-4o integration (only if API key available)
    total_tests += 1
    if os.getenv("OPENAI_API_KEY"):
        try:
            prompts = generate_sequential_prompts(
                user_task="tying shoelaces",
                num_clips=2,
                clip_duration=5
            )

            if len(prompts) != 2:
                all_validation_failures.append(f"GPT-4o test: Expected 2 prompts, got {len(prompts)}")
            elif not validate_prompt_quality(prompts):
                all_validation_failures.append("GPT-4o test: Generated prompts failed validation")
            else:
                logger.info("✓ GPT-4o integration works")
                logger.info(f"  Sample prompt: {prompts[0][:100]}...")
        except Exception as e:
            all_validation_failures.append(f"GPT-4o test: {e}")
    else:
        logger.info("⊘ GPT-4o test skipped (no OPENAI_API_KEY)")
        total_tests -= 1  # Don't count skipped test

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("Prompt engineer module is validated and ready for use")
        sys.exit(0)
