"""
Hands-On Coach AR Visualization Pipeline CLI

This module provides a command-line interface for the three-stage pipeline:
1. Video Generation - Generate instructional videos from text prompts
2. VLM Analysis - Analyze videos to extract step-by-step instructions
3. Video Annotation - Annotate videos with color-coded highlights

Third-Party Documentation:
- Typer: https://typer.tiangolo.com/
- Hydra: https://hydra.cc/docs/intro/
- OmegaConf: https://omegaconf.readthedocs.io/

Sample Input (Generate Command):
    $ uv run python -m hands_on_coach.cli generate \\
        --prompt "Person fixing bicycle chain step by step" \\
        --length 30 \\
        --output output/bike_repair.mp4

Sample Input (Pipeline Command):
    $ uv run python -m hands_on_coach.cli pipeline bike_repair \\
        video_gen.api=luma vlm.api=gemini

Expected Output:
    - Generated video files (.mp4)
    - Instructions JSON files
    - Annotated video files with highlights and text overlays
    - Progress logs and completion messages
"""

import sys
from pathlib import Path
from typing import Optional, List
import typer
from loguru import logger
from omegaconf import DictConfig, OmegaConf

# Import configuration models
from hands_on_coach.config_models import (
    VideoGenConfig,
    VLMConfig,
    AnnotationConfig,
    ARAnnotationConfig,
    PipelineConfig,
)

# Import module implementations
from hands_on_coach.video_generation.luma_client import LumaVideoGenerator
from hands_on_coach.video_generation.fal_client import FalVideoGenerator
from hands_on_coach.vlm_analysis.gemini_client import GeminiVLMAnalyzer
from hands_on_coach.annotation.opencv_annotator import OpenCVAnnotator
from hands_on_coach.annotation.ar_annotator import ARAnnotator
from hands_on_coach.utils.log_config import setup_logger

# Create Typer app
app = typer.Typer(
    name="hands-on-coach",
    help="Hands-On Coach AR Visualization Pipeline - Generate, analyze, and annotate instructional videos",
    add_completion=False,
)


@app.command()
def generate(
    prompt: str = typer.Argument(
        ..., help="Text prompt describing the instructional video to generate"
    ),
    length: int = typer.Option(
        30, "--length", "-l", help="Video length in seconds (5-120)"
    ),
    output: Path = typer.Option(
        Path("output/generated_video.mp4"),
        "--output",
        "-o",
        help="Output video file path",
    ),
    api: str = typer.Option(
        "luma", "--api", "-a", help="Video generation API (luma, runway, veo, fal)"
    ),
    resolution: str = typer.Option(
        "720p", "--resolution", "-r", help="Output video resolution (720p, 1080p)"
    ),
    config_path: Optional[Path] = typer.Option(
        None, "--config", "-c", help="Path to YAML config file"
    ),
    # NEW: Prompt Engineering Options
    pov: str = typer.Option(
        "first-person",
        "--pov",
        help="Camera perspective (first-person, third-person, overhead, side-view)",
    ),
    use_llm: bool = typer.Option(
        True, "--llm/--no-llm", help="Use GPT-4o for intelligent prompt generation"
    ),
    camera_motion: Optional[str] = typer.Option(
        None, "--camera", help="Preferred camera motion (e.g., 'zoom in', 'dolly forward')"
    ),
    lighting: Optional[str] = typer.Option(
        None, "--lighting", help="Lighting description (e.g., 'soft morning light')"
    ),
    mood: Optional[str] = typer.Option(
        None, "--mood", help="Emotional tone (e.g., 'focused and methodical')"
    ),
    use_coherence: bool = typer.Option(
        False, "--coherence/--no-coherence", help="Enable adaptive coherence checking (VLM analysis)"
    ),
):
    """
    Generate instructional video from text prompt.

    This command uses AI video generation services (Luma AI, Runway, or Google Veo)
    to create realistic instructional videos from text descriptions.

    NEW: --coherence flag enables adaptive video coherence checking:
    - Analyzes each generated clip with VLM
    - Uses analysis to maintain visual consistency in subsequent clips
    - Generates coherence validation report

    Example:
        $ uv run python -m hands_on_coach generate \\
            "Person fixing bicycle chain step by step" \\
            --length 30 \\
            --output bike_repair.mp4 \\
            --api luma \\
            --coherence
    """
    # Setup logging
    setup_logger(log_level="INFO")
    logger.info(f"🎬 Generating {length}s video: {prompt[:50]}...")

    try:
        # Load or create config
        if config_path and config_path.exists():
            logger.info(f"Loading config from: {config_path}")
            cfg = OmegaConf.load(config_path)
            config_dict = OmegaConf.to_container(cfg, resolve=True)
        else:
            config_dict = {
                "api": api,
                "prompt": prompt,
                "length": length,
                "resolution": resolution,
                "output_path": str(output),
                "frame_rate": 24,
                "api_key_env": (
                    "LUMA_API_KEY" if api == "luma"
                    else "FAL_KEY" if api == "fal"
                    else "VIDEO_GEN_API_KEY"
                ),
                # NEW: Prompt Engineering Parameters
                "pov": pov,
                "use_llm_prompts": use_llm,
                "camera_motion": camera_motion,
                "lighting": lighting,
                "mood": mood,
            }

        # Validate with Pydantic
        validated_config = VideoGenConfig(**config_dict)
        logger.info(f"✓ Configuration validated")

        # Select video generator
        if api == "luma":
            generator = LumaVideoGenerator(config_dict)
        elif api == "fal":
            generator = FalVideoGenerator(config_dict)
        elif api == "runway":
            logger.error("Runway generator not yet implemented")
            raise NotImplementedError(f"Video generator '{api}' not yet implemented")
        elif api == "veo":
            logger.error("Veo generator not yet implemented")
            raise NotImplementedError(f"Video generator '{api}' not yet implemented")
        else:
            logger.error(f"Unknown video generation API: {api}")
            raise typer.Exit(code=1)

        # Generate video
        logger.info(f"Starting video generation with {api.upper()}...")
        video_path = generator.generate(
            prompt,
            length=length,
            use_llm_prompts=use_llm,
            pov=pov,
            camera_motion=camera_motion,
            lighting=lighting,
            mood=mood,
            use_coherence=use_coherence
        )

        # Success
        logger.info(f"✅ Video generated successfully!")
        typer.echo(f"\n📹 Generated video: {video_path}")
        typer.echo(f"   Duration: {length}s")
        typer.echo(f"   Resolution: {resolution}")

    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        typer.echo(f"❌ Error: File not found - {e}", err=True)
        raise typer.Exit(code=1)
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        typer.echo(f"❌ Error: Invalid configuration - {e}", err=True)
        raise typer.Exit(code=1)
    except Exception as e:
        logger.exception(f"Unexpected error during video generation")
        typer.echo(f"❌ Error: {e}", err=True)
        raise typer.Exit(code=1)


@app.command()
def analyze(
    video: Path = typer.Argument(..., help="Path to video file to analyze"),
    output: Path = typer.Option(
        Path("output/instructions.json"),
        "--output",
        "-o",
        help="Output instructions JSON file path",
    ),
    api: str = typer.Option(
        "gemini", "--api", "-a", help="VLM API (gemini, claude, twelve_labs)"
    ),
    instruction_format: str = typer.Option(
        "per_second",
        "--format",
        "-f",
        help="Instruction format (per_second, per_step, continuous)",
    ),
    config_path: Optional[Path] = typer.Option(
        None, "--config", "-c", help="Path to YAML config file"
    ),
):
    """
    Analyze video to generate step-by-step instructions.

    This command uses Vision Language Models (VLMs) to watch the video and
    generate detailed, timestamped instructions with spatial regions.

    Example:
        $ uv run python -m hands_on_coach.cli analyze \\
            --video bike_repair.mp4 \\
            --output instructions.json \\
            --api gemini
    """
    # Setup logging
    setup_logger(log_level="INFO")
    logger.info(f"🔍 Analyzing video: {video}")

    try:
        # Validate video file exists
        if not video.exists():
            logger.error(f"Video file not found: {video}")
            typer.echo(f"❌ Error: Video file not found - {video}", err=True)
            raise typer.Exit(code=1)

        # Load or create config
        if config_path and config_path.exists():
            logger.info(f"Loading config from: {config_path}")
            cfg = OmegaConf.load(config_path)
            config_dict = OmegaConf.to_container(cfg, resolve=True)
        else:
            config_dict = {
                "api": api,
                "model": (
                    "gemini-2.0-flash-exp"
                    if api == "gemini"
                    else "claude-3-5-sonnet-20241022"
                ),
                "analysis_frame_rate": 1,
                "instruction_format": instruction_format,
                "include_regions": True,
                "output_path": str(output),
                "api_key_env": "GEMINI_API_KEY" if api == "gemini" else "VLM_API_KEY",
            }

        # Validate with Pydantic
        validated_config = VLMConfig(**config_dict)
        logger.info(f"✓ Configuration validated")

        # Select VLM analyzer
        if api == "gemini":
            analyzer = GeminiVLMAnalyzer(config_dict)
        elif api == "claude":
            logger.error("Claude analyzer not yet implemented")
            raise NotImplementedError(f"VLM analyzer '{api}' not yet implemented")
        elif api == "twelve_labs":
            logger.error("Twelve Labs analyzer not yet implemented")
            raise NotImplementedError(f"VLM analyzer '{api}' not yet implemented")
        else:
            logger.error(f"Unknown VLM API: {api}")
            raise typer.Exit(code=1)

        # Analyze video
        logger.info(f"Starting video analysis with {api.upper()}...")
        instructions = analyzer.analyze(
            video, instruction_format=instruction_format, include_regions=True
        )

        # Success
        logger.info(f"✅ Analysis complete!")
        typer.echo(f"\n📝 Instructions generated: {output}")
        typer.echo(f"   Total steps: {len(instructions)}")
        typer.echo(f"   Format: {instruction_format}")

    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        typer.echo(f"❌ Error: File not found - {e}", err=True)
        raise typer.Exit(code=1)
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        typer.echo(f"❌ Error: Invalid configuration - {e}", err=True)
        raise typer.Exit(code=1)
    except Exception as e:
        logger.exception(f"Unexpected error during video analysis")
        typer.echo(f"❌ Error: {e}", err=True)
        raise typer.Exit(code=1)


@app.command()
def annotate(
    video: Path = typer.Argument(..., help="Path to video file to annotate"),
    instructions: Path = typer.Argument(
        ..., help="Path to instructions JSON file from analyze command"
    ),
    output: Path = typer.Option(
        Path("output/annotated_video.mp4"),
        "--output",
        "-o",
        help="Output annotated video file path",
    ),
    annotator_type: str = typer.Option(
        "ar",
        "--annotator-type", "-a",
        help="Annotator type: 'ar' (new AR-style, default) or 'opencv' (legacy)"
    ),
    config_path: Optional[Path] = typer.Option(
        None, "--config", "-c", help="Path to YAML config file"
    ),
):
    """
    Annotate video with AR-style overlays and instructions.

    The AR annotator provides smooth, professional-looking annotations with:
    - Hand tracking (21 landmarks per hand via MediaPipe)
    - Object detection and tracking (YOLO + ByteTrack)
    - Glowing outlines and motion trails
    - Single-pass rendering (4x faster than legacy)

    Examples:
        # Use AR annotator (default)
        $ uv run python -m hands_on_coach.cli annotate \\
            bike_repair.mp4 instructions.json output.mp4

        # Use legacy OpenCV annotator
        $ uv run python -m hands_on_coach.cli annotate \\
            bike_repair.mp4 instructions.json output.mp4 -a opencv

        # With custom config
        $ uv run python -m hands_on_coach.cli annotate \\
            bike_repair.mp4 instructions.json output.mp4 -c config.yaml
    """
    # Setup logging
    setup_logger(log_level="INFO")
    logger.info(f"🎨 Annotating video with {annotator_type} annotator: {video}")

    try:
        # Validate input files exist
        if not video.exists():
            logger.error(f"Video file not found: {video}")
            typer.echo(f"❌ Error: Video file not found - {video}", err=True)
            raise typer.Exit(code=1)

        if not instructions.exists():
            logger.error(f"Instructions file not found: {instructions}")
            typer.echo(
                f"❌ Error: Instructions file not found - {instructions}", err=True
            )
            raise typer.Exit(code=1)

        # Load appropriate config and annotator
        if annotator_type == "ar":
            # AR Annotator (NEW)
            if config_path and config_path.exists():
                logger.info(f"Loading AR config from: {config_path}")
                cfg = OmegaConf.load(config_path)
                config_dict = OmegaConf.to_container(cfg, resolve=True)
            else:
                # Use defaults from ARAnnotationConfig
                config_dict = {
                    "use_mediapipe_hands": True,
                    "use_yolo_detection": True,
                    "use_byte_track": True,
                    "yolo_model_size": "nano",
                    "interpolation_method": "spline",
                    "overlay_style": "glowing_outline",
                    "show_motion_trails": True,
                    "output_path": str(output),
                }

            # Validate with Pydantic
            validated_config = ARAnnotationConfig(**config_dict)
            logger.info("✓ AR Configuration validated")
            logger.info(f"  - Hand tracking: {validated_config.use_mediapipe_hands}")
            logger.info(f"  - Object detection: {validated_config.use_yolo_detection}")
            logger.info(f"  - Interpolation: {validated_config.interpolation_method}")
            logger.info(f"  - Overlay style: {validated_config.overlay_style}")

            annotator = ARAnnotator(config_dict)

        elif annotator_type == "opencv":
            # OpenCV Annotator (LEGACY)
            if config_path and config_path.exists():
                logger.info(f"Loading OpenCV config from: {config_path}")
                cfg = OmegaConf.load(config_path)
                config_dict = OmegaConf.to_container(cfg, resolve=True)
            else:
                # Use OpenCV defaults
                config_dict = {
                    "method": "opencv",
                    "highlight_style": "bounding_box",
                    "colors": {
                        "step_1": "#FF0000",
                        "step_2": "#00FF00",
                        "step_3": "#0000FF",
                        "step_4": "#FFFF00",
                        "step_5": "#FF00FF",
                        "default": "#FFFFFF",
                    },
                    "text_overlay": True,
                    "text_position": "bottom",
                    "text_size": 24,
                    "opacity": 0.7,
                    "output_path": str(output),
                }

            # Validate with Pydantic
            validated_config = AnnotationConfig(**config_dict)
            logger.info("✓ OpenCV Configuration validated (legacy)")

            annotator = OpenCVAnnotator(config_dict)

        else:
            logger.error(f"Unknown annotator type: {annotator_type}")
            typer.echo(
                f"❌ Error: annotator_type must be 'ar' or 'opencv', got '{annotator_type}'",
                err=True
            )
            raise typer.Exit(code=1)

        # Annotate video
        logger.info(f"Starting video annotation with {annotator_type.upper()}...")
        annotated_path = annotator.annotate(video, instructions, output)

        # Success
        logger.info(f"✅ Annotation complete!")
        typer.echo(f"\n🎬 Annotated video: {annotated_path}")
        if annotator_type == "ar":
            typer.echo(f"   Annotator: AR (hand tracking + object detection)")
            typer.echo(f"   Features: Glowing outlines, motion trails, smooth interpolation")
        else:
            typer.echo(f"   Annotator: OpenCV (legacy)")
            typer.echo(f"   Features: Bounding boxes, text overlays")

    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        typer.echo(f"❌ Error: File not found - {e}", err=True)
        raise typer.Exit(code=1)
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        typer.echo(f"❌ Error: Invalid configuration - {e}", err=True)
        raise typer.Exit(code=1)
    except Exception as e:
        logger.exception(f"Unexpected error during video annotation")
        typer.echo(f"❌ Error: {e}", err=True)
        raise typer.Exit(code=1)


@app.command()
def pipeline(
    config_name: str = typer.Argument(
        ..., help="Config name (e.g., 'bike_repair', 'cooking', 'assembly')"
    ),
    overrides: Optional[List[str]] = typer.Argument(
        None, help="Config overrides in key=value format"
    ),
):
    """
    Run full pipeline: generate → analyze → annotate.

    This command executes all three stages in sequence using hierarchical
    configuration from YAML files with optional command-line overrides.

    Example:
        $ uv run python -m hands_on_coach.cli pipeline bike_repair \\
            video_gen.api=luma vlm.api=gemini

    The config_name should match a file in the examples/ directory
    (without the .yaml extension).
    """
    # Setup logging
    setup_logger(log_level="INFO")
    logger.info(f"🚀 Starting full pipeline: {config_name}")

    try:
        # Import Hydra here to avoid initialization issues
        import hydra
        from hydra import compose, initialize_config_dir
        import os

        # Determine config directory (examples/ directory)
        config_dir = Path(__file__).parent.parent.parent / "examples"
        config_dir = config_dir.resolve()

        if not config_dir.exists():
            logger.error(f"Config directory not found: {config_dir}")
            typer.echo(f"❌ Error: Config directory not found - {config_dir}", err=True)
            raise typer.Exit(code=1)

        logger.info(f"Loading configuration from: {config_dir}")

        # Initialize Hydra with config directory
        with initialize_config_dir(
            version_base=None, config_dir=str(config_dir), job_name="pipeline"
        ):
            # Compose configuration with overrides
            cfg = compose(config_name=config_name, overrides=overrides or [])

            logger.info("Configuration loaded successfully:")
            logger.info("\n" + OmegaConf.to_yaml(cfg))

            # ============================================================
            # STAGE 1: VIDEO GENERATION
            # ============================================================
            logger.info("=" * 70)
            logger.info("STAGE 1: VIDEO GENERATION")
            logger.info("=" * 70)

            video_gen_config = OmegaConf.to_container(cfg.video_gen, resolve=True)

            if cfg.video_gen.api == "luma":
                generator = LumaVideoGenerator(video_gen_config)
            elif cfg.video_gen.api == "fal":
                generator = FalVideoGenerator(video_gen_config)
            else:
                logger.error(f"Video generator '{cfg.video_gen.api}' not implemented")
                raise NotImplementedError(
                    f"Video generator '{cfg.video_gen.api}' not implemented"
                )

            video_path = generator.generate(
                cfg.video_gen.prompt, length=cfg.video_gen.length
            )
            logger.info(f"✅ Stage 1 complete: {video_path}")

            # ============================================================
            # STAGE 2: VLM ANALYSIS
            # ============================================================
            logger.info("=" * 70)
            logger.info("STAGE 2: VLM ANALYSIS")
            logger.info("=" * 70)

            vlm_config = OmegaConf.to_container(cfg.vlm, resolve=True)

            if cfg.vlm.api == "gemini":
                analyzer = GeminiVLMAnalyzer(vlm_config)
            else:
                logger.error(f"VLM analyzer '{cfg.vlm.api}' not implemented")
                raise NotImplementedError(
                    f"VLM analyzer '{cfg.vlm.api}' not implemented"
                )

            instructions = analyzer.analyze(
                video_path,
                instruction_format=cfg.vlm.instruction_format,
                include_regions=cfg.vlm.include_regions,
            )
            logger.info(
                f"✅ Stage 2 complete: {len(instructions)} instructions generated"
            )

            # ============================================================
            # STAGE 3: VIDEO ANNOTATION
            # ============================================================
            logger.info("=" * 70)
            logger.info("STAGE 3: VIDEO ANNOTATION")
            logger.info("=" * 70)

            annotation_config = OmegaConf.to_container(cfg.annotation, resolve=True)

            # Determine annotator type (default to "ar" if not specified)
            annotator_type = annotation_config.get("method", "ar")
            logger.info(f"Using {annotator_type.upper()} annotator")

            if annotator_type == "ar":
                # AR Annotator (NEW)
                annotator = ARAnnotator(annotation_config)
                logger.info("  - Hand tracking enabled")
                logger.info("  - Object detection enabled")
                logger.info("  - Smooth interpolation enabled")
            elif annotator_type == "opencv":
                # OpenCV Annotator (LEGACY)
                annotator = OpenCVAnnotator(annotation_config)
                logger.info("  - Legacy OpenCV annotator")
            else:
                logger.error(
                    f"Annotator '{annotator_type}' not implemented"
                )
                raise NotImplementedError(
                    f"Annotator '{annotator_type}' not implemented"
                )

            instructions_path = Path(vlm_config["output_path"])
            output_path = Path(annotation_config.get("output_path", "output/annotated_video.mp4"))
            annotated_path = annotator.annotate(video_path, instructions_path, output_path)
            logger.info(f"✅ Stage 3 complete: {annotated_path}")

            # ============================================================
            # FINAL SUMMARY
            # ============================================================
            logger.info("=" * 70)
            logger.info("PIPELINE COMPLETE ✨")
            logger.info("=" * 70)

            typer.echo("\n🎉 Full pipeline completed successfully!\n")
            typer.echo(f"📹 Generated video: {video_path}")
            typer.echo(f"📝 Instructions: {instructions_path}")
            typer.echo(f"🎬 Annotated video: {annotated_path}")
            typer.echo(
                f"\n📊 Statistics:"
            )
            typer.echo(f"   - Video duration: {cfg.video_gen.length}s")
            typer.echo(f"   - Instructions generated: {len(instructions)}")
            typer.echo(f"   - Video provider: {cfg.video_gen.api}")
            typer.echo(f"   - VLM provider: {cfg.vlm.api}")
            typer.echo(f"   - Annotation method: {annotator_type}")

    except FileNotFoundError as e:
        logger.error(f"Configuration file not found: {e}")
        typer.echo(f"❌ Error: Configuration file not found - {e}", err=True)
        typer.echo(f"\nAvailable configs in {config_dir}:")
        if config_dir.exists():
            for yaml_file in config_dir.glob("*.yaml"):
                typer.echo(f"  - {yaml_file.stem}")
        raise typer.Exit(code=1)
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        typer.echo(f"❌ Error: Invalid configuration - {e}", err=True)
        raise typer.Exit(code=1)
    except Exception as e:
        logger.exception(f"Unexpected error during pipeline execution")
        typer.echo(f"❌ Error: {e}", err=True)
        raise typer.Exit(code=1)


if __name__ == "__main__":
    """
    Validation function for CLI module.

    Tests CLI structure and commands are properly defined.
    """
    all_validation_failures = []
    total_tests = 0

    # Test 1: App is properly initialized
    total_tests += 1
    try:
        if not isinstance(app, typer.Typer):
            all_validation_failures.append("CLI app: Not a Typer instance")
        else:
            logger.info("✓ CLI app initialized correctly")
    except Exception as e:
        all_validation_failures.append(f"CLI app init: {e}")

    # Test 2: Generate command exists
    total_tests += 1
    try:
        # Check if generate function is defined
        if generate.__name__ != "generate":
            all_validation_failures.append("Generate command: Function not found")
        else:
            logger.info("✓ Generate command defined")
    except Exception as e:
        all_validation_failures.append(f"Generate command: {e}")

    # Test 3: Analyze command exists
    total_tests += 1
    try:
        if analyze.__name__ != "analyze":
            all_validation_failures.append("Analyze command: Function not found")
        else:
            logger.info("✓ Analyze command defined")
    except Exception as e:
        all_validation_failures.append(f"Analyze command: {e}")

    # Test 4: Annotate command exists
    total_tests += 1
    try:
        if annotate.__name__ != "annotate":
            all_validation_failures.append("Annotate command: Function not found")
        else:
            logger.info("✓ Annotate command defined")
    except Exception as e:
        all_validation_failures.append(f"Annotate command: {e}")

    # Test 5: Pipeline command exists
    total_tests += 1
    try:
        if pipeline.__name__ != "pipeline":
            all_validation_failures.append("Pipeline command: Function not found")
        else:
            logger.info("✓ Pipeline command defined")
    except Exception as e:
        all_validation_failures.append(f"Pipeline command: {e}")

    # Test 6: All required imports work
    total_tests += 1
    try:
        from hands_on_coach.video_generation.luma_client import LumaVideoGenerator
        from hands_on_coach.vlm_analysis.gemini_client import GeminiVLMAnalyzer
        from hands_on_coach.annotation.opencv_annotator import OpenCVAnnotator

        logger.info("✓ All module imports successful")
    except Exception as e:
        all_validation_failures.append(f"Module imports: {e}")

    # Final validation result
    if all_validation_failures:
        print(
            f"❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:"
        )
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(
            f"✅ VALIDATION PASSED - All {total_tests} tests produced expected results"
        )
        print("CLI structure is validated with 4 commands: generate, analyze, annotate, pipeline")
        sys.exit(0)
