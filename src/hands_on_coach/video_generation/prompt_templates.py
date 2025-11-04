"""
Prompt Templates and Constants for Video Generation

Provides fallback templates and configuration constants for prompt engineering
when GPT-4o is unavailable or disabled.

Documentation:
- Luma AI Camera Motions: https://docs.lumalabs.ai/docs/video-generation
- Luma Dream Machine: https://lumalabs.ai/dream-machine

Sample Usage:
    from hands_on_coach.video_generation.prompt_templates import CAMERA_MOTIONS, LIGHTING_PRESETS

    motion = CAMERA_MOTIONS["zoom"]
    lighting = LIGHTING_PRESETS["workshop"]
    # Use in prompt: f"camera: {motion}, {lighting}"

Expected Output:
    Constants and template strings for consistent prompt generation
"""

from typing import Dict, List

# Camera motion directives supported by Luma Dream Machine
CAMERA_MOTIONS: Dict[str, str] = {
    "static": "static",
    "zoom_in": "zoom in",
    "zoom_out": "zoom out",
    "pan_left": "pan left",
    "pan_right": "pan right",
    "pan_across": "pan across",
    "tilt_up": "tilt up",
    "tilt_down": "tilt down",
    "dolly_forward": "dolly forward",
    "dolly_backward": "dolly backward",
    "orbit": "orbit around",
    "slow_push": "slow push in",
    "pull_back": "pull back",
    "establishing": "establishing dolly forward",
    "close_up": "close-up detail",
}

# Default camera motion sequence for multi-clip videos
DEFAULT_MOTION_SEQUENCE: List[str] = [
    "establishing dolly forward",  # Clip 1: Introduction
    "slow zoom in",                 # Clip 2: Focus on action
    "static",                       # Clip 3: Steady work
    "close-up detail"               # Clip 4: Completion
]

# Lighting presets for consistent atmosphere
LIGHTING_PRESETS: Dict[str, str] = {
    "natural": "natural daylight",
    "morning": "soft morning light",
    "workshop": "warm workshop glow",
    "kitchen": "bright kitchen lighting",
    "garage": "fluorescent garage lighting",
    "outdoor": "natural outdoor light",
    "golden_hour": "golden hour sunlight",
    "ambient": "soft ambient lighting",
    "focused": "focused task lighting",
    "studio": "professional studio lighting"
}

# POV declaration prefix
POV_PREFIX: str = "First-person POV:"

# Temporal progression markers for sequential clips
TEMPORAL_MARKERS: List[str] = [
    "beginning",
    "continuing from previous",
    "building on previous step",
    "final step"
]

# Extended temporal markers for longer videos (5+ clips)
EXTENDED_TEMPORAL_MARKERS: List[str] = [
    "starting with",
    "continuing from previous",
    "proceeding to next step",
    "building on previous",
    "advancing to",
    "nearing completion",
    "final step",
    "completing"
]

# Task category templates
FALLBACK_TEMPLATES: Dict[str, str] = {
    "repair": (
        "camera: {motion}, {pov} hands working on {task}, "
        "{tool_or_part}, {environment}, {lighting}, {temporal}"
    ),
    "cooking": (
        "camera: {motion}, {pov} hands {action} ingredients, "
        "kitchen countertop, {lighting}, {temporal}"
    ),
    "assembly": (
        "camera: {motion}, {pov} hands assembling {object}, "
        "workspace with parts visible, {lighting}, {temporal}"
    ),
    "crafting": (
        "camera: {motion}, {pov} hands working on {project}, "
        "craft table with supplies, {lighting}, {temporal}"
    ),
    "maintenance": (
        "camera: {motion}, {pov} hands maintaining {item}, "
        "work area with tools, {lighting}, {temporal}"
    ),
    "generic": (
        "camera: {motion}, {pov} hands performing {task}, "
        "{environment}, {lighting}, {temporal}"
    )
}

# Action verbs for different task types
ACTION_VERBS: Dict[str, List[str]] = {
    "repair": [
        "examining",
        "loosening bolts on",
        "removing damaged",
        "installing new",
        "tightening connections on",
        "testing repaired"
    ],
    "cooking": [
        "preparing",
        "mixing",
        "chopping",
        "combining",
        "stirring",
        "plating"
    ],
    "assembly": [
        "identifying parts for",
        "aligning components of",
        "fastening pieces of",
        "securing connections on",
        "adjusting",
        "completing"
    ],
    "crafting": [
        "measuring materials for",
        "cutting pieces for",
        "joining elements of",
        "shaping",
        "finishing",
        "inspecting completed"
    ]
}

# Environment descriptions by category
ENVIRONMENTS: Dict[str, str] = {
    "repair": "garage workshop with tools on workbench",
    "cooking": "kitchen countertop with ingredients nearby",
    "assembly": "workspace with parts organized",
    "crafting": "craft table with supplies visible",
    "maintenance": "work area with maintenance equipment",
    "generic": "clean work surface"
}

# Common objects to mention for immersion
COMMON_OBJECTS: Dict[str, List[str]] = {
    "repair": ["wrench", "screwdriver", "parts", "mechanism", "fasteners"],
    "cooking": ["knife", "bowl", "ingredients", "utensils", "cutting board"],
    "assembly": ["components", "screws", "instructions", "parts", "tools"],
    "crafting": ["materials", "adhesive", "measuring tools", "supplies", "project base"]
}


def get_camera_motion(index: int, total_clips: int) -> str:
    """
    Get appropriate camera motion for clip at given index.

    Args:
        index: 0-based clip index
        total_clips: Total number of clips

    Returns:
        Camera motion directive string
    """
    if total_clips == 1:
        return CAMERA_MOTIONS["static"]

    if index == 0:
        return CAMERA_MOTIONS["establishing"]
    elif index == total_clips - 1:
        return CAMERA_MOTIONS["close_up"]
    elif index == 1:
        return CAMERA_MOTIONS["zoom_in"]
    else:
        return CAMERA_MOTIONS["static"]


def get_temporal_marker(index: int, total_clips: int) -> str:
    """
    Get appropriate temporal progression marker.

    Args:
        index: 0-based clip index
        total_clips: Total number of clips

    Returns:
        Temporal marker string
    """
    markers = EXTENDED_TEMPORAL_MARKERS if total_clips > 4 else TEMPORAL_MARKERS

    if index >= len(markers):
        return markers[-1]  # Use last marker for overflow

    return markers[index]


def get_template_for_task(task_description: str) -> str:
    """
    Select appropriate template based on task description.

    Args:
        task_description: User's task description

    Returns:
        Template string with placeholders
    """
    task_lower = task_description.lower()

    # Check for task category keywords
    if any(word in task_lower for word in ["repair", "fix", "replace", "chain"]):
        return FALLBACK_TEMPLATES["repair"]
    elif any(word in task_lower for word in ["cook", "recipe", "food", "kitchen", "pasta"]):
        return FALLBACK_TEMPLATES["cooking"]
    elif any(word in task_lower for word in ["assemble", "build", "construct", "furniture"]):
        return FALLBACK_TEMPLATES["assembly"]
    elif any(word in task_lower for word in ["craft", "make", "create", "art"]):
        return FALLBACK_TEMPLATES["crafting"]
    elif any(word in task_lower for word in ["maintain", "clean", "service"]):
        return FALLBACK_TEMPLATES["maintenance"]
    else:
        return FALLBACK_TEMPLATES["generic"]


def build_fallback_prompt(
    task: str,
    clip_index: int,
    total_clips: int,
    pov: str = "first-person",
    lighting: str = "natural light"
) -> str:
    """
    Build a complete fallback prompt using templates.

    Args:
        task: Task description
        clip_index: 0-based index of this clip
        total_clips: Total number of clips
        pov: Camera perspective
        lighting: Lighting description

    Returns:
        Complete prompt string ready for Luma API
    """
    # Get components
    motion = get_camera_motion(clip_index, total_clips)
    temporal = get_temporal_marker(clip_index, total_clips)
    template = get_template_for_task(task)

    # Build prompt
    prompt = template.format(
        motion=motion,
        pov=POV_PREFIX,
        task=task,
        action="working on",
        object=task,
        tool_or_part="tools and parts visible",
        environment=ENVIRONMENTS.get("generic", "workspace"),
        project=task,
        item=task,
        lighting=lighting,
        temporal=temporal
    )

    return prompt


if __name__ == "__main__":
    """Validation function with real data"""
    import sys

    all_validation_failures = []
    total_tests = 0

    # Test 1: Camera motion selection
    total_tests += 1
    try:
        motion1 = get_camera_motion(0, 4)  # First clip
        motion_last = get_camera_motion(3, 4)  # Last clip

        if motion1 != "establishing dolly forward":
            all_validation_failures.append(f"Camera motion test: Expected 'establishing dolly forward' for first clip, got '{motion1}'")
        elif motion_last != "close-up detail":
            all_validation_failures.append(f"Camera motion test: Expected 'close-up detail' for last clip, got '{motion_last}'")
        else:
            print("✓ Camera motion selection works")
    except Exception as e:
        all_validation_failures.append(f"Camera motion test: {e}")

    # Test 2: Temporal marker selection
    total_tests += 1
    try:
        temporal1 = get_temporal_marker(0, 4)
        temporal2 = get_temporal_marker(1, 4)
        temporal_last = get_temporal_marker(3, 4)

        if temporal1 != "beginning":
            all_validation_failures.append(f"Temporal marker test: Expected 'beginning' for first clip, got '{temporal1}'")
        elif temporal_last != "final step":
            all_validation_failures.append(f"Temporal marker test: Expected 'final step' for last clip, got '{temporal_last}'")
        else:
            print("✓ Temporal marker selection works")
    except Exception as e:
        all_validation_failures.append(f"Temporal marker test: {e}")

    # Test 3: Template selection by task type
    total_tests += 1
    try:
        repair_template = get_template_for_task("fixing bicycle chain")
        cooking_template = get_template_for_task("making pasta")
        assembly_template = get_template_for_task("assembling desk")
        generic_template = get_template_for_task("unknown task")

        # Check that different task types return different templates
        # and that generic is used for unknown tasks
        templates_unique = len(set([repair_template, cooking_template, assembly_template])) == 3
        generic_used = generic_template == FALLBACK_TEMPLATES["generic"]

        if templates_unique and generic_used:
            print("✓ Template selection distinguishes task types")
        else:
            all_validation_failures.append(f"Template selection test: Unique={templates_unique}, Generic={generic_used}")
    except Exception as e:
        all_validation_failures.append(f"Template selection test: {e}")

    # Test 4: Complete fallback prompt generation
    total_tests += 1
    try:
        prompt = build_fallback_prompt(
            task="fixing bicycle chain",
            clip_index=0,
            total_clips=4,
            pov="first-person",
            lighting="soft workshop lighting"
        )

        if "First-person POV:" not in prompt:
            all_validation_failures.append(f"Fallback prompt test: Missing POV declaration in: {prompt}")
        elif "camera:" not in prompt.lower():
            all_validation_failures.append(f"Fallback prompt test: Missing camera directive in: {prompt}")
        elif len(prompt) < 50:
            all_validation_failures.append(f"Fallback prompt test: Prompt too short ({len(prompt)} chars): {prompt}")
        else:
            print("✓ Complete fallback prompt generation works")
            print(f"  Sample: {prompt[:100]}...")
    except Exception as e:
        all_validation_failures.append(f"Fallback prompt test: {e}")

    # Test 5: Sequential prompt generation (multiple clips)
    total_tests += 1
    try:
        prompts = []
        for i in range(4):
            prompt = build_fallback_prompt(
                task="making pasta",
                clip_index=i,
                total_clips=4
            )
            prompts.append(prompt)

        # Check uniqueness
        unique_prompts = set(prompts)
        if len(unique_prompts) != 4:
            all_validation_failures.append(f"Sequential prompts test: Expected 4 unique prompts, got {len(unique_prompts)}")
        elif not all("First-person POV:" in p for p in prompts):
            all_validation_failures.append("Sequential prompts test: Not all prompts have POV")
        else:
            print("✓ Sequential prompt generation produces unique prompts")
    except Exception as e:
        all_validation_failures.append(f"Sequential prompts test: {e}")

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("Prompt templates module is validated and ready for use")
        sys.exit(0)
