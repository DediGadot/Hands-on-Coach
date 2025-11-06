"""
Configuration Models for Hands-On Coach AR Visualization Pipeline

This module defines Pydantic models for type-safe configuration validation across
the entire pipeline. All configuration files are validated against these models
before being used by the system.

Documentation:
- Pydantic: https://docs.pydantic.dev/

Sample Usage:
    from hands_on_coach.config_models import VideoGenConfig, PipelineConfig

    # Create a video generation config
    config = VideoGenConfig(
        api="luma",
        prompt="Person fixing bicycle chain",
        length=30,
        resolution="720p"
    )

    # Validate will happen automatically
    print(config.model_dump())

Expected Output:
    {
        'api': 'luma',
        'prompt': 'Person fixing bicycle chain',
        'length': 30,
        'resolution': '720p',
        'frame_rate': 24,
        'output_path': 'output/generated_video.mp4',
        'api_key_env': 'VIDEO_GEN_API_KEY'
    }
"""

from typing import Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class VideoGenConfig(BaseModel):
    """
    Configuration for video generation.

    Attributes:
        api: Video generation API provider (luma, runway, veo, fal)
        prompt: Text prompt describing the instructional video
        length: Target video length in seconds (5-120)
        resolution: Output video resolution (720p or 1080p)
        frame_rate: Frames per second (24-60)
        output_path: Path to save generated video
        api_key_env: Environment variable name for API key
    """

    api: Literal["luma", "runway", "veo", "fal"] = Field(
        default="luma",
        description="Video generation API provider"
    )
    prompt: str = Field(
        ...,
        min_length=10,
        description="Text prompt describing the instructional video"
    )
    length: int = Field(
        default=30,
        ge=5,
        le=120,
        description="Target video length in seconds"
    )
    resolution: Literal["720p", "1080p"] = Field(
        default="720p",
        description="Output video resolution"
    )
    frame_rate: int = Field(
        default=24,
        ge=24,
        le=60,
        description="Frames per second"
    )
    output_path: str = Field(
        default="output/generated_video.mp4",
        description="Path to save generated video"
    )
    api_key_env: str = Field(
        default="VIDEO_GEN_API_KEY",
        description="Environment variable name for API key"
    )

    # NEW: Prompt Engineering Fields
    pov: Literal["first-person", "third-person", "overhead", "side-view"] = Field(
        default="first-person",
        description="Camera perspective for video generation"
    )

    use_llm_prompts: bool = Field(
        default=True,
        description="Use GPT-4o for intelligent prompt generation"
    )

    camera_motion: Optional[str] = Field(
        default=None,
        description="Preferred camera movement (e.g., 'zoom in', 'dolly forward')"
    )

    lighting: Optional[str] = Field(
        default="natural light",
        description="Lighting description for atmosphere consistency"
    )

    mood: Optional[str] = Field(
        default="focused and clear",
        description="Emotional tone of the video"
    )

    action_sequence: Optional[List[str]] = Field(
        default=None,
        description="Optional manual breakdown of actions per clip"
    )

    @field_validator("pov")
    @classmethod
    def validate_pov(cls, v: str) -> str:
        """Validate POV field."""
        valid_povs = ["first-person", "third-person", "overhead", "side-view"]
        if v not in valid_povs:
            raise ValueError(f"Invalid POV: {v}. Must be one of {valid_povs}")
        return v

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        """Ensure prompt is not just whitespace."""
        if not v.strip():
            raise ValueError("Prompt cannot be empty or only whitespace")
        return v.strip()


class VLMConfig(BaseModel):
    """
    Configuration for VLM (Vision Language Model) analysis.

    Attributes:
        api: VLM API provider (gemini, claude, twelve_labs)
        model: Specific model version
        analysis_frame_rate: Frames to analyze per second (for frame-based VLMs)
        instruction_format: How to structure instruction output
        include_regions: Include spatial region coordinates in analysis
        output_path: Path to save instruction JSON
        api_key_env: Environment variable name for API key
    """

    api: Literal["gemini", "claude", "twelve_labs"] = Field(
        default="gemini",
        description="VLM API provider"
    )
    model: str = Field(
        default="gemini-2.0-flash-exp",
        description="Specific model version"
    )
    analysis_frame_rate: int = Field(
        default=1,
        ge=1,
        le=30,
        description="Frames to analyze per second (for frame-based VLMs)"
    )
    instruction_format: Literal["per_second", "per_step", "continuous"] = Field(
        default="per_second",
        description="How to structure instruction output"
    )
    include_regions: bool = Field(
        default=True,
        description="Include spatial region coordinates in analysis"
    )
    output_path: str = Field(
        default="output/instructions.json",
        description="Path to save instruction JSON"
    )
    api_key_env: str = Field(
        default="VLM_API_KEY",
        description="Environment variable name for API key"
    )


class AnnotationConfig(BaseModel):
    """
    Configuration for video annotation.

    Attributes:
        method: Annotation method (sam2, opencv, roboflow)
        highlight_style: How to highlight regions (bounding_box, mask, outline)
        colors: Color mapping for different instruction steps (hex codes)
        text_overlay: Add instruction text overlay
        text_position: Position of instruction text (top, bottom, center)
        text_size: Font size for instruction text (12-72)
        opacity: Opacity of highlights (0.0-1.0)
        output_path: Path to save annotated video
    """

    method: Literal["sam2", "opencv", "roboflow"] = Field(
        default="opencv",
        description="Annotation method"
    )
    highlight_style: Literal["bounding_box", "mask", "outline"] = Field(
        default="bounding_box",
        description="How to highlight regions"
    )
    colors: Dict[str, str] = Field(
        default_factory=lambda: {
            "step_1": "#FF0000",  # Red
            "step_2": "#00FF00",  # Green
            "step_3": "#0000FF",  # Blue
            "step_4": "#FFFF00",  # Yellow
            "step_5": "#FF00FF",  # Magenta
            "default": "#FFFFFF"  # White
        },
        description="Color mapping for different instruction steps (hex codes)"
    )
    text_overlay: bool = Field(
        default=True,
        description="Add instruction text overlay"
    )
    text_position: Literal["top", "bottom", "center"] = Field(
        default="bottom",
        description="Position of instruction text"
    )
    text_size: int = Field(
        default=24,
        ge=12,
        le=72,
        description="Font size for instruction text"
    )
    opacity: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Opacity of highlights (0=transparent, 1=opaque)"
    )
    output_path: str = Field(
        default="output/annotated_video.mp4",
        description="Path to save annotated video"
    )

    @field_validator("colors")
    @classmethod
    def validate_hex_colors(cls, v: Dict[str, str]) -> Dict[str, str]:
        """Validate that all colors are valid hex codes."""
        import re
        hex_pattern = re.compile(r'^#[0-9A-Fa-f]{6}$')

        for key, color in v.items():
            if not hex_pattern.match(color):
                raise ValueError(
                    f"Invalid hex color for '{key}': {color}. "
                    f"Must be in format #RRGGBB (e.g., #FF0000)"
                )
        return v


class ARAnnotationConfig(BaseModel):
    """
    AR-style annotation configuration.

    Configures the new annotation pipeline with MediaPipe hands,
    YOLO detection, ByteTrack tracking, interpolation, and AR rendering.

    Attributes:
        # Detection Settings
        use_mediapipe_hands: Enable MediaPipe hand tracking
        mediapipe_confidence: MediaPipe detection confidence threshold
        use_yolo_detection: Enable YOLO object detection
        yolo_model_size: YOLO model size (nano, small, medium)
        yolo_confidence_threshold: YOLO detection confidence threshold
        allowed_classes: COCO classes to detect

        # Tracking Settings
        use_byte_track: Enable ByteTrack multi-object tracking
        track_thresh: ByteTrack high confidence threshold
        match_thresh: ByteTrack IoU matching threshold
        max_occlusion_frames: Max frames to keep track during occlusion

        # Interpolation Settings
        interpolation_method: Interpolation method (linear, spline, kalman)
        smoothing_window: Temporal smoothing window size
        keyframe_threshold: Min change for keyframe detection

        # AR Rendering Settings
        overlay_style: AR overlay style
        animation_speed: Animation speed multiplier
        glow_intensity: Glow effect intensity
        feather_radius: Gaussian blur radius for feathered edges
        show_motion_trails: Show object motion trails
        trail_length: Motion trail length in frames

        # Semantic Colors
        hand_color: Hand highlight color (hex)
        tool_color: Tool highlight color (hex)
        part_color: Part highlight color (hex)
        motion_trail_color: Motion trail color (hex)

        # Text Overlay Settings
        text_font_size: Text font size multiplier
        text_color: Text color (hex)
        text_bg_color: Text background color with alpha (hex)

        # Performance Settings
        process_every_n_frames: Process every Nth frame
        max_fps: Maximum output FPS
        output_path: Path to save annotated video
    """

    # Detection Settings
    use_mediapipe_hands: bool = Field(
        default=True,
        description="Enable MediaPipe hand tracking"
    )
    mediapipe_confidence: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="MediaPipe detection confidence threshold"
    )

    use_yolo_detection: bool = Field(
        default=True,
        description="Enable YOLO object detection"
    )
    yolo_model_size: str = Field(
        default="nano",
        description="YOLO model size: nano, small, medium"
    )
    yolo_confidence_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="YOLO detection confidence threshold"
    )
    allowed_classes: List[str] = Field(
        default_factory=lambda: [
            "person", "bicycle", "car", "motorcycle",
            "bottle", "cup", "bowl", "scissors"
        ],
        description="COCO classes to detect"
    )

    # Tracking Settings
    use_byte_track: bool = Field(
        default=True,
        description="Enable ByteTrack multi-object tracking"
    )
    track_thresh: float = Field(
        default=0.5,
        description="ByteTrack high confidence threshold"
    )
    match_thresh: float = Field(
        default=0.8,
        description="ByteTrack IoU matching threshold"
    )
    max_occlusion_frames: int = Field(
        default=10,
        description="Max frames to keep track during occlusion"
    )

    # Interpolation Settings
    interpolation_method: str = Field(
        default="spline",
        description="Interpolation method: linear, spline, kalman"
    )
    smoothing_window: int = Field(
        default=5,
        ge=1,
        le=30,
        description="Temporal smoothing window size"
    )
    keyframe_threshold: float = Field(
        default=0.1,
        ge=0.0,
        le=1.0,
        description="Min change for keyframe detection"
    )

    # AR Rendering Settings
    overlay_style: str = Field(
        default="glowing_outline",
        description="AR overlay style: glowing_outline, smooth_mask, animated"
    )
    animation_speed: float = Field(
        default=1.0,
        ge=0.1,
        le=5.0,
        description="Animation speed multiplier"
    )
    glow_intensity: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Glow effect intensity"
    )
    feather_radius: int = Field(
        default=5,
        ge=0,
        le=20,
        description="Gaussian blur radius for feathered edges"
    )
    show_motion_trails: bool = Field(
        default=True,
        description="Show object motion trails"
    )
    trail_length: int = Field(
        default=30,
        ge=5,
        le=100,
        description="Motion trail length in frames"
    )

    # Semantic Colors
    hand_color: str = Field(
        default="#00BFFF",
        description="Hand highlight color (Deep Sky Blue)"
    )
    tool_color: str = Field(
        default="#00FF7F",
        description="Tool highlight color (Spring Green)"
    )
    part_color: str = Field(
        default="#FF6347",
        description="Part highlight color (Tomato Red)"
    )
    motion_trail_color: str = Field(
        default="#FFD700",
        description="Motion trail color (Gold)"
    )

    # Text Overlay Settings
    text_font_size: float = Field(
        default=0.7,
        ge=0.3,
        le=2.0,
        description="Text font size multiplier"
    )
    text_color: str = Field(
        default="#FFFFFF",
        description="Text color (White)"
    )
    text_bg_color: Optional[str] = Field(
        default="#000000AA",
        description="Text background color with alpha (Semi-transparent Black)"
    )

    # Performance Settings
    process_every_n_frames: int = Field(
        default=1,
        ge=1,
        le=5,
        description="Process every Nth frame (1=all frames, 2=half speed)"
    )
    max_fps: int = Field(
        default=30,
        ge=10,
        le=60,
        description="Maximum output FPS"
    )
    output_path: str = Field(
        default="output/ar_annotated_video.mp4",
        description="Path to save annotated video"
    )

    @field_validator("yolo_model_size")
    @classmethod
    def validate_model_size(cls, v: str) -> str:
        """Validate YOLO model size."""
        allowed = ["nano", "small", "medium"]
        if v not in allowed:
            raise ValueError(f"Model size must be one of {allowed}")
        return v

    @field_validator("interpolation_method")
    @classmethod
    def validate_interpolation(cls, v: str) -> str:
        """Validate interpolation method."""
        allowed = ["linear", "spline", "kalman"]
        if v not in allowed:
            raise ValueError(f"Interpolation method must be one of {allowed}")
        return v

    @field_validator("overlay_style")
    @classmethod
    def validate_overlay_style(cls, v: str) -> str:
        """Validate overlay style."""
        allowed = ["glowing_outline", "smooth_mask", "animated"]
        if v not in allowed:
            raise ValueError(f"Overlay style must be one of {allowed}")
        return v

    @field_validator("hand_color", "tool_color", "part_color", "motion_trail_color", "text_color")
    @classmethod
    def validate_hex_color(cls, v: str) -> str:
        """Validate hex color format."""
        import re
        hex_pattern = re.compile(r'^#[0-9A-Fa-f]{6}$')
        if not hex_pattern.match(v):
            raise ValueError(
                f"Invalid hex color: {v}. Must be in format #RRGGBB (e.g., #FF0000)"
            )
        return v

    @field_validator("text_bg_color")
    @classmethod
    def validate_hex_color_alpha(cls, v: Optional[str]) -> Optional[str]:
        """Validate hex color with optional alpha."""
        if v is None:
            return v
        import re
        hex_pattern = re.compile(r'^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$')
        if not hex_pattern.match(v):
            raise ValueError(
                f"Invalid hex color: {v}. Must be in format #RRGGBB or #RRGGBBAA"
            )
        return v


class UseCaseConfig(BaseModel):
    """
    Metadata for specific use case.

    Attributes:
        name: Use case name (e.g., 'bike_repair')
        category: Use case category (repair, cooking, assembly, exercise)
        description: Detailed use case description
        expected_duration: Expected video duration in seconds
    """

    name: str = Field(
        ...,
        description="Use case name (e.g., 'bike_repair')"
    )
    category: Literal["repair", "cooking", "assembly", "exercise"] = Field(
        ...,
        description="Use case category"
    )
    description: str = Field(
        ...,
        description="Detailed use case description"
    )
    expected_duration: int = Field(
        default=30,
        ge=5,
        description="Expected video duration in seconds"
    )


class PipelineConfig(BaseModel):
    """
    Complete pipeline configuration combining all stages.

    Attributes:
        use_case: Use case metadata
        video_gen: Video generation configuration
        vlm: VLM analysis configuration
        annotation: Video annotation configuration
    """

    use_case: UseCaseConfig
    video_gen: VideoGenConfig
    vlm: VLMConfig
    annotation: AnnotationConfig

    @field_validator("video_gen")
    @classmethod
    def validate_video_gen(cls, v: VideoGenConfig) -> VideoGenConfig:
        """Ensure video generation config is valid."""
        if v.length < 5:
            raise ValueError("Video length must be at least 5 seconds")
        return v


if __name__ == "__main__":
    """Validation function with real data."""
    import sys
    from pydantic import ValidationError

    all_validation_failures = []
    total_tests = 0

    # Test 1: Valid VideoGenConfig
    total_tests += 1
    try:
        config = VideoGenConfig(
            api="luma",
            prompt="Person fixing bicycle chain step by step",
            length=30,
            resolution="720p",
            frame_rate=24
        )
        dumped = config.model_dump()
        if dumped["api"] != "luma":
            all_validation_failures.append(f"VideoGenConfig: Expected api='luma', got {dumped['api']}")
        if dumped["length"] != 30:
            all_validation_failures.append(f"VideoGenConfig: Expected length=30, got {dumped['length']}")
    except Exception as e:
        all_validation_failures.append(f"VideoGenConfig valid: {e}")

    # Test 2: Invalid VideoGenConfig (length too short)
    total_tests += 1
    try:
        VideoGenConfig(
            api="luma",
            prompt="Test",
            length=2,  # Too short (< 5)
            resolution="720p"
        )
        all_validation_failures.append("VideoGenConfig invalid length: Should have raised ValidationError")
    except ValidationError:
        pass  # Expected
    except Exception as e:
        all_validation_failures.append(f"VideoGenConfig invalid length: Unexpected error: {e}")

    # Test 3: Invalid VideoGenConfig (prompt too short)
    total_tests += 1
    try:
        VideoGenConfig(
            api="luma",
            prompt="Short",  # Less than 10 characters
            length=30,
            resolution="720p"
        )
        all_validation_failures.append("VideoGenConfig short prompt: Should have raised ValidationError")
    except ValidationError:
        pass  # Expected
    except Exception as e:
        all_validation_failures.append(f"VideoGenConfig short prompt: Unexpected error: {e}")

    # Test 4: Invalid VideoGenConfig (empty prompt)
    total_tests += 1
    try:
        VideoGenConfig(
            api="luma",
            prompt="          ",  # Only whitespace
            length=30,
            resolution="720p"
        )
        all_validation_failures.append("VideoGenConfig empty prompt: Should have raised ValidationError")
    except ValidationError:
        pass  # Expected
    except Exception as e:
        all_validation_failures.append(f"VideoGenConfig empty prompt: Unexpected error: {e}")

    # Test 5: Valid VLMConfig
    total_tests += 1
    try:
        config = VLMConfig(
            api="gemini",
            model="gemini-2.0-flash-exp",
            analysis_frame_rate=1,
            instruction_format="per_second",
            include_regions=True
        )
        dumped = config.model_dump()
        if dumped["api"] != "gemini":
            all_validation_failures.append(f"VLMConfig: Expected api='gemini', got {dumped['api']}")
    except Exception as e:
        all_validation_failures.append(f"VLMConfig valid: {e}")

    # Test 6: Valid AnnotationConfig
    total_tests += 1
    try:
        config = AnnotationConfig(
            method="opencv",
            highlight_style="bounding_box",
            text_overlay=True,
            text_position="bottom"
        )
        dumped = config.model_dump()
        if dumped["method"] != "opencv":
            all_validation_failures.append(f"AnnotationConfig: Expected method='opencv', got {dumped['method']}")

        # Verify default colors are set
        if "step_1" not in dumped["colors"]:
            all_validation_failures.append("AnnotationConfig: Default colors not set")
    except Exception as e:
        all_validation_failures.append(f"AnnotationConfig valid: {e}")

    # Test 7: Invalid AnnotationConfig (invalid hex color)
    total_tests += 1
    try:
        AnnotationConfig(
            method="opencv",
            colors={"step_1": "red"}  # Invalid hex format
        )
        all_validation_failures.append("AnnotationConfig invalid color: Should have raised ValidationError")
    except ValidationError:
        pass  # Expected
    except Exception as e:
        all_validation_failures.append(f"AnnotationConfig invalid color: Unexpected error: {e}")

    # Test 8: Valid UseCaseConfig
    total_tests += 1
    try:
        config = UseCaseConfig(
            name="bike_repair",
            category="repair",
            description="Bicycle chain repair tutorial",
            expected_duration=30
        )
        dumped = config.model_dump()
        if dumped["name"] != "bike_repair":
            all_validation_failures.append(f"UseCaseConfig: Expected name='bike_repair', got {dumped['name']}")
    except Exception as e:
        all_validation_failures.append(f"UseCaseConfig valid: {e}")

    # Test 9: Valid PipelineConfig
    total_tests += 1
    try:
        config = PipelineConfig(
            use_case=UseCaseConfig(
                name="test_case",
                category="repair",
                description="Test use case",
                expected_duration=30
            ),
            video_gen=VideoGenConfig(
                api="luma",
                prompt="Test prompt for video generation",
                length=30
            ),
            vlm=VLMConfig(
                api="gemini",
                model="gemini-2.0-flash-exp"
            ),
            annotation=AnnotationConfig(
                method="opencv"
            )
        )
        dumped = config.model_dump()
        if dumped["use_case"]["name"] != "test_case":
            all_validation_failures.append(f"PipelineConfig: Expected use_case.name='test_case'")
    except Exception as e:
        all_validation_failures.append(f"PipelineConfig valid: {e}")

    # Test 10: Invalid PipelineConfig (video_gen validator)
    total_tests += 1
    try:
        PipelineConfig(
            use_case=UseCaseConfig(
                name="test_case",
                category="repair",
                description="Test",
                expected_duration=30
            ),
            video_gen=VideoGenConfig(
                api="luma",
                prompt="Test prompt",
                length=3  # Too short
            ),
            vlm=VLMConfig(api="gemini"),
            annotation=AnnotationConfig(method="opencv")
        )
        all_validation_failures.append("PipelineConfig invalid video_gen: Should have raised ValidationError")
    except ValidationError:
        pass  # Expected
    except Exception as e:
        all_validation_failures.append(f"PipelineConfig invalid video_gen: Unexpected error: {e}")

    # Test 11: Valid ARAnnotationConfig
    total_tests += 1
    try:
        config = ARAnnotationConfig(
            use_mediapipe_hands=True,
            use_yolo_detection=True,
            yolo_model_size="nano",
            interpolation_method="spline",
            overlay_style="glowing_outline"
        )
        dumped = config.model_dump()
        if dumped["yolo_model_size"] != "nano":
            all_validation_failures.append(f"ARAnnotationConfig: Expected yolo_model_size='nano', got {dumped['yolo_model_size']}")
        if dumped["interpolation_method"] != "spline":
            all_validation_failures.append(f"ARAnnotationConfig: Expected interpolation_method='spline'")
    except Exception as e:
        all_validation_failures.append(f"ARAnnotationConfig valid: {e}")

    # Test 12: Invalid ARAnnotationConfig (invalid model size)
    total_tests += 1
    try:
        ARAnnotationConfig(yolo_model_size="large")  # Invalid
        all_validation_failures.append("ARAnnotationConfig invalid model: Should have raised ValidationError")
    except ValidationError:
        pass  # Expected
    except Exception as e:
        all_validation_failures.append(f"ARAnnotationConfig invalid model: Unexpected error: {e}")

    # Test 13: Invalid ARAnnotationConfig (invalid hex color)
    total_tests += 1
    try:
        ARAnnotationConfig(hand_color="blue")  # Invalid hex format
        all_validation_failures.append("ARAnnotationConfig invalid color: Should have raised ValidationError")
    except ValidationError:
        pass  # Expected
    except Exception as e:
        all_validation_failures.append(f"ARAnnotationConfig invalid color: Unexpected error: {e}")

    # Test 14: Valid ARAnnotationConfig (hex color with alpha)
    total_tests += 1
    try:
        config = ARAnnotationConfig(text_bg_color="#000000AA")
        dumped = config.model_dump()
        if dumped["text_bg_color"] != "#000000AA":
            all_validation_failures.append("ARAnnotationConfig: Hex color with alpha not preserved")
    except Exception as e:
        all_validation_failures.append(f"ARAnnotationConfig hex alpha: {e}")

    # Test 15: Invalid ARAnnotationConfig (invalid interpolation method)
    total_tests += 1
    try:
        ARAnnotationConfig(interpolation_method="cubic")  # Invalid
        all_validation_failures.append("ARAnnotationConfig invalid interpolation: Should have raised ValidationError")
    except ValidationError:
        pass  # Expected
    except Exception as e:
        all_validation_failures.append(f"ARAnnotationConfig invalid interpolation: Unexpected error: {e}")

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("Pydantic config models are validated and ready for use")
        sys.exit(0)
