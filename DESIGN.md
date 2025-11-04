# Hands-On Coach AR Visualization Pipeline - Detailed Design

**Version:** 1.0
**Date:** 2025-11-03
**Status:** Design Phase

## Table of Contents
1. [Executive Summary](#executive-summary)
2. [System Architecture](#system-architecture)
3. [Technology Stack](#technology-stack)
4. [Module Specifications](#module-specifications)
5. [Configuration System](#configuration-system)
6. [API Integration Details](#api-integration-details)
7. [Data Flow](#data-flow)
8. [Cost Analysis](#cost-analysis)
9. [Implementation Roadmap](#implementation-roadmap)
10. [Risk Assessment](#risk-assessment)

---

## Executive Summary

### Purpose
Build a modular pipeline for creating and analyzing AR-enhanced instructional videos. The system generates coherent 30+ second training videos, analyzes them with Vision Language Models (VLMs) to produce step-by-step instructions, and annotates videos with color-coded highlights synchronized to instructions.

### Key Requirements
- **Use Cases**: Mechanical repair (bikes, cars, appliances), cooking, assembly tasks
- **Deployment**: CLI tools for each pipeline stage
- **Video Input**: AI-generated training videos only
- **Processing**: Batch processing (quality over speed)
- **Budget**: Production scale ($2000+/month)
- **Infrastructure**: Cloud APIs only (no local GPU)

### Design Principles
1. **Uber Modularity**: Every component swappable via YAML configuration
2. **CLI-First**: Each stage executable independently or composed
3. **Cloud-Native**: All processing via cloud APIs (Luma, Gemini, SAM 2)
4. **Cost-Optimized**: Default to cost-effective options, easy upgrade path
5. **Type-Safe**: Pydantic validation for all configurations
6. **Standards-Compliant**: Follow global coding standards (function-first, validation-first, uv package management)

### Success Metrics
- Generate coherent 30+ second instructional videos
- Per-second instruction generation with spatial region identification
- Accurate color-coded video annotations synchronized to instructions
- Single YAML config controls entire pipeline
- Cost per 30-second video: $0.75-$2.11

---

## System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        YAML Configuration                        │
│                    (Hydra + Pydantic Validation)                │
└────────────┬────────────────────────────────────────────────────┘
             │
             ▼
┌─────────────────────────────────────────────────────────────────┐
│                          CLI Interface                           │
│                     (Typer-based commands)                       │
│  - generate  │  - analyze  │  - annotate  │  - pipeline         │
└────┬─────────┴─────┬──────┴──────┬────────┴───────┬─────────────┘
     │               │             │                │
     ▼               ▼             ▼                ▼
┌─────────┐   ┌──────────┐   ┌──────────┐   ┌──────────────┐
│  Video  │   │   VLM    │   │  Video   │   │  Full Stack  │
│  Gen    │───│ Analysis │───│Annotation│   │   Pipeline   │
│ Module  │   │  Module  │   │  Module  │   │  (Composed)  │
└────┬────┘   └────┬─────┘   └────┬─────┘   └──────────────┘
     │             │              │
     ▼             ▼              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Cloud API Providers                         │
│  Luma AI  │  Gemini 2.0 Flash  │  SAM 2 (SageMaker)  │  Others │
└─────────────────────────────────────────────────────────────────┘
```

### Component Diagram

```
hands-on-coach/
│
├── config/                          # Hierarchical YAML configurations
│   ├── pipeline.yaml               # Main config with defaults
│   ├── video_gen/
│   │   ├── luma.yaml               # Luma AI Dream Machine
│   │   ├── runway.yaml             # Runway Gen-3/Gen-4
│   │   └── veo.yaml                # Google Veo 3.1
│   ├── vlm/
│   │   ├── gemini.yaml             # Gemini 2.0 Flash
│   │   ├── claude.yaml             # Claude 3.5 Sonnet
│   │   └── twelve_labs.yaml        # Twelve Labs Pegasus
│   └── annotation/
│       ├── sam2.yaml               # SAM 2 segmentation
│       ├── opencv.yaml             # OpenCV + MoviePy
│       └── roboflow.yaml           # Roboflow API
│
├── src/hands_on_coach/
│   ├── cli.py                      # Typer CLI commands
│   ├── config_models.py            # Pydantic validation schemas
│   │
│   ├── video_generation/           # Video Gen Module
│   │   ├── base.py                 # Abstract VideoGenerator
│   │   ├── luma_client.py          # Luma AI implementation
│   │   ├── runway_client.py        # Runway implementation
│   │   └── veo_client.py           # Google Veo implementation
│   │
│   ├── vlm_analysis/               # VLM Analysis Module
│   │   ├── base.py                 # Abstract VLMAnalyzer
│   │   ├── gemini_client.py        # Gemini implementation
│   │   ├── claude_client.py        # Claude implementation
│   │   └── instruction_parser.py   # Output normalization
│   │
│   ├── annotation/                 # Video Annotation Module
│   │   ├── base.py                 # Abstract VideoAnnotator
│   │   ├── sam2_annotator.py       # SAM 2 implementation
│   │   ├── opencv_annotator.py     # OpenCV/MoviePy implementation
│   │   └── highlight_renderer.py   # Common rendering utilities
│   │
│   └── utils/
│       ├── video_utils.py          # Video I/O, stitching, validation
│       └── logging.py              # Loguru configuration
│
├── examples/                        # Use case configurations
│   ├── bike_repair.yaml
│   ├── cooking.yaml
│   └── assembly.yaml
│
└── tests/                          # Tests mirror src/ structure
```

### Data Flow Sequence

```
1. User invokes CLI command
   ↓
2. Hydra loads YAML config → Pydantic validates
   ↓
3a. Video Generation (if generate or pipeline)
   - Load VideoGenerator based on config (Luma/Runway/Veo)
   - Generate 30+ second video (stitching if needed)
   - Save to output_path
   ↓
3b. VLM Analysis (if analyze or pipeline)
   - Load VLMAnalyzer based on config (Gemini/Claude)
   - Process video (native upload or frame extraction)
   - Generate per-second instructions with spatial regions
   - Parse and normalize output to JSON
   ↓
3c. Video Annotation (if annotate or pipeline)
   - Load VideoAnnotator based on config (SAM2/OpenCV)
   - Read instructions JSON
   - For each second:
     * Identify regions to highlight
     * Apply color-coded overlays
     * Add text instructions
   - Render final annotated video
   ↓
4. Output results with logging
```

---

## Technology Stack

### Core Dependencies

| Category | Library | Version | Purpose |
|----------|---------|---------|---------|
| **Package Management** | uv | latest | Fast Python package management |
| **Configuration** | hydra-core | ^1.3.0 | Hierarchical configuration composition |
| **Configuration** | pydantic | ^2.0.0 | Type validation and settings management |
| **Configuration** | pydantic-yaml | ^1.0.0 | YAML integration for Pydantic |
| **CLI** | typer | ^0.9.0 | Command-line interface framework |
| **Logging** | loguru | ^0.7.0 | Simplified Python logging |
| **Video Gen** | lumaai | ^0.2.0 | Luma AI Dream Machine SDK |
| **VLM** | google-generativeai | ^0.3.0 | Gemini 2.0 Flash SDK |
| **VLM** | anthropic | ^0.18.0 | Claude 3.5 Sonnet SDK (optional) |
| **Video Processing** | opencv-python | ^4.9.0 | Computer vision and annotation |
| **Video Processing** | moviepy | ^1.0.3 | Video editing and text overlays |
| **Video Processing** | ffmpeg-python | ^0.2.0 | FFmpeg wrapper for video manipulation |
| **Utilities** | python-dotenv | ^1.0.0 | Environment variable management |
| **HTTP** | httpx | ^0.26.0 | Async HTTP client for APIs |

### Cloud Service Providers

#### Primary Stack (Recommended)
1. **Video Generation**: Luma AI Dream Machine
   - Official Python SDK: `lumaai`
   - Cost: $0.60-$1.50 per 30s video
   - Repository: github.com/lumalabs/lumaai-python

2. **VLM Analysis**: Google Gemini 2.0 Flash
   - Official Python SDK: `google-generativeai`
   - Cost: <$0.01 per 30s video
   - Native video support (no frame extraction)

3. **Video Annotation**: SAM 2 + OpenCV/MoviePy
   - Initial: Self-hosted SAM 2 (open-source)
   - Scale: Amazon SageMaker deployment
   - Cost: $0.10-$0.50 per 30s video (SageMaker)

#### Alternative Providers (Swappable)
- **Video Gen**: Runway Gen-3 ($1.50/30s), Google Veo ($15-$22.50/30s)
- **VLM**: Claude 3.5 Sonnet ($0.07/30s batch), Twelve Labs Pegasus (embedding-based)
- **Annotation**: Roboflow API (managed), CVAT (self-hosted)

### Development Tools
- **Python**: 3.10+ (required for SAM 2)
- **Virtual Environment**: venv/ (project root)
- **Code Quality**: ruff (linting), mypy (type checking)
- **Testing**: pytest (when ready for formal tests)

---

## Module Specifications

### 1. Configuration Module (`config_models.py`)

#### Pydantic Models

```python
from pydantic import BaseModel, Field, field_validator
from typing import Literal, Optional, Dict, List

class VideoGenConfig(BaseModel):
    """Configuration for video generation."""
    api: Literal["luma", "runway", "veo"] = Field(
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

class VLMConfig(BaseModel):
    """Configuration for VLM analysis."""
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
    """Configuration for video annotation."""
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
        description="Color mapping for different instruction steps"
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

class UseCaseConfig(BaseModel):
    """Metadata for specific use case."""
    name: str = Field(..., description="Use case name (e.g., 'bike_repair')")
    category: Literal["repair", "cooking", "assembly", "exercise"] = Field(
        ...,
        description="Use case category"
    )
    description: str = Field(..., description="Detailed use case description")
    expected_duration: int = Field(
        default=30,
        ge=5,
        description="Expected video duration in seconds"
    )

class PipelineConfig(BaseModel):
    """Complete pipeline configuration."""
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
```

#### Hydra Configuration Structure

**config/pipeline.yaml** (Main config with defaults)
```yaml
defaults:
  - video_gen: luma
  - vlm: gemini
  - annotation: opencv
  - _self_

use_case:
  name: "default"
  category: "repair"
  description: "Default instructional video"
  expected_duration: 30

# Output directory
output_dir: "output"

# Logging
log_level: "INFO"
log_file: "logs/pipeline.log"
```

**config/video_gen/luma.yaml**
```yaml
api: "luma"
prompt: "A person fixing a bicycle chain step by step"
length: 30
resolution: "720p"
frame_rate: 24
output_path: "${output_dir}/generated_video.mp4"
api_key_env: "LUMA_API_KEY"

# Luma-specific settings
luma:
  aspect_ratio: "16:9"
  loop: false
  keyframes:
    frame0:
      type: "generation"
```

**config/vlm/gemini.yaml**
```yaml
api: "gemini"
model: "gemini-2.0-flash-exp"
analysis_frame_rate: 1
instruction_format: "per_second"
include_regions: true
output_path: "${output_dir}/instructions.json"
api_key_env: "GEMINI_API_KEY"

# Gemini-specific settings
gemini:
  temperature: 0.3
  max_output_tokens: 8192
  safety_settings:
    HARM_CATEGORY_HARASSMENT: "BLOCK_NONE"
    HARM_CATEGORY_HATE_SPEECH: "BLOCK_NONE"
```

**config/annotation/opencv.yaml**
```yaml
method: "opencv"
highlight_style: "bounding_box"
colors:
  step_1: "#FF0000"
  step_2: "#00FF00"
  step_3: "#0000FF"
  step_4: "#FFFF00"
  step_5: "#FF00FF"
  default: "#FFFFFF"
text_overlay: true
text_position: "bottom"
text_size: 24
opacity: 0.7
output_path: "${output_dir}/annotated_video.mp4"

# OpenCV-specific settings
opencv:
  line_thickness: 3
  font: "FONT_HERSHEY_SIMPLEX"
  text_color: "#FFFFFF"
  text_background: "#000000"
  text_padding: 10
```

---

### 2. Video Generation Module

#### Abstract Base Class (`video_generation/base.py`)

```python
from abc import ABC, abstractmethod
from typing import Dict, Any
from pathlib import Path

class VideoGenerator(ABC):
    """Abstract base class for video generation providers."""

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize video generator.

        Args:
            config: Provider-specific configuration
        """
        self.config = config
        self.api_key = self._get_api_key()

    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> Path:
        """
        Generate video from text prompt.

        Args:
            prompt: Text description of desired video
            **kwargs: Provider-specific parameters

        Returns:
            Path to generated video file
        """
        pass

    @abstractmethod
    def _get_api_key(self) -> str:
        """Retrieve API key from environment."""
        pass

    @abstractmethod
    def validate_config(self) -> bool:
        """Validate provider-specific configuration."""
        pass
```

#### Luma AI Implementation (`video_generation/luma_client.py`)

```python
from typing import Dict, Any, Optional
from pathlib import Path
import os
from loguru import logger
from lumaai import LumaAI

from .base import VideoGenerator

class LumaVideoGenerator(VideoGenerator):
    """
    Luma AI Dream Machine video generator.

    Documentation: https://docs.lumalabs.ai/

    Features:
    - 5-10 second clips per generation
    - Requires stitching for 30+ second videos
    - Official Python SDK support
    - Cost: ~$0.20 per 8-second clip

    Example Usage:
        generator = LumaVideoGenerator(config)
        video_path = generator.generate(
            prompt="Person fixing bicycle chain",
            length=30
        )

    Expected Output:
        Path object pointing to generated MP4 file
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.client = LumaAI(auth_token=self.api_key)

    def _get_api_key(self) -> str:
        """Retrieve Luma API key from environment."""
        key_env = self.config.get("api_key_env", "LUMA_API_KEY")
        api_key = os.getenv(key_env)
        if not api_key:
            raise ValueError(f"API key not found in environment: {key_env}")
        return api_key

    def validate_config(self) -> bool:
        """Validate Luma-specific configuration."""
        required_keys = ["prompt", "length", "resolution"]
        for key in required_keys:
            if key not in self.config:
                logger.error(f"Missing required config key: {key}")
                return False
        return True

    def generate(self, prompt: str, length: int = 30, **kwargs) -> Path:
        """
        Generate video using Luma AI.

        For videos >10 seconds, generates multiple clips and stitches them.

        Args:
            prompt: Text description of video content
            length: Target video length in seconds
            **kwargs: Additional Luma-specific parameters

        Returns:
            Path to generated video file
        """
        logger.info(f"Generating {length}s video with Luma AI: {prompt}")

        # Luma generates ~8 second clips by default
        clip_length = 8
        num_clips = (length + clip_length - 1) // clip_length

        clips = []
        for i in range(num_clips):
            logger.info(f"Generating clip {i+1}/{num_clips}")

            # Create generation request
            generation = self.client.generations.create(
                prompt=prompt,
                aspect_ratio=kwargs.get("aspect_ratio", "16:9"),
                loop=kwargs.get("loop", False)
            )

            # Poll for completion
            completed = False
            while not completed:
                generation = self.client.generations.get(id=generation.id)
                if generation.state == "completed":
                    completed = True
                    clip_path = self._download_video(
                        generation.assets.video,
                        f"clip_{i}.mp4"
                    )
                    clips.append(clip_path)
                elif generation.state == "failed":
                    raise RuntimeError(f"Generation failed: {generation.failure_reason}")

            logger.info(f"Clip {i+1} completed: {clip_path}")

        # Stitch clips together if multiple
        if len(clips) > 1:
            output_path = self._stitch_clips(clips, length)
        else:
            output_path = clips[0]

        logger.info(f"Video generation complete: {output_path}")
        return Path(output_path)

    def _download_video(self, url: str, filename: str) -> str:
        """Download video from Luma CDN."""
        import httpx

        output_dir = Path(self.config.get("output_path", "output")).parent
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / filename

        with httpx.stream("GET", url) as response:
            with open(output_path, "wb") as f:
                for chunk in response.iter_bytes():
                    f.write(chunk)

        return str(output_path)

    def _stitch_clips(self, clip_paths: list, target_length: int) -> str:
        """Stitch multiple clips into single video."""
        from moviepy.editor import VideoFileClip, concatenate_videoclips

        logger.info(f"Stitching {len(clip_paths)} clips")

        clips = [VideoFileClip(str(path)) for path in clip_paths]
        final = concatenate_videoclips(clips, method="compose")

        # Trim to exact target length
        final = final.subclip(0, min(final.duration, target_length))

        output_path = self.config.get("output_path", "output/generated_video.mp4")
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        final.write_videofile(
            output_path,
            codec="libx264",
            audio_codec="aac",
            fps=self.config.get("frame_rate", 24)
        )

        # Cleanup temporary clips
        for clip in clips:
            clip.close()
        for path in clip_paths:
            Path(path).unlink(missing_ok=True)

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
            "prompt": "test",
            "length": 30,
            "resolution": "720p"
        }
        generator = LumaVideoGenerator(config)
        logger.info("✓ API key loaded successfully")
    except ValueError as e:
        if "LUMA_API_KEY" in os.environ:
            all_validation_failures.append(f"API key test: Unexpected error: {e}")
        else:
            logger.warning("⚠ LUMA_API_KEY not set (skipping API tests)")
    except Exception as e:
        all_validation_failures.append(f"API key test: {e}")

    # Test 2: Config validation
    total_tests += 1
    config = {
        "api_key_env": "LUMA_API_KEY",
        "prompt": "test",
        "length": 30,
        "resolution": "720p"
    }
    # Mock to avoid needing API key for config validation
    os.environ["LUMA_API_KEY"] = "test_key"
    generator = LumaVideoGenerator(config)
    if not generator.validate_config():
        all_validation_failures.append("Config validation: validate_config returned False")
    else:
        logger.info("✓ Config validation passed")

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("Function is validated (API tests require LUMA_API_KEY)")
        sys.exit(0)
```

---

### 3. VLM Analysis Module

#### Abstract Base Class (`vlm_analysis/base.py`)

```python
from abc import ABC, abstractmethod
from typing import Dict, Any, List
from pathlib import Path

class VLMAnalyzer(ABC):
    """Abstract base class for VLM video analysis providers."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api_key = self._get_api_key()

    @abstractmethod
    def analyze(self, video_path: Path, **kwargs) -> List[Dict[str, Any]]:
        """
        Analyze video and generate step-by-step instructions.

        Args:
            video_path: Path to video file
            **kwargs: Provider-specific parameters

        Returns:
            List of instruction dictionaries with format:
            [
                {
                    "timestamp": 0.0,
                    "instruction": "Remove the old bicycle chain",
                    "objects": ["chain", "hand", "bike_frame"],
                    "regions": [
                        {"type": "bounding_box", "coords": [x, y, w, h]},
                        ...
                    ]
                },
                ...
            ]
        """
        pass

    @abstractmethod
    def _get_api_key(self) -> str:
        """Retrieve API key from environment."""
        pass
```

#### Gemini Implementation (`vlm_analysis/gemini_client.py`)

```python
from typing import Dict, Any, List
from pathlib import Path
import os
import json
from loguru import logger
import google.generativeai as genai

from .base import VLMAnalyzer

class GeminiVLMAnalyzer(VLMAnalyzer):
    """
    Google Gemini 2.0 Flash video analyzer.

    Documentation: https://ai.google.dev/gemini-api/docs/vision

    Features:
    - Native video input support (no frame extraction)
    - Long context window (256K tokens)
    - Cost: ~$0.10 per 1M input tokens
    - Temporal understanding

    Example Usage:
        analyzer = GeminiVLMAnalyzer(config)
        instructions = analyzer.analyze(
            video_path="bike_repair.mp4",
            instruction_format="per_second"
        )

    Expected Output:
        [
            {
                "timestamp": 0.0,
                "instruction": "Position hands on bicycle chain",
                "objects": ["hands", "chain", "bike_frame"],
                "regions": [{"type": "bounding_box", "coords": [100, 200, 150, 100]}]
            },
            ...
        ]
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(
            model_name=config.get("model", "gemini-2.0-flash-exp")
        )

    def _get_api_key(self) -> str:
        """Retrieve Gemini API key from environment."""
        key_env = self.config.get("api_key_env", "GEMINI_API_KEY")
        api_key = os.getenv(key_env)
        if not api_key:
            raise ValueError(f"API key not found in environment: {key_env}")
        return api_key

    def analyze(self, video_path: Path, **kwargs) -> List[Dict[str, Any]]:
        """
        Analyze video using Gemini 2.0 Flash.

        Args:
            video_path: Path to video file
            **kwargs: Additional parameters

        Returns:
            List of instruction dictionaries
        """
        logger.info(f"Analyzing video with Gemini: {video_path}")

        # Upload video to Gemini
        video_file = genai.upload_file(path=str(video_path))
        logger.info(f"Video uploaded: {video_file.uri}")

        # Wait for video processing
        while video_file.state.name == "PROCESSING":
            import time
            time.sleep(2)
            video_file = genai.get_file(video_file.name)

        if video_file.state.name == "FAILED":
            raise RuntimeError(f"Video processing failed: {video_file.state}")

        # Create instruction generation prompt
        prompt = self._create_analysis_prompt(
            instruction_format=kwargs.get("instruction_format", "per_second"),
            include_regions=kwargs.get("include_regions", True)
        )

        # Generate analysis
        logger.info("Generating instructions...")
        response = self.model.generate_content(
            [video_file, prompt],
            generation_config=genai.GenerationConfig(
                temperature=self.config.get("gemini", {}).get("temperature", 0.3),
                max_output_tokens=self.config.get("gemini", {}).get("max_output_tokens", 8192)
            )
        )

        # Parse response
        instructions = self._parse_response(response.text)

        logger.info(f"Analysis complete: {len(instructions)} instructions generated")

        # Save to JSON
        output_path = self.config.get("output_path", "output/instructions.json")
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(instructions, f, indent=2)

        return instructions

    def _create_analysis_prompt(
        self,
        instruction_format: str,
        include_regions: bool
    ) -> str:
        """Create structured prompt for instruction generation."""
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
        """Parse Gemini response into structured instructions."""
        try:
            # Extract JSON from response
            # Gemini sometimes wraps JSON in markdown code blocks
            text = response_text.strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.startswith("```"):
                text = text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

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
    """Validation function with real data."""
    import sys

    all_validation_failures = []
    total_tests = 0

    # Test 1: API key validation
    total_tests += 1
    try:
        config = {
            "api_key_env": "GEMINI_API_KEY",
            "model": "gemini-2.0-flash-exp"
        }
        os.environ["GEMINI_API_KEY"] = os.getenv("GEMINI_API_KEY", "test_key")
        analyzer = GeminiVLMAnalyzer(config)
        logger.info("✓ API key loaded successfully")
    except ValueError as e:
        if "GEMINI_API_KEY" in os.environ:
            all_validation_failures.append(f"API key test: Unexpected error: {e}")
        else:
            logger.warning("⚠ GEMINI_API_KEY not set (skipping API tests)")
    except Exception as e:
        all_validation_failures.append(f"API key test: {e}")

    # Test 2: Prompt generation
    total_tests += 1
    try:
        prompt = analyzer._create_analysis_prompt(
            instruction_format="per_second",
            include_regions=True
        )
        if "JSON" not in prompt or "timestamp" not in prompt:
            all_validation_failures.append("Prompt generation: Missing expected content")
        else:
            logger.info("✓ Prompt generation successful")
    except Exception as e:
        all_validation_failures.append(f"Prompt generation: {e}")

    # Test 3: Response parsing
    total_tests += 1
    try:
        sample_response = '''```json
[
  {
    "timestamp": 0.0,
    "instruction": "Test instruction",
    "objects": ["object1"],
    "regions": [{"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.2]}]
  }
]
```'''
        parsed = analyzer._parse_response(sample_response)
        if len(parsed) != 1 or parsed[0]["instruction"] != "Test instruction":
            all_validation_failures.append("Response parsing: Unexpected parse result")
        else:
            logger.info("✓ Response parsing successful")
    except Exception as e:
        all_validation_failures.append(f"Response parsing: {e}")

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("Function is validated (video analysis requires GEMINI_API_KEY and video file)")
        sys.exit(0)
```

---

### 4. Video Annotation Module

#### OpenCV Implementation (`annotation/opencv_annotator.py`)

```python
from typing import Dict, Any, List, Tuple
from pathlib import Path
import json
import cv2
import numpy as np
from loguru import logger
from moviepy.editor import VideoFileClip, TextClip, CompositeVideoClip

from .base import VideoAnnotator

class OpenCVAnnotator(VideoAnnotator):
    """
    OpenCV + MoviePy video annotator.

    Documentation:
    - OpenCV: https://docs.opencv.org/
    - MoviePy: https://zulko.github.io/moviepy/

    Features:
    - Bounding box, mask, outline highlighting
    - Color-coded regions per instruction
    - Text overlays with instruction text
    - Frame-by-frame processing

    Example Usage:
        annotator = OpenCVAnnotator(config)
        output_path = annotator.annotate(
            video_path="generated_video.mp4",
            instructions_path="instructions.json"
        )

    Expected Output:
        Path to annotated MP4 file with color-coded highlights and text overlays
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.colors = self._parse_colors(config.get("colors", {}))
        self.opacity = config.get("opacity", 0.7)
        self.text_size = config.get("text_size", 24)
        self.text_position = config.get("text_position", "bottom")
        self.highlight_style = config.get("highlight_style", "bounding_box")

    def _parse_colors(self, color_config: Dict[str, str]) -> Dict[str, Tuple[int, int, int]]:
        """Convert hex colors to BGR tuples for OpenCV."""
        colors = {}
        for key, hex_color in color_config.items():
            # Remove '#' and convert to RGB
            hex_color = hex_color.lstrip('#')
            r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
            # OpenCV uses BGR
            colors[key] = (b, g, r)
        return colors

    def annotate(
        self,
        video_path: Path,
        instructions_path: Path,
        **kwargs
    ) -> Path:
        """
        Annotate video with color-coded highlights and instructions.

        Args:
            video_path: Path to input video
            instructions_path: Path to instructions JSON
            **kwargs: Additional parameters

        Returns:
            Path to annotated video file
        """
        logger.info(f"Annotating video: {video_path}")

        # Load instructions
        with open(instructions_path, "r") as f:
            instructions = json.load(f)

        # Open video
        cap = cv2.VideoCapture(str(video_path))
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        # Create output video writer
        output_path = self.config.get("output_path", "output/annotated_video.mp4")
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))

        # Process frame by frame
        frame_idx = 0
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Get current timestamp
            timestamp = frame_idx / fps

            # Find relevant instruction for this timestamp
            instruction = self._get_instruction_at_timestamp(instructions, timestamp)

            if instruction:
                # Draw highlights
                frame = self._draw_highlights(
                    frame,
                    instruction.get("regions", []),
                    step=instruction.get("step", 1),
                    width=width,
                    height=height
                )

                # Add text overlay (will be done with MoviePy later for better quality)
                # For now, store instruction for MoviePy processing

            out.write(frame)
            frame_idx += 1

            if frame_idx % 100 == 0:
                logger.info(f"Processed {frame_idx}/{total_frames} frames")

        cap.release()
        out.release()

        # Add text overlays using MoviePy
        if self.config.get("text_overlay", True):
            logger.info("Adding text overlays...")
            output_path = self._add_text_overlays(output_path, instructions, fps)

        logger.info(f"Annotation complete: {output_path}")
        return Path(output_path)

    def _get_instruction_at_timestamp(
        self,
        instructions: List[Dict[str, Any]],
        timestamp: float
    ) -> Dict[str, Any]:
        """Find instruction for given timestamp."""
        # Find instruction with closest timestamp <= current time
        relevant = None
        for instruction in instructions:
            if instruction["timestamp"] <= timestamp:
                if not relevant or instruction["timestamp"] > relevant["timestamp"]:
                    relevant = instruction
            else:
                break

        return relevant

    def _draw_highlights(
        self,
        frame: np.ndarray,
        regions: List[Dict[str, Any]],
        step: int,
        width: int,
        height: int
    ) -> np.ndarray:
        """Draw colored highlights on frame."""
        overlay = frame.copy()

        # Get color for this step
        step_key = f"step_{step}"
        color = self.colors.get(step_key, self.colors.get("default", (255, 255, 255)))

        for region in regions:
            if region["type"] == "bounding_box":
                # Denormalize coordinates
                x_center, y_center, w, h = region["coords"]
                x1 = int((x_center - w/2) * width)
                y1 = int((y_center - h/2) * height)
                x2 = int((x_center + w/2) * width)
                y2 = int((y_center + h/2) * height)

                if self.highlight_style == "bounding_box":
                    # Draw rectangle
                    thickness = self.config.get("opencv", {}).get("line_thickness", 3)
                    cv2.rectangle(overlay, (x1, y1), (x2, y2), color, thickness)

                elif self.highlight_style == "mask":
                    # Draw filled rectangle with opacity
                    cv2.rectangle(overlay, (x1, y1), (x2, y2), color, -1)

                elif self.highlight_style == "outline":
                    # Draw thick outline
                    thickness = self.config.get("opencv", {}).get("line_thickness", 5)
                    cv2.rectangle(overlay, (x1, y1), (x2, y2), color, thickness)

        # Blend overlay with original frame
        cv2.addWeighted(overlay, self.opacity, frame, 1 - self.opacity, 0, frame)

        return frame

    def _add_text_overlays(
        self,
        video_path: str,
        instructions: List[Dict[str, Any]],
        fps: float
    ) -> str:
        """Add instruction text overlays using MoviePy."""
        from moviepy.editor import VideoFileClip, TextClip, CompositeVideoClip

        video = VideoFileClip(video_path)

        # Create text clips for each instruction
        text_clips = []
        for i, instruction in enumerate(instructions):
            start_time = instruction["timestamp"]

            # Determine end time (next instruction or end of video)
            if i < len(instructions) - 1:
                end_time = instructions[i + 1]["timestamp"]
            else:
                end_time = video.duration

            # Create text clip
            txt_clip = (
                TextClip(
                    instruction["instruction"],
                    fontsize=self.text_size,
                    color="white",
                    bg_color="black",
                    size=(video.w * 0.8, None),
                    method='caption'
                )
                .set_position((self.text_position, 0.9), relative=True)
                .set_start(start_time)
                .set_duration(end_time - start_time)
            )
            text_clips.append(txt_clip)

        # Composite video with text
        final = CompositeVideoClip([video] + text_clips)

        # Write final video
        final_path = video_path.replace(".mp4", "_final.mp4")
        final.write_videofile(
            final_path,
            codec="libx264",
            audio_codec="aac",
            fps=fps
        )

        # Cleanup
        video.close()
        Path(video_path).unlink(missing_ok=True)

        return final_path


if __name__ == "__main__":
    """Validation function with real data."""
    import sys
    import tempfile

    all_validation_failures = []
    total_tests = 0

    # Test 1: Color parsing
    total_tests += 1
    try:
        config = {
            "colors": {
                "step_1": "#FF0000",
                "step_2": "#00FF00"
            }
        }
        annotator = OpenCVAnnotator(config)
        colors = annotator._parse_colors(config["colors"])
        # Red in BGR: (0, 0, 255)
        if colors["step_1"] != (0, 0, 255):
            all_validation_failures.append(f"Color parsing: Expected (0, 0, 255), got {colors['step_1']}")
        else:
            logger.info("✓ Color parsing successful")
    except Exception as e:
        all_validation_failures.append(f"Color parsing: {e}")

    # Test 2: Instruction timestamp lookup
    total_tests += 1
    try:
        instructions = [
            {"timestamp": 0.0, "instruction": "Step 1"},
            {"timestamp": 5.0, "instruction": "Step 2"},
            {"timestamp": 10.0, "instruction": "Step 3"}
        ]
        instruction = annotator._get_instruction_at_timestamp(instructions, 7.5)
        if instruction["instruction"] != "Step 2":
            all_validation_failures.append(f"Timestamp lookup: Expected 'Step 2', got {instruction['instruction']}")
        else:
            logger.info("✓ Timestamp lookup successful")
    except Exception as e:
        all_validation_failures.append(f"Timestamp lookup: {e}")

    # Test 3: Frame highlighting (with dummy frame)
    total_tests += 1
    try:
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        regions = [
            {"type": "bounding_box", "coords": [0.5, 0.5, 0.2, 0.2]}
        ]
        highlighted = annotator._draw_highlights(frame, regions, step=1, width=640, height=480)
        if highlighted.shape != (480, 640, 3):
            all_validation_failures.append(f"Frame highlighting: Unexpected shape {highlighted.shape}")
        else:
            logger.info("✓ Frame highlighting successful")
    except Exception as e:
        all_validation_failures.append(f"Frame highlighting: {e}")

    # Final validation result
    if all_validation_failures:
        print(f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("Function is validated (full annotation requires video file and instructions)")
        sys.exit(0)
```

---

### 5. CLI Interface (`cli.py`)

```python
"""
Hands-On Coach AR Visualization Pipeline CLI

This module provides command-line interface for the three-stage pipeline:
1. Video Generation - Generate instructional videos from text prompts
2. VLM Analysis - Analyze videos to extract step-by-step instructions
3. Video Annotation - Annotate videos with color-coded highlights

Usage:
    uv run python -m hands_on_coach.cli generate --prompt "fixing bike chain"
    uv run python -m hands_on_coach.cli analyze --video output/video.mp4
    uv run python -m hands_on_coach.cli annotate --video output/video.mp4 --instructions output/instructions.json
    uv run python -m hands_on_coach.cli pipeline --config-name bike_repair

Documentation: https://github.com/yourusername/hands-on-coach
"""

import typer
from pathlib import Path
from typing import Optional
from loguru import logger
import hydra
from omegaconf import DictConfig, OmegaConf
import sys

from hands_on_coach.config_models import PipelineConfig
from hands_on_coach.video_generation.luma_client import LumaVideoGenerator
from hands_on_coach.vlm_analysis.gemini_client import GeminiVLMAnalyzer
from hands_on_coach.annotation.opencv_annotator import OpenCVAnnotator

app = typer.Typer(
    help="Hands-On Coach AR Visualization Pipeline",
    add_completion=False
)


@app.command()
def generate(
    prompt: str = typer.Argument(..., help="Text prompt describing the instructional video"),
    length: int = typer.Option(30, help="Video length in seconds"),
    output: Path = typer.Option("output/generated_video.mp4", help="Output video path"),
    api: str = typer.Option("luma", help="Video generation API (luma, runway, veo)"),
    config_path: Optional[Path] = typer.Option(None, help="Path to YAML config file")
):
    """
    Generate instructional video from text prompt.

    Example:
        uv run python -m hands_on_coach.cli generate \\
            --prompt "Person fixing bicycle chain step by step" \\
            --length 30 \\
            --output bike_repair.mp4
    """
    logger.info(f"Generating video: {prompt}")

    # Load or create config
    if config_path:
        config = OmegaConf.load(config_path)
    else:
        config = {
            "api": api,
            "prompt": prompt,
            "length": length,
            "resolution": "720p",
            "output_path": str(output)
        }

    # Select video generator
    if api == "luma":
        generator = LumaVideoGenerator(config)
    else:
        raise NotImplementedError(f"Video generator '{api}' not yet implemented")

    # Generate video
    video_path = generator.generate(prompt, length=length)

    logger.info(f"✅ Video generated: {video_path}")
    typer.echo(f"Output: {video_path}")


@app.command()
def analyze(
    video: Path = typer.Argument(..., help="Path to video file to analyze"),
    output: Path = typer.Option("output/instructions.json", help="Output instructions JSON path"),
    api: str = typer.Option("gemini", help="VLM API (gemini, claude, twelve_labs)"),
    config_path: Optional[Path] = typer.Option(None, help="Path to YAML config file")
):
    """
    Analyze video to generate step-by-step instructions.

    Example:
        uv run python -m hands_on_coach.cli analyze \\
            --video bike_repair.mp4 \\
            --output instructions.json \\
            --api gemini
    """
    if not video.exists():
        logger.error(f"Video file not found: {video}")
        raise typer.Exit(1)

    logger.info(f"Analyzing video: {video}")

    # Load or create config
    if config_path:
        config = OmegaConf.load(config_path)
    else:
        config = {
            "api": api,
            "model": "gemini-2.0-flash-exp" if api == "gemini" else "claude-3-5-sonnet",
            "output_path": str(output)
        }

    # Select VLM analyzer
    if api == "gemini":
        analyzer = GeminiVLMAnalyzer(config)
    else:
        raise NotImplementedError(f"VLM analyzer '{api}' not yet implemented")

    # Analyze video
    instructions = analyzer.analyze(video)

    logger.info(f"✅ Analysis complete: {len(instructions)} instructions")
    typer.echo(f"Output: {output}")


@app.command()
def annotate(
    video: Path = typer.Argument(..., help="Path to video file to annotate"),
    instructions: Path = typer.Argument(..., help="Path to instructions JSON file"),
    output: Path = typer.Option("output/annotated_video.mp4", help="Output annotated video path"),
    method: str = typer.Option("opencv", help="Annotation method (opencv, sam2, roboflow)"),
    config_path: Optional[Path] = typer.Option(None, help="Path to YAML config file")
):
    """
    Annotate video with color-coded highlights and instructions.

    Example:
        uv run python -m hands_on_coach.cli annotate \\
            --video bike_repair.mp4 \\
            --instructions instructions.json \\
            --output annotated.mp4 \\
            --method opencv
    """
    if not video.exists():
        logger.error(f"Video file not found: {video}")
        raise typer.Exit(1)

    if not instructions.exists():
        logger.error(f"Instructions file not found: {instructions}")
        raise typer.Exit(1)

    logger.info(f"Annotating video: {video}")

    # Load or create config
    if config_path:
        config = OmegaConf.load(config_path)
    else:
        config = {
            "method": method,
            "output_path": str(output),
            "highlight_style": "bounding_box",
            "text_overlay": True
        }

    # Select annotator
    if method == "opencv":
        annotator = OpenCVAnnotator(config)
    else:
        raise NotImplementedError(f"Annotator '{method}' not yet implemented")

    # Annotate video
    annotated_path = annotator.annotate(video, instructions)

    logger.info(f"✅ Annotation complete")
    typer.echo(f"Output: {annotated_path}")


@app.command()
def pipeline(
    config_name: str = typer.Argument(..., help="Config name (e.g., 'bike_repair')"),
    overrides: Optional[list[str]] = typer.Argument(None, help="Config overrides (key=value)")
):
    """
    Run full pipeline: generate → analyze → annotate.

    Example:
        uv run python -m hands_on_coach.cli pipeline bike_repair \\
            video_gen.api=luma vlm.api=gemini
    """
    logger.info(f"Running full pipeline: {config_name}")

    # Initialize Hydra
    with hydra.initialize(config_path="../config", version_base=None):
        # Load config with overrides
        cfg = hydra.compose(config_name=config_name, overrides=overrides or [])

        logger.info(f"Configuration loaded:")
        logger.info(OmegaConf.to_yaml(cfg))

        # Stage 1: Video Generation
        logger.info("=" * 60)
        logger.info("STAGE 1: VIDEO GENERATION")
        logger.info("=" * 60)

        video_gen_config = OmegaConf.to_container(cfg.video_gen, resolve=True)
        if cfg.video_gen.api == "luma":
            generator = LumaVideoGenerator(video_gen_config)
        else:
            raise NotImplementedError(f"Video generator '{cfg.video_gen.api}' not implemented")

        video_path = generator.generate(
            cfg.video_gen.prompt,
            length=cfg.video_gen.length
        )

        # Stage 2: VLM Analysis
        logger.info("=" * 60)
        logger.info("STAGE 2: VLM ANALYSIS")
        logger.info("=" * 60)

        vlm_config = OmegaConf.to_container(cfg.vlm, resolve=True)
        if cfg.vlm.api == "gemini":
            analyzer = GeminiVLMAnalyzer(vlm_config)
        else:
            raise NotImplementedError(f"VLM analyzer '{cfg.vlm.api}' not implemented")

        instructions = analyzer.analyze(video_path)

        # Stage 3: Video Annotation
        logger.info("=" * 60)
        logger.info("STAGE 3: VIDEO ANNOTATION")
        logger.info("=" * 60)

        annotation_config = OmegaConf.to_container(cfg.annotation, resolve=True)
        if cfg.annotation.method == "opencv":
            annotator = OpenCVAnnotator(annotation_config)
        else:
            raise NotImplementedError(f"Annotator '{cfg.annotation.method}' not implemented")

        annotated_path = annotator.annotate(
            video_path,
            Path(vlm_config["output_path"])
        )

        # Final summary
        logger.info("=" * 60)
        logger.info("PIPELINE COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Generated video: {video_path}")
        logger.info(f"Instructions: {vlm_config['output_path']}")
        logger.info(f"Annotated video: {annotated_path}")

        typer.echo("\n✅ Pipeline complete!")
        typer.echo(f"Final output: {annotated_path}")


if __name__ == "__main__":
    app()
```

---

## Data Flow

### Stage 1: Video Generation
```
User Input (YAML Config)
  ├── prompt: "Person fixing bicycle chain"
  ├── length: 30 seconds
  ├── api: "luma"
  └── resolution: "720p"
         ↓
Luma AI Dream Machine API
  ├── Generate 4x 8-second clips
  ├── Stitch clips together
  └── Output: generated_video.mp4 (30s)
         ↓
Saved to: output/generated_video.mp4
```

### Stage 2: VLM Analysis
```
generated_video.mp4
         ↓
Upload to Gemini 2.0 Flash
         ↓
Prompt Engineering
  ├── "Analyze this instructional video..."
  ├── "Generate per-second instructions"
  └── "Include spatial regions (bounding boxes)"
         ↓
Gemini Response (JSON)
  [
    {
      "timestamp": 0.0,
      "instruction": "Position hands on chain",
      "objects": ["hands", "chain"],
      "regions": [{"type": "bbox", "coords": [0.5, 0.6, 0.2, 0.3]}]
    },
    ...
  ]
         ↓
Parse & Normalize
         ↓
Saved to: output/instructions.json
```

### Stage 3: Video Annotation
```
generated_video.mp4 + instructions.json
         ↓
OpenCV Frame Processing
  ├── For each frame:
  │   ├── Get timestamp
  │   ├── Find relevant instruction
  │   ├── Denormalize bounding box coords
  │   ├── Draw colored rectangle overlay
  │   └── Write frame to output video
  └── Process all frames
         ↓
MoviePy Text Overlays
  ├── For each instruction:
  │   ├── Create TextClip with instruction text
  │   ├── Position at bottom of frame
  │   └── Set duration (timestamp to next instruction)
  └── Composite all text clips
         ↓
Final Render
         ↓
Saved to: output/annotated_video.mp4
```

---

## Cost Analysis

### Cost Per 30-Second Video (Recommended Stack)

| Stage | Service | Cost | Details |
|-------|---------|------|---------|
| **Video Generation** | Luma AI Dream Machine | $0.60 - $1.50 | 4x 8-second clips @ $0.20/clip via PiAPI or $0.40/clip official |
| **VLM Analysis** | Gemini 2.0 Flash | < $0.01 | 7,740 tokens @ $0.10 per 1M tokens |
| **Video Annotation** | OpenCV (self-hosted) | $0.00 | Free, open-source processing |
| **Storage & Transfer** | Cloud storage | $0.05 - $0.10 | S3/GCS storage and bandwidth |
| **TOTAL** | | **$0.65 - $1.61** | Per 30-second annotated video |

### Monthly Volume Estimates

| Videos/Month | Total Cost | Use Case |
|--------------|------------|----------|
| 10 | $6.50 - $16.10 | Prototyping, testing |
| 100 | $65 - $161 | Small production, workshops |
| 1,000 | $650 - $1,610 | Production scale, multiple use cases |
| 5,000 | $3,250 - $8,050 | Enterprise scale |

### Alternative Configurations

#### Budget Option ($0.21 - $0.30 per video)
- Video Gen: Luma via PiAPI ($0.20)
- VLM: Gemini 2.0 Flash ($0.01)
- Annotation: OpenCV (free)
- **Monthly (1,000 videos): $210 - $300**

#### Premium Option ($17 - $25 per video)
- Video Gen: Google Veo 3.1 ($15-$22.50)
- VLM: Claude 3.5 Sonnet Batch ($0.07)
- Annotation: SAM 2 on SageMaker ($0.30)
- Annotation: Roboflow ($2-3 amortized)
- **Monthly (1,000 videos): $17,000 - $25,000**

### Cost Optimization Strategies

1. **Batch Processing**: Use Claude Batch API (50% discount)
2. **Prompt Caching**: Cache repeated elements (90% cost reduction)
3. **Video Reuse**: Generate once, analyze multiple times (use Twelve Labs embeddings)
4. **Resolution Optimization**: Use 720p instead of 1080p (lower generation cost)
5. **Frame Rate Reduction**: Analyze at 1 fps instead of higher rates
6. **Smart Stitching**: Generate minimum clips needed, extend with cheaper methods

---

## Implementation Roadmap

### Phase 1: MVP (Weeks 1-2)
**Goal**: Working end-to-end pipeline with basic functionality

**Tasks**:
1. Project setup with uv, pyproject.toml, directory structure
2. Implement Pydantic config models
3. Implement Luma video generator (basic, single clip)
4. Implement Gemini VLM analyzer
5. Implement OpenCV annotator (bounding boxes only)
6. Create basic CLI commands (generate, analyze, annotate)
7. Create one example config (bike_repair.yaml)
8. Validation functions for all modules
9. Basic documentation in README

**Deliverables**:
- Working CLI that generates, analyzes, and annotates a 30s video
- Single use case validated (bike repair)
- Cost: $0.65-$1.61 per video

### Phase 2: Modularity & Configuration (Weeks 3-4)
**Goal**: Full Hydra configuration system, swappable components

**Tasks**:
1. Integrate Hydra for hierarchical configs
2. Create YAML configs for all providers
3. Implement video clip stitching for 30+ second videos
4. Add Runway and Veo generators (as alternatives)
5. Add Claude VLM analyzer (frame-based alternative)
6. Improve annotation with masks and outlines
7. Add text overlay positioning options
8. Create example configs for all use cases (cooking, assembly)
9. Implement pipeline command with full composition
10. Enhanced logging with loguru

**Deliverables**:
- Fully configurable pipeline via YAML
- 3+ use case examples validated
- Swappable providers for all stages
- Documentation on configuration system

### Phase 3: Production Features (Weeks 5-6)
**Goal**: Production-ready features, advanced annotation, optimization

**Tasks**:
1. Implement SAM 2 annotator for advanced segmentation
2. Add Twelve Labs analyzer for repeated analysis
3. Implement prompt caching for Claude
4. Add batch processing support
5. Error handling and retry logic
6. Progress bars and better user feedback
7. Output metadata tracking (costs, timing, config used)
8. Comprehensive validation suite
9. Performance optimization (parallel processing)
10. Production documentation and examples

**Deliverables**:
- Production-ready pipeline
- Advanced segmentation with SAM 2
- Cost optimization features
- Comprehensive documentation
- All use cases validated

### Phase 4: Scale & Polish (Weeks 7-8)
**Goal**: Enterprise features, monitoring, deployment

**Tasks**:
1. Add monitoring and metrics collection
2. Implement cost tracking per video
3. Create deployment guides (Docker, cloud)
4. Add API wrapper for programmatic use
5. Implement caching layer for repeated videos
6. Add video quality validation
7. Create comprehensive test suite (if validation passes)
8. Performance benchmarking
9. Security audit
10. Final documentation polish

**Deliverables**:
- Enterprise-ready system
- Deployment options documented
- Monitoring and cost tracking
- Security hardened
- Comprehensive testing

---

## Risk Assessment

### Technical Risks

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| **API Rate Limits** | Medium | High | Implement retry logic, exponential backoff, multiple API keys |
| **Video Stitching Quality** | Medium | Medium | Use professional stitching (FFmpeg), validate temporal coherence |
| **VLM Instruction Quality** | Medium | High | Prompt engineering, multi-model voting, human review step |
| **Annotation Accuracy** | Medium | Medium | Use SAM 2 for better segmentation, validate with ground truth |
| **Cloud API Changes** | Low | High | Abstract interfaces, maintain multiple provider options |
| **Cost Overruns** | Medium | Medium | Implement cost tracking, alerts, per-video budgets |
| **Video Processing Time** | Low | Low | Batch processing acceptable, optimize if needed |

### Dependency Risks

| Dependency | Risk | Mitigation |
|------------|------|------------|
| **Luma AI API** | Access restrictions, pricing changes | Implement Runway and Veo alternatives |
| **Gemini 2.0 Flash** | Beta API instability | Use stable Gemini 1.5 Pro as fallback |
| **OpenCV** | Breaking changes in updates | Pin versions in pyproject.toml |
| **MoviePy** | Limited maintenance | Consider alternative video libraries |
| **Hydra** | Complex configuration issues | Provide simple YAML templates, thorough docs |

### Operational Risks

| Risk | Mitigation |
|------|------------|
| **API Key Management** | Use environment variables, secrets manager, never commit keys |
| **Output Storage** | Implement automatic cleanup, cloud storage with lifecycle policies |
| **Configuration Errors** | Pydantic validation, helpful error messages, example configs |
| **Long Processing Times** | Progress indicators, background processing, batch modes |
| **Debugging Difficulty** | Comprehensive logging, intermediate outputs saved, validation functions |

### Business Risks

| Risk | Mitigation |
|------|------------|
| **Budget Constraints** | Start with budget option, scale incrementally, track costs carefully |
| **Use Case Mismatch** | Validate with real users early, iterate on prompts and configs |
| **Quality Expectations** | Set realistic expectations, provide quality metrics, allow provider upgrades |
| **Scaling Challenges** | Design for modularity, use cloud-native patterns, plan for distributed processing |

---

## Appendix

### A. Environment Variables

Required environment variables for each provider:

```bash
# Video Generation
export LUMA_API_KEY="your_luma_api_key"
export RUNWAY_API_KEY="your_runway_api_key"  # Optional
export GOOGLE_CLOUD_PROJECT="your_gcp_project"  # For Veo

# VLM Analysis
export GEMINI_API_KEY="your_gemini_api_key"
export ANTHROPIC_API_KEY="your_claude_api_key"  # Optional
export TWELVE_LABS_API_KEY="your_twelve_labs_key"  # Optional

# Annotation (if using cloud services)
export AWS_ACCESS_KEY_ID="your_aws_key"  # For SageMaker SAM 2
export AWS_SECRET_ACCESS_KEY="your_aws_secret"
export ROBOFLOW_API_KEY="your_roboflow_key"  # Optional

# General
export LOG_LEVEL="INFO"
```

### B. Example Use Case Configs

**examples/bike_repair.yaml**
```yaml
defaults:
  - /pipeline
  - video_gen: luma
  - vlm: gemini
  - annotation: opencv

use_case:
  name: "bike_repair"
  category: "repair"
  description: "Bicycle chain repair and maintenance tutorial"
  expected_duration: 35

video_gen:
  prompt: "A person carefully removing and replacing a bicycle chain, showing each step clearly with close-up shots of hands, chain, and derailleur"
  length: 35
  resolution: "1080p"

vlm:
  instruction_format: "per_step"
  include_regions: true

annotation:
  highlight_style: "bounding_box"
  colors:
    step_1: "#FF0000"  # Removing old chain
    step_2: "#00FF00"  # Cleaning components
    step_3: "#0000FF"  # Installing new chain
    step_4: "#FFFF00"  # Testing and adjustment
```

**examples/cooking.yaml**
```yaml
defaults:
  - /pipeline
  - video_gen: luma
  - vlm: gemini
  - annotation: opencv

use_case:
  name: "cooking_pasta"
  category: "cooking"
  description: "Making fresh pasta from scratch"
  expected_duration: 40

video_gen:
  prompt: "A person making fresh pasta from scratch, showing mixing flour and eggs, kneading dough, rolling it out, and cutting into noodles"
  length: 40
  resolution: "1080p"

vlm:
  instruction_format: "per_step"
  include_regions: true

annotation:
  highlight_style: "mask"
  opacity: 0.5
  colors:
    step_1: "#FF6B6B"  # Mixing ingredients
    step_2: "#4ECDC4"  # Kneading dough
    step_3: "#45B7D1"  # Rolling dough
    step_4: "#FFA07A"  # Cutting pasta
```

### C. Validation Checklist

Before deployment, verify:

- [ ] All validation functions pass (`if __name__ == "__main__"` blocks)
- [ ] API keys configured in environment
- [ ] Config files validate with Pydantic
- [ ] All three CLI commands work independently
- [ ] Pipeline command runs end-to-end
- [ ] Output files have correct format and quality
- [ ] Logging captures all stages
- [ ] Error handling works for API failures
- [ ] Cost tracking accurate
- [ ] Documentation complete

### D. Performance Benchmarks

Expected processing times (approximate):

| Stage | Time | Notes |
|-------|------|-------|
| Video Generation (30s) | 3-5 minutes | Depends on API queue |
| VLM Analysis (30s video) | 30-60 seconds | Gemini native video |
| VLM Analysis (frame-based) | 2-3 minutes | Claude with frame extraction |
| Video Annotation (30s) | 1-2 minutes | OpenCV processing |
| Video Annotation (SAM 2) | 5-10 minutes | Advanced segmentation |
| **Full Pipeline (MVP)** | **5-8 minutes** | Luma + Gemini + OpenCV |
| **Full Pipeline (Premium)** | **20-30 minutes** | Veo + SAM 2 |

### E. References

**Official Documentation**:
- Luma AI: https://docs.lumalabs.ai/
- Gemini API: https://ai.google.dev/gemini-api/docs
- Claude API: https://docs.anthropic.com/
- OpenCV: https://docs.opencv.org/
- MoviePy: https://zulko.github.io/moviepy/
- Hydra: https://hydra.cc/
- Pydantic: https://docs.pydantic.dev/

**Repositories**:
- Luma Python SDK: github.com/lumalabs/lumaai-python
- Runway SDK: github.com/runwayml/sdk-python
- SAM 2: github.com/facebookresearch/sam2
- Twelve Labs: Available via Amazon Bedrock

**Research Papers**:
- SAM 2: "Segment Anything in Images and Videos" (Meta AI)
- Gemini: "Gemini: A Family of Highly Capable Multimodal Models" (Google DeepMind)

---

**End of Design Document**

*This design document is a living document and will be updated as the project evolves.*
