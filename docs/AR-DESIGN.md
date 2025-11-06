# AR-Style Video Annotation System Design Document

**Version**: 1.0
**Date**: 2025-11-05
**Status**: Design Phase
**Author**: Claude (via ultrathink analysis)

---

## Executive Summary

This document outlines the complete redesign of the hands-on-coach annotation system, transforming it from a basic rectangle-drawing implementation into a professional AR-style overlay system optimized for CPU-only execution with hand-specific tracking and smooth interpolated animations.

### Current System Problems ("Why annotation is shit")

Based on commit message `59135fa` and codebase analysis:

1. **Inaccurate Annotations**: Relies entirely on VLM-provided bounding boxes which are approximate, not pixel-perfect
2. **Performance Bottleneck**: Frame-by-frame processing (720 frames for 30s @ 24fps) with no optimization
3. **Two-Pass Architecture**: OpenCV draws highlights → temp video, then MoviePy adds text → final video (2x processing time)
4. **No Temporal Coherence**: Each frame annotated independently, causing jittery/jumping highlights
5. **Poor Visual Quality**: Simple `cv2.rectangle()` calls, no actual segmentation or AR effects
6. **Static Color Assignment**: Colors assigned by step number, not object semantics

### Design Goals

1. **Accuracy**: Pixel-accurate hand tracking with 21 landmarks per hand
2. **Performance**: 8-12 FPS on CPU-only hardware (4x faster than current 2-3 FPS)
3. **Visual Quality**: Smooth AR overlays with animations, feathered edges, motion trails
4. **Independence**: No dependency on VLM bounding boxes (use VLM for instructions only)
5. **Maintainability**: Modular architecture following project coding standards

---

## System Architecture

### High-Level Flow

```
┌─────────────────┐
│  Input Video    │
│ (30s @ 24fps)   │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│     Detection & Tracking Phase          │
│  ┌────────────────────────────────────┐ │
│  │ MediaPipe Hands (CPU-optimized)    │ │
│  │ → 21 landmarks per hand            │ │
│  │ → Left/right classification        │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │ YOLOv11-Nano (General objects)     │ │
│  │ → 80 COCO classes                  │ │
│  │ → Bounding boxes + confidence      │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │ ByteTrack (Object persistence)     │ │
│  │ → Assigns unique track IDs         │ │
│  │ → Handles occlusions               │ │
│  └────────────────────────────────────┘ │
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│     Interpolation Phase                 │
│  ┌────────────────────────────────────┐ │
│  │ Keyframe Detection                 │ │
│  │ → Identify significant changes     │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │ Spline Interpolation               │ │
│  │ → Smooth trajectories              │ │
│  │ → Fill gaps between keyframes      │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │ Kalman Filtering                   │ │
│  │ → Noise reduction                  │ │
│  │ → Motion prediction                │ │
│  └────────────────────────────────────┘ │
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────┐
│     AR Rendering Phase                  │
│  ┌────────────────────────────────────┐ │
│  │ Glowing Outlines (pulsing effect)  │ │
│  │ Hand Skeletons (connected lines)   │ │
│  │ Motion Trails (path history)       │ │
│  │ Text Overlays (drop shadows)       │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │ Single-Pass Compositor             │ │
│  │ → Combine all layers               │ │
│  │ → Write directly to output         │ │
│  └────────────────────────────────────┘ │
└───────────────┬─────────────────────────┘
                │
                ▼
┌─────────────────┐
│  Annotated      │
│  Video Output   │
└─────────────────┘
```

---

## CLI Integration Architecture

### Current CLI Structure

The hands-on-coach CLI has 4 main commands:
1. `generate` - Generate videos from text prompts (Luma AI, Fal AI, etc.)
2. `analyze` - Extract instructions from videos (Gemini, Claude VLMs)
3. `annotate` - Add visual highlights (OpenCV, SAM2, **AR**)
4. `pipeline` - Run full generate → analyze → annotate workflow

### AR Annotator Integration Points

**Command Structure:**
```python
@app.command()
def annotate(
    video_path: Path,
    instructions_path: Path,
    output_path: Path,
    annotator_type: str = typer.Option("ar", help="opencv or ar"),
    config_path: Optional[Path] = None
)
```

**Annotator Selection Flow:**
```
User runs CLI command
    ↓
annotator_type parameter checked
    ↓
├─ "ar" → Load ARAnnotationConfig → ARAnnotator
└─ "opencv" → Load AnnotationConfig → OpenCVAnnotator
    ↓
Both inherit from VideoAnnotator base class
    ↓
Common interface: annotate(video, instructions, output)
```

### Configuration Loading Pattern

**Existing Pattern (maintained for consistency):**
```python
def _load_ar_config(config_path: Optional[Path]) -> Dict:
    """Load configuration from file or use defaults."""
    if config_path:
        cfg = OmegaConf.load(config_path)
    else:
        cfg = OmegaConf.create(DEFAULT_AR_CONFIG)

    config_dict = OmegaConf.to_container(cfg, resolve=True)
    validated = ARAnnotationConfig(**config_dict)
    return config_dict  # Pass dict to component, not Pydantic model
```

**Rationale**: The codebase passes configuration dictionaries to components, while Pydantic models are used for validation only. This pattern maintains consistency with existing code.

### Pipeline Command Integration

The `pipeline` command runs the full workflow with Hydra configuration:

```python
@app.command()
def pipeline(
    config_path: Path = "examples/config.yaml",
    overrides: List[str] = None
):
    """Run full generate → analyze → annotate pipeline."""
    # Hydra config composition
    cfg = compose(config_path, overrides)

    # 1. Generate video
    if cfg.use_case.generate_video:
        video_path = generate(cfg.video_gen)

    # 2. Analyze with VLM
    if cfg.use_case.analyze_video:
        instructions_path = analyze(video_path, cfg.vlm)

    # 3. Annotate with AR (NEW)
    if cfg.use_case.annotate_video:
        if cfg.annotation.method == "ar":
            annotator = ARAnnotator(cfg.annotation)
        else:
            annotator = OpenCVAnnotator(cfg.annotation)

        output_path = annotator.annotate(video_path, instructions_path)
```

**Key Features:**
- Hydra enables hierarchical configuration composition
- Command-line overrides: `uv run hands-on-coach pipeline -o annotation.method=ar`
- Config files stored in `examples/` directory
- Seamless integration of AR annotator into existing workflow

### Backward Compatibility Strategy

**Phase 1: Parallel Implementation (Weeks 1-4)**
- Both OpenCV and AR annotators available
- AR is default (`--annotator-type ar`)
- OpenCV accessible via `--annotator-type opencv`
- All existing configs continue to work

**Phase 2: Transition Period (2-3 months)**
- Monitor AR system stability in production
- Collect user feedback and performance metrics
- Document common issues and solutions
- Provide migration guides and examples

**Phase 3: Deprecation (if stable)**
- Announce deprecation timeline for OpenCV annotator
- Maintain OpenCV support for legacy use cases
- Archive old code after proven stability
- Update all documentation to use AR by default

**Rollback Plan:**
- If critical issues discovered, switch default back to OpenCV
- Keep both annotators available indefinitely
- No forced migration until AR system is production-proven

### Configuration Files Structure

**Location:** `examples/`

**Files:**
- `ar_annotation_config.yaml` - Standalone AR annotator settings
- `pipeline_ar.yaml` - Full pipeline with AR annotation
- `pipeline_opencv.yaml` - Legacy pipeline (backward compatibility)
- `annotation_config.yaml` - Legacy OpenCV config (maintained)

**Hydra Composition Example:**
```yaml
# examples/pipeline_ar.yaml
defaults:
  - video_gen: luma_default
  - vlm: gemini_default
  - annotation: ar_default

use_case:
  generate_video: true
  analyze_video: true
  annotate_video: true

annotation:
  method: ar
  detection:
    use_mediapipe_hands: true
    use_yolo_detection: true
    yolo_model_size: "nano"
  tracking:
    use_byte_track: true
  interpolation:
    method: "spline"
  rendering:
    overlay_style: "glowing_outline"
    show_motion_trails: true
  # ... additional AR-specific settings
```

---

## Component Design

### 1. MediaPipe Hands Tracker

**File**: `src/hands_on_coach/annotation/mediapipe_hand_tracker.py`

**Purpose**: CPU-optimized real-time hand tracking with 21 3D landmarks per hand

**Key Features**:
- Detects up to 2 hands simultaneously
- 21 landmarks per hand (fingertips, knuckles, wrist, palm)
- 3D world coordinates (x, y, z in meters)
- Handedness classification (left/right)
- Runs at 30-40 FPS on CPU

**Architecture**:
```python
class MediaPipeHandTracker:
    """Real-time hand tracking using MediaPipe Hands.

    MediaPipe Hands provides high-fidelity hand and finger tracking
    optimized for CPU execution. It uses a palm detection model
    followed by hand landmark regression.

    References:
    - https://developers.google.com/mediapipe/solutions/vision/hand_landmarker
    - Paper: "MediaPipe Hands: On-device Real-time Hand Tracking"

    Example Usage:
        tracker = MediaPipeHandTracker(
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        hands = tracker.track_hands(frame)
        for hand in hands:
            landmarks = hand.landmarks  # 21 points
            handedness = hand.classification  # "Left" or "Right"
    """

    def __init__(self,
                 min_detection_confidence: float = 0.5,
                 min_tracking_confidence: float = 0.5,
                 max_num_hands: int = 2):
        """Initialize MediaPipe Hands tracker."""

    def track_hands(self, frame: np.ndarray) -> List[HandData]:
        """Track hands in a single frame.

        Args:
            frame: BGR image from cv2.VideoCapture

        Returns:
            List of HandData objects, one per detected hand
        """

    def get_hand_bounding_polygon(self,
                                   landmarks: List[Landmark]) -> np.ndarray:
        """Convert 21 landmarks to bounding polygon.

        Creates a convex hull around hand landmarks for rendering.

        Args:
            landmarks: 21 hand landmarks from MediaPipe

        Returns:
            Nx2 array of polygon vertices in pixel coordinates
        """

    def smooth_landmarks(self,
                        history: List[List[Landmark]],
                        window: int = 5) -> List[Landmark]:
        """Apply temporal smoothing to landmark sequence.

        Uses moving average filter to reduce jitter.

        Args:
            history: List of landmark sets from recent frames
            window: Number of frames to average

        Returns:
            Smoothed landmarks for current frame
        """
```

**Data Structures**:
```python
@dataclass
class Landmark:
    x: float  # Normalized 0-1
    y: float  # Normalized 0-1
    z: float  # Depth in normalized coordinates
    visibility: float  # 0-1 confidence

@dataclass
class HandData:
    landmarks: List[Landmark]  # 21 points
    world_landmarks: List[Landmark]  # 3D coordinates in meters
    handedness: str  # "Left" or "Right"
    confidence: float  # Detection confidence 0-1
    frame_idx: int
```

**Performance Expectations**:
- Initialization: ~500ms (one-time)
- Per-frame inference: 25-35ms on CPU (30-40 FPS)
- Memory usage: ~100MB

---

### 2. YOLOv11-Nano Object Detector

**File**: `src/hands_on_coach/annotation/yolo_detector.py`

**Purpose**: Lightweight object detection for tools, bikes, parts (80 COCO classes)

**Key Features**:
- YOLOv11-Nano: smallest variant, 38.9M parameters
- Runs at 10-15 FPS on CPU
- 80 COCO classes (person, bicycle, car, bottle, etc.)
- Bounding boxes with confidence scores
- Class filtering for relevant objects

**Architecture**:
```python
class YOLODetector:
    """YOLOv11-Nano object detector for general objects.

    Uses Ultralytics YOLOv11-Nano, the lightest YOLO variant
    optimized for CPU execution. 22% fewer parameters than YOLOv8m
    while maintaining accuracy.

    References:
    - https://docs.ultralytics.com/models/yolo11/
    - Paper: YOLOv11 achieves higher accuracy with fewer parameters

    Example Usage:
        detector = YOLODetector(
            model_size="nano",
            confidence_threshold=0.5,
            allowed_classes=["bicycle", "person", "bottle"]
        )
        detections = detector.detect_objects(frame)
    """

    def __init__(self,
                 model_size: str = "nano",
                 confidence_threshold: float = 0.5,
                 allowed_classes: Optional[List[str]] = None):
        """Initialize YOLO detector.

        Args:
            model_size: "nano", "small", "medium" (nano recommended for CPU)
            confidence_threshold: Minimum detection confidence 0-1
            allowed_classes: List of COCO class names to detect, None = all
        """

    def detect_objects(self, frame: np.ndarray) -> List[Detection]:
        """Detect objects in a single frame.

        Args:
            frame: BGR image from cv2.VideoCapture

        Returns:
            List of Detection objects with boxes and classes
        """

    def filter_by_classes(self,
                         detections: List[Detection],
                         allowed_classes: List[str]) -> List[Detection]:
        """Filter detections to only allowed classes.

        Args:
            detections: All detections from YOLO
            allowed_classes: List of COCO class names

        Returns:
            Filtered detections
        """
```

**Data Structures**:
```python
@dataclass
class Detection:
    box: Tuple[int, int, int, int]  # x1, y1, x2, y2 in pixels
    confidence: float  # 0-1
    class_id: int  # COCO class index
    class_name: str  # Human-readable name
    frame_idx: int
```

**COCO Classes Relevant to Tutorials**:
- Person (0): For showing instructor
- Bicycle (1): Bike repair tutorials
- Car (2): Auto repair tutorials
- Bottle (39): Liquid containers
- Cup (41): Measuring cups
- Bowl (45): Parts containers
- Scissors (76): Cutting tools
- Various tools in "sports" category

**Performance Expectations**:
- Initialization: ~2s (load model weights)
- Per-frame inference: 60-100ms on CPU (10-15 FPS)
- Memory usage: ~200MB

---

### 3. ByteTrack Object Tracker

**File**: `src/hands_on_coach/annotation/byte_tracker.py`

**Purpose**: Multi-object tracking with persistent IDs across frames

**Key Features**:
- 76.6 MOTA (Multi-Object Tracking Accuracy)
- Handles occlusions and re-appearances
- Associates high and low confidence detections
- Maintains unique track IDs
- Lightweight (no deep feature extraction)

**Architecture**:
```python
class ByteTracker:
    """ByteTrack multi-object tracker.

    ByteTrack improves on SORT by associating both high and low
    confidence detections, reducing ID switches and improving
    tracking through occlusions.

    References:
    - Paper: "ByteTrack: Multi-Object Tracking by Associating Every Detection Box"
    - GitHub: https://github.com/FoundationVision/ByteTrack
    - Integrated in Ultralytics: model.track(persist=True)

    Example Usage:
        tracker = ByteTracker(
            track_thresh=0.5,
            match_thresh=0.8,
            max_age=30
        )

        for frame_idx, frame in enumerate(video):
            detections = detector.detect(frame)
            tracked = tracker.update(detections, frame_idx)
    """

    def __init__(self,
                 track_thresh: float = 0.5,
                 match_thresh: float = 0.8,
                 max_age: int = 30):
        """Initialize ByteTrack tracker.

        Args:
            track_thresh: High confidence threshold for first association
            match_thresh: IoU threshold for matching boxes
            max_age: Frames to keep track before deletion
        """

    def update(self,
               detections: List[Detection],
               frame_idx: int) -> List[TrackedObject]:
        """Update tracker with new detections.

        Args:
            detections: Detected objects in current frame
            frame_idx: Current frame number

        Returns:
            List of tracked objects with persistent IDs
        """

    def get_track_history(self,
                         track_id: int,
                         max_frames: int = 30) -> List[TrackedObject]:
        """Get history of a tracked object.

        Args:
            track_id: Unique track identifier
            max_frames: Maximum history length

        Returns:
            List of tracked object states from recent frames
        """
```

**Data Structures**:
```python
@dataclass
class TrackedObject:
    track_id: int  # Unique persistent ID
    box: Tuple[int, int, int, int]  # Current bounding box
    confidence: float  # Detection confidence
    class_id: int
    class_name: str
    frame_idx: int
    age: int  # Frames since first detection
    time_since_update: int  # Frames since last detection (for occlusions)
```

**Performance Expectations**:
- Per-frame update: 2-5ms (very fast)
- Memory: Minimal (~10MB for track history)
- Tracking accuracy: 90%+ object persistence

---

### 4. Interpolation Engine

**File**: `src/hands_on_coach/annotation/interpolation_engine.py`

**Purpose**: Smooth trajectories and eliminate jitter through temporal interpolation

**Key Features**:
- Keyframe detection (only process significant changes)
- Spline interpolation for smooth curves
- Kalman filtering for noise reduction
- Motion prediction for occlusions
- Adaptive interpolation (faster for linear, slower for curves)

**Architecture**:
```python
class InterpolationEngine:
    """Temporal interpolation for smooth object trajectories.

    Eliminates jittery highlights by detecting keyframes and
    interpolating smooth paths between them. Uses spline
    interpolation for curved motion and Kalman filtering
    for noise reduction.

    References:
    - SciPy interpolate: https://docs.scipy.org/doc/scipy/reference/interpolate.html
    - Kalman filtering: filterpy.kalman.KalmanFilter

    Example Usage:
        interpolator = InterpolationEngine(
            method="spline",
            smoothing_window=5
        )

        # Smooth all tracks across video
        smooth_tracks = interpolator.smooth_all_tracks(all_detections)
    """

    def __init__(self,
                 method: str = "spline",
                 smoothing_window: int = 5,
                 keyframe_threshold: float = 0.1):
        """Initialize interpolation engine.

        Args:
            method: "linear", "spline", or "kalman"
            smoothing_window: Frames for moving average
            keyframe_threshold: Min change to trigger keyframe (0-1)
        """

    def detect_keyframes(self,
                        track_history: List[TrackedObject],
                        threshold: float = 0.1) -> List[int]:
        """Detect keyframes in object trajectory.

        Keyframes are frames with significant changes in position,
        size, or appearance. Interpolation happens between keyframes.

        Args:
            track_history: Sequence of tracked object states
            threshold: Min normalized distance for keyframe (0-1)

        Returns:
            List of frame indices that are keyframes
        """

    def interpolate_boxes(self,
                         keyframes: List[Tuple[int, Box]],
                         num_frames: int) -> List[Box]:
        """Interpolate smooth trajectory between keyframes.

        Args:
            keyframes: List of (frame_idx, box) tuples
            num_frames: Total frames to interpolate

        Returns:
            Box coordinates for every frame
        """

    def smooth_trajectory(self,
                         points: List[Tuple[float, float]],
                         window: int = 5) -> List[Tuple[float, float]]:
        """Apply moving average smoothing to point sequence.

        Args:
            points: List of (x, y) coordinates
            window: Smoothing window size

        Returns:
            Smoothed point sequence
        """

    def smooth_all_tracks(self,
                         all_detections: List[Dict]) -> List[Dict]:
        """Smooth all object tracks across entire video.

        Main entry point for interpolation. Processes all tracks
        and returns frame-by-frame smoothed detections.

        Args:
            all_detections: List of frame data with detections

        Returns:
            Smoothed detections for each frame
        """
```

**Interpolation Methods**:

1. **Linear**: Straight lines between keyframes (fastest)
2. **Spline**: Cubic spline curves (smooth, good for most cases)
3. **Kalman**: Predictive filtering (best for noisy data, occlusions)

**Performance Expectations**:
- Keyframe detection: 5-10ms per track
- Spline interpolation: 20-50ms for 30-second video
- Kalman filtering: 30-80ms for 30-second video
- Total interpolation phase: ~200-500ms (one-time after detection)

---

### 5. AR Overlay Renderer

**File**: `src/hands_on_coach/annotation/ar_overlay_renderer.py`

**Purpose**: Render professional AR-style overlays with animations and effects

**Key Features**:
- Glowing outlines with pulsing effect
- Semi-transparent masks with feathered edges
- Hand skeleton visualization (connected landmarks)
- Motion trails showing recent movement
- Smooth breathing animations
- Drop-shadowed text overlays

**Architecture**:
```python
class AROverlayRenderer:
    """AR-style overlay renderer with animations.

    Renders professional-looking AR overlays including glowing
    outlines, animated masks, hand skeletons, and motion trails.
    Uses Gaussian blur for feathered edges and HSV manipulation
    for glow effects.

    Example Usage:
        renderer = AROverlayRenderer(
            style="glowing_outline",
            animation_speed=1.0,
            glow_intensity=0.7
        )

        annotated = renderer.compose_frame(
            frame,
            hands=hand_data,
            objects=tracked_objects,
            instruction=instruction_text
        )
    """

    def __init__(self,
                 style: str = "glowing_outline",
                 animation_speed: float = 1.0,
                 glow_intensity: float = 0.7,
                 feather_radius: int = 5):
        """Initialize AR renderer.

        Args:
            style: "glowing_outline", "smooth_mask", "animated"
            animation_speed: Breathing effect speed multiplier
            glow_intensity: Glow brightness 0-1
            feather_radius: Gaussian blur radius for edges
        """

    def render_glowing_outline(self,
                               frame: np.ndarray,
                               polygon: np.ndarray,
                               color: Tuple[int, int, int],
                               thickness: int = 3) -> np.ndarray:
        """Render glowing outline around object.

        Creates a pulsing glow effect using multiple outline passes
        with varying opacity and blur.

        Args:
            frame: Input frame to render on
            polygon: Nx2 array of polygon vertices
            color: BGR color tuple
            thickness: Base line thickness

        Returns:
            Frame with rendered outline
        """

    def render_animated_mask(self,
                            frame: np.ndarray,
                            mask: np.ndarray,
                            color: Tuple[int, int, int],
                            phase: float) -> np.ndarray:
        """Render animated semi-transparent mask.

        Creates breathing effect with oscillating opacity.

        Args:
            frame: Input frame
            mask: Binary mask (0/255)
            color: BGR color
            phase: Animation phase 0-1 (from frame_idx)

        Returns:
            Frame with rendered mask
        """

    def render_hand_skeleton(self,
                            frame: np.ndarray,
                            landmarks: List[Landmark],
                            color: Tuple[int, int, int]) -> np.ndarray:
        """Render hand skeleton connecting landmarks.

        Draws lines connecting the 21 hand landmarks according
        to MediaPipe's hand topology.

        Args:
            frame: Input frame
            landmarks: 21 hand landmarks
            color: BGR color

        Returns:
            Frame with rendered skeleton
        """

    def render_motion_trail(self,
                           frame: np.ndarray,
                           track_history: List[TrackedObject],
                           color: Tuple[int, int, int],
                           max_points: int = 30) -> np.ndarray:
        """Render motion trail showing recent movement.

        Draws polyline showing object's path over last N frames
        with gradient opacity (recent = opaque, old = transparent).

        Args:
            frame: Input frame
            track_history: Recent positions of object
            color: BGR color
            max_points: Maximum trail length

        Returns:
            Frame with rendered trail
        """

    def compose_frame(self,
                     frame: np.ndarray,
                     hands: List[HandData],
                     objects: List[TrackedObject],
                     instruction: Optional[Dict]) -> np.ndarray:
        """Compose complete annotated frame.

        Main entry point. Renders all AR overlays and text in
        correct layering order.

        Args:
            frame: Original video frame
            hands: Detected hands
            objects: Tracked objects
            instruction: Current instruction with text

        Returns:
            Fully annotated frame
        """
```

**Rendering Pipeline** (layer order):
1. Original frame (background)
2. Motion trails (fade into background)
3. Object masks/outlines (semi-transparent)
4. Hand skeletons (bright, visible)
5. Text overlays with drop shadows (always visible)

**Animation Techniques**:

**Breathing Effect**:
```python
# Oscillate opacity 30% → 60% → 30% over 2 seconds
phase = (frame_idx / fps) % 2.0  # 0-2 seconds
opacity = 0.3 + 0.3 * abs(np.sin(phase * np.pi))
```

**Glow Effect**:
```python
# Multiple blur passes with decreasing opacity
for i in range(3):
    blur_radius = feather_radius * (i + 1)
    alpha = glow_intensity / (i + 1)
    blurred = cv2.GaussianBlur(mask, (blur_radius*2+1, blur_radius*2+1), 0)
    frame = cv2.addWeighted(frame, 1.0, colored_blur, alpha, 0)
```

**Performance Expectations**:
- Glowing outline: 5-8ms per object
- Animated mask: 3-5ms per object
- Hand skeleton: 2-3ms per hand
- Motion trail: 1-2ms per object
- Text overlay: 3-5ms per instruction
- **Total per frame**: 20-50ms (depends on object count)

---

### 6. Single-Pass Compositor

**File**: `src/hands_on_coach/annotation/single_pass_compositor.py`

**Purpose**: Combine all rendering in one pass, eliminating two-pass bottleneck

**Key Features**:
- Direct frame-to-frame processing
- No intermediate temp video files
- Integrated text rendering (no MoviePy pass)
- Frame buffer management
- Memory-efficient streaming

**Architecture**:
```python
class SinglePassCompositor:
    """Single-pass video compositor.

    Eliminates the two-pass rendering bottleneck by combining
    highlight rendering and text overlay in a single pass.
    Streams directly to output video writer.

    Example Usage:
        compositor = SinglePassCompositor(
            renderer=ar_renderer,
            output_path="annotated.mp4"
        )

        with compositor.open_output(w, h, fps) as writer:
            for frame_idx, frame in enumerate(frames):
                annotated = compositor.process_frame(
                    frame, frame_idx, frame_data[frame_idx]
                )
                writer.write(annotated)
    """

    def __init__(self,
                 renderer: AROverlayRenderer,
                 text_font: str = cv2.FONT_HERSHEY_SIMPLEX,
                 text_size: float = 0.7):
        """Initialize compositor."""

    def render_text_overlay(self,
                           frame: np.ndarray,
                           text: str,
                           position: Tuple[int, int],
                           color: Tuple[int, int, int],
                           bg_color: Optional[Tuple[int, int, int]] = None) -> np.ndarray:
        """Render text with drop shadow and optional background.

        Args:
            frame: Input frame
            text: Text to render
            position: (x, y) top-left position
            color: Text color BGR
            bg_color: Optional background color BGR

        Returns:
            Frame with rendered text
        """

    def process_frame(self,
                     frame: np.ndarray,
                     frame_idx: int,
                     frame_data: Dict) -> np.ndarray:
        """Process single frame with all annotations.

        Main entry point for single-pass rendering.

        Args:
            frame: Original video frame
            frame_idx: Frame number (for animation phase)
            frame_data: Dict with hands, objects, instruction

        Returns:
            Fully annotated frame ready for video writer
        """
```

**Memory Management**:
- No temp video files (saves disk I/O)
- Frame buffer size: 1 frame (instead of entire video in MoviePy)
- Streaming write to output (constant memory usage)

**Performance Comparison**:

| Method | Memory Usage | Processing Time (30s video) |
|--------|--------------|----------------------------|
| Current (2-pass) | ~2GB | 60-90s |
| New (single-pass) | ~100MB | 15-25s |
| **Improvement** | **20x less** | **4x faster** |

---

## Configuration Design

### Updated Config Model

**File**: `src/hands_on_coach/config_models.py`

Add new configuration class:

```python
class ARAnnotationConfig(BaseModel):
    """AR-style annotation configuration.

    Configures the new annotation pipeline with MediaPipe hands,
    YOLO detection, ByteTrack tracking, interpolation, and AR rendering.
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

    @validator("yolo_model_size")
    def validate_model_size(cls, v):
        allowed = ["nano", "small", "medium"]
        if v not in allowed:
            raise ValueError(f"Model size must be one of {allowed}")
        return v

    @validator("interpolation_method")
    def validate_interpolation(cls, v):
        allowed = ["linear", "spline", "kalman"]
        if v not in allowed:
            raise ValueError(f"Interpolation method must be one of {allowed}")
        return v

    @validator("overlay_style")
    def validate_overlay_style(cls, v):
        allowed = ["glowing_outline", "smooth_mask", "animated"]
        if v not in allowed:
            raise ValueError(f"Overlay style must be one of {allowed}")
        return v
```

### Example Configuration File

**File**: `config/annotation/ar_style.yaml`

```yaml
# AR-Style Annotation Configuration
# Optimized for CPU-only execution with hand tracking

detection:
  # MediaPipe Hands
  use_mediapipe_hands: true
  mediapipe_confidence: 0.5

  # YOLO Object Detection
  use_yolo_detection: true
  yolo_model_size: "nano"  # nano, small, medium (nano recommended for CPU)
  yolo_confidence_threshold: 0.5
  allowed_classes:
    - person
    - bicycle
    - car
    - bottle
    - cup
    - bowl
    - scissors
    - knife
    - spoon

tracking:
  use_byte_track: true
  track_thresh: 0.5
  match_thresh: 0.8
  max_occlusion_frames: 10

interpolation:
  method: "spline"  # linear, spline, kalman
  smoothing_window: 5
  keyframe_threshold: 0.1

rendering:
  # Style
  overlay_style: "glowing_outline"  # glowing_outline, smooth_mask, animated
  animation_speed: 1.0
  glow_intensity: 0.7
  feather_radius: 5

  # Motion Trails
  show_motion_trails: true
  trail_length: 30

  # Semantic Colors (hex with alpha)
  colors:
    hands: "#00BFFF"     # Deep Sky Blue
    tools: "#00FF7F"     # Spring Green
    parts: "#FF6347"     # Tomato Red
    motion_trail: "#FFD700"  # Gold

  # Text
  text_font_size: 0.7
  text_color: "#FFFFFF"
  text_bg_color: "#000000AA"  # Semi-transparent black

performance:
  process_every_n_frames: 1  # 1=all frames, 2=skip every other
  max_fps: 30
```

---

## VLM Integration Changes

### CLI-Level VLM Configuration

The VLM analysis command supports different instruction formats and region inclusion:

```python
@app.command()
def analyze(
    video_path: Path,
    output_path: Path,
    api: str = typer.Option("gemini", help="gemini, claude, twelve_labs"),
    instruction_format: str = typer.Option(
        "per_second",
        help="per_second, per_step, continuous"
    ),
    include_regions: bool = typer.Option(
        False,
        help="Include bounding boxes (legacy, not needed for AR)"
    )
)
```

**AR System Integration:**
- Set `include_regions=False` for AR annotator (default)
- Use `instruction_format="per_second"` for frame-level instructions
- VLM focuses on text + object names only
- Semantic matcher handles object-to-detection mapping

**Backward Compatibility:**
- OpenCV annotator still works with `include_regions=True`
- Existing VLM outputs with regions are handled gracefully by AR (regions ignored)
- Migration path: Users can gradually transition from region-based to detection-based annotation

### Remove Bounding Box Dependency

**Modify**: `src/hands_on_coach/vlm_analysis/gemini_client.py`

**Changes**:
1. Update analysis prompt to NOT request bounding boxes (when `include_regions=False`)
2. Focus VLM on text instructions and object identification only
3. Simplified JSON output format

**New Prompt Template**:
```python
def _create_analysis_prompt(self) -> str:
    """Create VLM analysis prompt WITHOUT bounding box request."""
    return """
    Analyze this instructional video and generate step-by-step instructions.

    For each second of the video, provide:
    1. timestamp: Current time in seconds
    2. instruction: Clear, concise instruction text (1 sentence)
    3. objects_of_interest: List of objects involved (e.g., ["hands", "chain", "wrench"])
    4. action_type: Type of action (position, adjust, tighten, release, inspect)

    Output as JSON array with this structure:
    [
      {
        "timestamp": 0.0,
        "instruction": "Position both hands on the bicycle chain",
        "objects_of_interest": ["hands", "chain"],
        "action_type": "position"
      },
      ...
    ]

    Important:
    - One instruction per second
    - Keep instructions brief and actionable
    - Focus on what the person is doing, not where objects are located
    - Use consistent object naming
    """
```

**New Instruction Format**:
```json
[
  {
    "timestamp": 0.0,
    "instruction": "Position both hands on the bicycle chain",
    "objects_of_interest": ["hands", "chain"],
    "action_type": "position"
  },
  {
    "timestamp": 1.0,
    "instruction": "Apply tension to the chain with left hand",
    "objects_of_interest": ["hands", "chain"],
    "action_type": "adjust"
  },
  {
    "timestamp": 2.0,
    "instruction": "Insert chain tool into link with right hand",
    "objects_of_interest": ["hands", "chain", "tool"],
    "action_type": "position"
  }
]
```

### Semantic Object Matching

**New File**: `src/hands_on_coach/annotation/semantic_matcher.py`

**Purpose**: Map VLM object names to detected objects

```python
class SemanticMatcher:
    """Match VLM object names to detected/tracked objects.

    Maps natural language object names from VLM instructions
    to detected YOLO classes and MediaPipe hands.

    Example:
        matcher = SemanticMatcher()

        instruction = {"objects_of_interest": ["hands", "chain", "wrench"]}
        detected = [hand_data, yolo_detections]

        matched = matcher.match_objects_to_instruction(instruction, detected)
        # Returns: [(hand_data, "hands"), (chain_detection, "chain"), ...]
    """

    # Object name mappings
    OBJECT_MAP = {
        "hands": ["hand", "hands", "fingers"],
        "chain": ["chain", "bicycle chain"],
        "tool": ["scissors", "knife", "spoon", "bottle"],
        "bike": ["bicycle", "bike", "motorcycle"],
        "wrench": ["wrench", "tool"],
        # ... more mappings
    }

    def match_objects_to_instruction(self,
                                     instruction: Dict,
                                     hands: List[HandData],
                                     objects: List[TrackedObject]) -> List[Tuple[Any, str]]:
        """Match detected objects to instruction objects.

        Args:
            instruction: VLM instruction with objects_of_interest
            hands: Detected hands from MediaPipe
            objects: Tracked objects from YOLO+ByteTrack

        Returns:
            List of (detected_object, semantic_name) tuples
        """

    def get_semantic_color(self, object_type: str, config: ARAnnotationConfig) -> Tuple[int, int, int]:
        """Get color for object based on semantic type.

        Args:
            object_type: Semantic name (e.g., "hands", "tool")
            config: Annotation configuration with color mappings

        Returns:
            BGR color tuple
        """
```

---

## Performance Optimization Strategies

### CPU-Specific Optimizations

1. **Frame Skipping with Interpolation**:
   ```python
   # Process every 2nd frame, interpolate between
   if frame_idx % 2 == 0:
       detections = detector.detect(frame)
   else:
       detections = interpolator.predict(prev_detections, next_detections)
   ```

2. **ROI Processing**:
   ```python
   # Only process regions near previous detections
   roi = expand_bounding_box(prev_detection.box, margin=0.2)
   cropped_frame = frame[roi.y1:roi.y2, roi.x1:roi.x2]
   detections = detector.detect(cropped_frame)
   ```

3. **Adaptive Quality**:
   ```python
   # Reduce quality for fast-moving frames
   if motion_magnitude > threshold:
       yolo_conf_threshold = 0.3  # Lower = faster
   else:
       yolo_conf_threshold = 0.5  # Higher = more accurate
   ```

4. **NumPy Vectorization**:
   ```python
   # Replace Python loops with NumPy operations
   # Before (slow):
   for i in range(len(points)):
       smoothed[i] = np.mean(points[max(0,i-window):i+1])

   # After (fast):
   smoothed = np.convolve(points, np.ones(window)/window, mode='same')
   ```

5. **OpenCV Optimization**:
   ```python
   # Use OpenCV's optimized functions
   cv2.setUseOptimized(True)
   cv2.setNumThreads(4)  # Multi-threading for CPU
   ```

### Expected Performance Profile

**30-second video @ 24fps = 720 frames**

| Phase | Time (CPU-only) | Memory |
|-------|----------------|--------|
| MediaPipe Hands | 18-25s (720 × 25-35ms) | 100MB |
| YOLO Detection | 43-72s (720 × 60-100ms) | 200MB |
| ByteTrack | 1.4-3.6s (720 × 2-5ms) | 10MB |
| Interpolation | 0.2-0.5s (one-time) | 50MB |
| AR Rendering | 14-36s (720 × 20-50ms) | 100MB |
| **Total** | **77-137s** | **~300MB** |

**With Optimizations** (process every 2nd frame):
- Detection time: ~40-60s (half the frames)
- Interpolation fills gaps: +0.5s
- **Optimized Total**: ~55-95s (8-12 FPS effective)

---

## Testing Strategy

### Unit Tests

Each component gets comprehensive unit tests:

**File**: `tests/annotation/test_mediapipe_hand_tracker.py`
```python
def test_hand_detection():
    """Test MediaPipe hand detection on sample image."""
    tracker = MediaPipeHandTracker()
    frame = cv2.imread("tests/fixtures/hand_image.jpg")

    hands = tracker.track_hands(frame)

    assert len(hands) > 0, "Should detect at least one hand"
    assert len(hands[0].landmarks) == 21, "Should have 21 landmarks"
    assert hands[0].handedness in ["Left", "Right"]
    assert 0.0 <= hands[0].confidence <= 1.0

def test_landmark_smoothing():
    """Test temporal smoothing of landmarks."""
    tracker = MediaPipeHandTracker()

    # Create noisy landmark sequence
    landmarks_history = [generate_noisy_landmarks() for _ in range(10)]

    smoothed = tracker.smooth_landmarks(landmarks_history, window=5)

    # Smoothed should have less variance
    variance_before = np.var([l[0].x for l in landmarks_history])
    variance_after = np.var([smoothed[0].x])
    assert variance_after < variance_before
```

**File**: `tests/annotation/test_yolo_detector.py`
```python
def test_object_detection():
    """Test YOLO detection on sample image."""
    detector = YOLODetector(model_size="nano", confidence_threshold=0.5)
    frame = cv2.imread("tests/fixtures/bike_repair.jpg")

    detections = detector.detect_objects(frame)

    assert len(detections) > 0, "Should detect objects"
    for det in detections:
        assert det.confidence >= 0.5
        assert det.class_name in COCO_CLASSES

def test_class_filtering():
    """Test filtering to allowed classes."""
    detector = YOLODetector(allowed_classes=["bicycle", "person"])
    frame = cv2.imread("tests/fixtures/multi_object.jpg")

    detections = detector.detect_objects(frame)

    for det in detections:
        assert det.class_name in ["bicycle", "person"]
```

### Integration Tests

**File**: `tests/annotation/test_ar_pipeline_integration.py`
```python
def test_full_pipeline():
    """Test complete AR annotation pipeline."""
    # Setup
    video_path = "tests/fixtures/test_video_5s.mp4"
    instructions_path = "tests/fixtures/test_instructions.json"
    output_path = "/tmp/test_output.mp4"

    config = ARAnnotationConfig(
        use_mediapipe_hands=True,
        use_yolo_detection=True,
        yolo_model_size="nano"
    )

    annotator = ARAnnotator(config)

    # Execute
    result_path = annotator.annotate(video_path, instructions_path, output_path)

    # Verify
    assert result_path.exists()
    assert result_path.stat().st_size > 0

    # Check video properties
    cap = cv2.VideoCapture(str(result_path))
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    assert frame_count == 120  # 5s @ 24fps

    # Verify annotations are present
    ret, frame = cap.read()
    assert ret
    # Check that frame has been modified (not identical to input)
    original_cap = cv2.VideoCapture(video_path)
    ret_orig, frame_orig = original_cap.read()
    assert not np.array_equal(frame, frame_orig), "Frame should be annotated"
```

### Visual Validation Tests

**File**: `tests/annotation/test_visual_validation.py`
```python
def test_side_by_side_comparison():
    """Generate side-by-side comparison video: old vs new."""
    old_output = "tests/fixtures/old_annotation.mp4"
    new_output = "tests/fixtures/new_annotation.mp4"
    comparison_output = "tests/fixtures/comparison.mp4"

    # Create side-by-side video
    create_comparison_video(old_output, new_output, comparison_output)

    # Human review required
    print(f"Review comparison at: {comparison_output}")
    print("Expected improvements:")
    print("- Smoother highlights (no jitter)")
    print("- Accurate hand tracking")
    print("- AR-style glow effects")
    print("- Motion trails on moving objects")
```

### Performance Benchmarks

**File**: `tests/annotation/test_performance.py`
```python
def test_fps_benchmark():
    """Benchmark processing FPS on CPU."""
    video_path = "tests/fixtures/test_video_30s.mp4"
    config = ARAnnotationConfig()
    annotator = ARAnnotator(config)

    start_time = time.time()
    annotator.annotate(video_path, instructions_path, output_path)
    elapsed = time.time() - start_time

    fps = 720 / elapsed  # 720 frames in 30s video

    print(f"Processing FPS: {fps:.2f}")
    assert fps >= 5.0, "Should process at least 5 FPS on CPU"

def test_memory_usage():
    """Monitor memory usage during processing."""
    import psutil
    import os

    process = psutil.Process(os.getpid())
    mem_before = process.memory_info().rss / 1024 / 1024  # MB

    annotator = ARAnnotator(config)
    annotator.annotate(video_path, instructions_path, output_path)

    mem_after = process.memory_info().rss / 1024 / 1024  # MB
    mem_used = mem_after - mem_before

    print(f"Memory used: {mem_used:.2f} MB")
    assert mem_used < 500, "Should use less than 500MB"
```

---

## Dependencies

### New Dependencies to Add

**File**: `pyproject.toml`

```toml
[project.dependencies]
# Existing dependencies
opencv-python = "^4.10.0"
moviepy = "^1.0.3"
pydantic = "^2.5.0"
typer = "^0.9.0"
loguru = "^0.7.2"

# New dependencies for AR annotation
mediapipe = "^0.10.14"  # Hand tracking
ultralytics = "^8.3.0"  # YOLOv11
scipy = "^1.11.0"  # Spline interpolation
filterpy = "^1.4.5"  # Kalman filtering
numpy = "^1.26.0"  # Already present, but ensure version
```

### Installation

```bash
# Activate environment
source venv/bin/activate

# Install new dependencies
uv pip install mediapipe==0.10.14
uv pip install ultralytics==8.3.0
uv pip install scipy==1.11.0
uv pip install filterpy==1.4.5

# Or install all at once
uv pip install -e .
```

---

## Migration Path

### CLI Command Migration

**Week 1-4: Development**
```bash
# Both commands work during development
uv run hands-on-coach annotate video.mp4 instructions.json output.mp4 --annotator-type ar
uv run hands-on-coach annotate video.mp4 instructions.json output.mp4 --annotator-type opencv
```

**Week 5: Testing**
```bash
# Side-by-side comparison
uv run python tests/annotation/compare_annotators.py --video test.mp4

# Visual validation
uv run python tests/annotation/test_visual_validation.py
```

**Post-implementation: Default Switch**
```bash
# AR is default (no flag needed)
uv run hands-on-coach annotate video.mp4 instructions.json output.mp4

# OpenCV requires explicit flag
uv run hands-on-coach annotate video.mp4 instructions.json output.mp4 --annotator-type opencv
```

### Pipeline Migration

**Current pipeline configs (examples/):**
- Keep existing configs working
- Add new AR-enabled configs
- User chooses at runtime or via config file

**Hydra Override Examples:**
```bash
# Use AR annotator in pipeline
uv run hands-on-coach pipeline examples/pipeline.yaml annotation.method=ar

# Use OpenCV (legacy)
uv run hands-on-coach pipeline examples/pipeline.yaml annotation.method=opencv

# Multiple overrides
uv run hands-on-coach pipeline examples/pipeline.yaml \
    video_gen.api=fal \
    annotation.method=ar \
    annotation.rendering.overlay_style=animated
```

### Phase-by-Phase Migration

### Phase 1: Parallel Implementation (Week 1-2)
- Implement new components alongside existing system
- No changes to existing code
- Users can choose old or new annotator via `--annotator-type` flag
- Both annotators available in pipeline command

### Phase 2: Testing & Validation (Week 3)
- Comprehensive testing on sample videos
- Side-by-side comparisons (old vs new)
- Performance benchmarking on CPU
- User feedback collection
- Visual validation of annotation quality

### Phase 3: Default Switch (Week 4)
- Make AR annotator the default
- Keep old annotator as fallback option (`--annotator-type opencv`)
- Update documentation and examples
- Update all example configs to use AR by default

### Phase 4: Deprecation (Week 5+)
- Monitor stability in production (2-3 months)
- Remove old annotator after stability confirmed
- Final optimization pass
- Production release
- Archive OpenCV annotator code

---

## Success Metrics

### Quantitative Metrics
- [ ] Processing speed: 8-12 FPS on CPU (4x improvement)
- [ ] Hand tracking accuracy: 95%+ (21 landmarks visible)
- [ ] Object tracking persistence: 90%+ (same ID across frames)
- [ ] Memory usage: < 500MB (50% reduction)
- [ ] Annotation jitter: < 5px frame-to-frame (vs 20-50px current)

### Qualitative Metrics
- [ ] Smooth, professional-looking highlights
- [ ] No visible jitter in motion
- [ ] Clear hand skeleton visualization
- [ ] Readable motion trails
- [ ] Responsive enough for user feedback loop

---

## Future Enhancements

### Post-MVP Features
1. **GPU Acceleration**: CUDA support for SAM 2 segmentation (when GPU available)
2. **Object Classification**: Fine-tuned YOLO on tool dataset
3. **Gesture Recognition**: Classify hand gestures (grip, point, pinch)
4. **Audio Sync**: Detect audio cues for instruction timing
5. **Multi-Camera**: Support for multiple camera angles
6. **Real-time Preview**: Live annotation preview during recording

---

## References

### Academic Papers
- MediaPipe Hands: "MediaPipe Hands: On-device Real-time Hand Tracking" (2020)
- ByteTrack: "ByteTrack: Multi-Object Tracking by Associating Every Detection Box" (ECCV 2022)
- YOLOv11: Ultralytics technical report (2024)
- SAM 2: "Segment Anything in Images and Videos" (2024)

### Documentation Links
- MediaPipe: https://developers.google.com/mediapipe/solutions/vision/hand_landmarker
- Ultralytics YOLOv11: https://docs.ultralytics.com/models/yolo11/
- ByteTrack GitHub: https://github.com/FoundationVision/ByteTrack
- OpenCV: https://docs.opencv.org/4.x/
- SciPy Interpolation: https://docs.scipy.org/doc/scipy/reference/interpolate.html

---

**Document End**
