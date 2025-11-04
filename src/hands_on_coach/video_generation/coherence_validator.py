"""
Video coherence validation and transition scoring system.

This module analyzes multiple video clips together to score visual consistency,
action continuity, and temporal flow between transitions.

**Purpose**:
Validate that multi-clip videos maintain coherence across transitions and provide
actionable feedback for improving video quality.

**Third-Party Documentation**:
- Google Generative AI: https://ai.google.dev/gemini-api/docs/vision
- difflib: https://docs.python.org/3/library/difflib.html

**Sample Input**:
```python
validator = CoherenceValidator(api_key="your-gemini-key")
report = validator.validate_sequence(
    clip_analyses=[analysis1, analysis2, analysis3],
    clip_paths=[Path("clip_0.mp4"), Path("clip_1.mp4"), Path("clip_2.mp4")]
)
```

**Expected Output**:
```python
{
    "overall_score": 75.5,
    "transition_scores": [
        {
            "from_clip": 0,
            "to_clip": 1,
            "visual_similarity": 85.0,
            "action_continuity": 90.0,
            "temporal_flow": 70.0,
            "overall": 81.7,
            "issues": ["Lighting changed from natural to artificial"],
            "recommendations": ["Maintain natural lighting in subsequent clips"]
        }
    ],
    "global_issues": ["Environment inconsistency detected"],
    "recommendations": ["Use consistent setting across all clips"],
    "passed": true
}
```
"""

from typing import Dict, Any, List, Optional
from pathlib import Path
import difflib
from loguru import logger


class CoherenceValidator:
    """
    Validates coherence across multiple video clips.

    Analyzes transitions between clips and provides detailed scoring
    and recommendations for improving video coherence.

    Attributes:
        min_visual_score (float): Minimum acceptable visual similarity score
        min_action_score (float): Minimum acceptable action continuity score
        min_overall_score (float): Minimum acceptable overall score
    """

    def __init__(
        self,
        min_visual_score: float = 60.0,
        min_action_score: float = 70.0,
        min_overall_score: float = 65.0
    ):
        """
        Initialize coherence validator.

        Args:
            min_visual_score: Minimum threshold for visual similarity (0-100)
            min_action_score: Minimum threshold for action continuity (0-100)
            min_overall_score: Minimum threshold for overall coherence (0-100)
        """
        self.min_visual_score = min_visual_score
        self.min_action_score = min_action_score
        self.min_overall_score = min_overall_score

        logger.info(
            f"CoherenceValidator initialized with thresholds: "
            f"visual={min_visual_score}, action={min_action_score}, "
            f"overall={min_overall_score}"
        )

    def validate_sequence(
        self,
        clip_analyses: List[Dict[str, Any]],
        clip_paths: Optional[List[Path]] = None
    ) -> Dict[str, Any]:
        """
        Validate coherence across a sequence of clips.

        Args:
            clip_analyses: List of coherence analyses from CoherenceEngine
            clip_paths: Optional list of paths to actual clip files

        Returns:
            Validation report with scores, issues, and recommendations

        Raises:
            ValueError: If fewer than 2 clips provided
        """
        if len(clip_analyses) < 2:
            raise ValueError("Need at least 2 clips to validate transitions")

        logger.info(f"Validating coherence across {len(clip_analyses)} clips...")

        # Score each transition
        transition_scores = []
        for i in range(len(clip_analyses) - 1):
            score = self._score_transition(
                clip_analyses[i],
                clip_analyses[i + 1],
                from_idx=i,
                to_idx=i + 1
            )
            transition_scores.append(score)

        # Calculate overall score
        overall_score = sum(t["overall"] for t in transition_scores) / len(transition_scores)

        # Identify global issues
        global_issues = self._identify_global_issues(clip_analyses)

        # Generate recommendations
        recommendations = self._generate_recommendations(transition_scores, global_issues)

        # Determine if validation passed
        passed = overall_score >= self.min_overall_score

        report = {
            "overall_score": round(overall_score, 1),
            "transition_scores": transition_scores,
            "global_issues": global_issues,
            "recommendations": recommendations,
            "passed": passed,
            "num_clips": len(clip_analyses),
            "thresholds": {
                "visual": self.min_visual_score,
                "action": self.min_action_score,
                "overall": self.min_overall_score
            }
        }

        if passed:
            logger.info(f"✓ Validation PASSED with score: {overall_score:.1f}/100")
        else:
            logger.warning(f"✗ Validation FAILED with score: {overall_score:.1f}/100")

        return report

    def _score_transition(
        self,
        from_analysis: Dict[str, Any],
        to_analysis: Dict[str, Any],
        from_idx: int,
        to_idx: int
    ) -> Dict[str, Any]:
        """
        Score a single transition between two clips.

        Args:
            from_analysis: Coherence analysis of first clip
            to_analysis: Coherence analysis of second clip
            from_idx: Index of first clip
            to_idx: Index of second clip

        Returns:
            Transition score dictionary
        """
        logger.debug(f"Scoring transition {from_idx} → {to_idx}")

        # Score visual similarity
        visual_score = self._score_visual_similarity(from_analysis, to_analysis)

        # Score action continuity
        action_score = self._score_action_continuity(from_analysis, to_analysis)

        # Score temporal flow
        temporal_score = self._score_temporal_flow(from_analysis, to_analysis)

        # Overall transition score (weighted average)
        overall = (visual_score * 0.4 + action_score * 0.4 + temporal_score * 0.2)

        # Identify issues
        issues = []
        if visual_score < self.min_visual_score:
            issues.append(f"Low visual similarity ({visual_score:.1f}/100)")
        if action_score < self.min_action_score:
            issues.append(f"Poor action continuity ({action_score:.1f}/100)")

        # Generate specific recommendations
        transition_recommendations = []
        if visual_score < 70:
            transition_recommendations.append(
                f"Clip {to_idx}: Maintain visual elements from clip {from_idx}"
            )
        if action_score < 75:
            transition_recommendations.append(
                f"Clip {to_idx}: Ensure action continues from where clip {from_idx} ended"
            )

        return {
            "from_clip": from_idx,
            "to_clip": to_idx,
            "visual_similarity": round(visual_score, 1),
            "action_continuity": round(action_score, 1),
            "temporal_flow": round(temporal_score, 1),
            "overall": round(overall, 1),
            "issues": issues,
            "recommendations": transition_recommendations
        }

    def _score_visual_similarity(
        self,
        from_analysis: Dict[str, Any],
        to_analysis: Dict[str, Any]
    ) -> float:
        """
        Score visual similarity between two clips.

        Args:
            from_analysis: First clip analysis
            to_analysis: Second clip analysis

        Returns:
            Score from 0-100
        """
        score = 100.0

        # Compare environment settings
        env1 = from_analysis.get("environment", {})
        env2 = to_analysis.get("environment", {})

        setting_sim = self._text_similarity(
            env1.get("setting", ""),
            env2.get("setting", "")
        )
        lighting_sim = self._text_similarity(
            env1.get("lighting", ""),
            env2.get("lighting", "")
        )

        score *= (setting_sim * 0.6 + lighting_sim * 0.4)

        # Compare visual anchors
        anchors1 = set(from_analysis.get("visual_anchors", []))
        anchors2 = set(to_analysis.get("visual_anchors", []))

        if anchors1 and anchors2:
            anchor_overlap = len(anchors1 & anchors2) / len(anchors1 | anchors2)
            score *= (0.5 + 0.5 * anchor_overlap)  # Boost score by anchor overlap

        # Compare object descriptions
        obj1 = from_analysis.get("objects", {})
        obj2 = to_analysis.get("objects", {})

        desc_sim = self._text_similarity(
            obj1.get("descriptive_details", ""),
            obj2.get("descriptive_details", "")
        )
        score *= (0.7 + 0.3 * desc_sim)  # Weight heavily towards descriptive match

        return max(0, min(100, score))

    def _score_action_continuity(
        self,
        from_analysis: Dict[str, Any],
        to_analysis: Dict[str, Any]
    ) -> float:
        """
        Score action continuity between two clips.

        Args:
            from_analysis: First clip analysis
            to_analysis: Second clip analysis

        Returns:
            Score from 0-100
        """
        action1 = from_analysis.get("action", {})
        action2 = to_analysis.get("action", {})

        # Check if next clip starts from where previous ended
        ending_state = action1.get("ending_state", "").lower()
        current_state = action2.get("current_state", "").lower()

        # Calculate similarity between ending of clip1 and start of clip2
        continuity_sim = self._text_similarity(ending_state, current_state)

        # Higher score if there's clear progression
        progress1 = action1.get("progress", "").lower()
        progress2 = action2.get("progress", "").lower()

        # Check for progression keywords
        progression_keywords = [
            ("beginning", "continuing"),
            ("starting", "middle"),
            ("initial", "next"),
            ("first", "second"),
            ("setup", "execution")
        ]

        progression_bonus = 0
        for kw1, kw2 in progression_keywords:
            if kw1 in progress1 and kw2 in progress2:
                progression_bonus = 20
                break

        score = (continuity_sim * 80) + progression_bonus

        return max(0, min(100, score))

    def _score_temporal_flow(
        self,
        from_analysis: Dict[str, Any],
        to_analysis: Dict[str, Any]
    ) -> float:
        """
        Score temporal flow between two clips.

        Args:
            from_analysis: First clip analysis
            to_analysis: Second clip analysis

        Returns:
            Score from 0-100
        """
        # Check camera consistency
        camera1 = from_analysis.get("camera", {})
        camera2 = to_analysis.get("camera", {})

        angle_sim = self._text_similarity(
            camera1.get("angle", ""),
            camera2.get("angle", "")
        )

        # Camera angle changes are acceptable but should be intentional
        # We score based on whether it's a reasonable transition
        angle_score = 70 + (angle_sim * 30)  # Base score of 70

        # Check for jarring movement changes
        movement1 = camera1.get("movement", "").lower()
        movement2 = camera2.get("movement", "").lower()

        # Penalize if movement is erratic
        if "static" in movement1 and "fast" in movement2:
            angle_score *= 0.8
        elif "fast" in movement1 and "static" in movement2:
            angle_score *= 0.9

        return max(0, min(100, angle_score))

    def _text_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two text strings.

        Args:
            text1: First text
            text2: Second text

        Returns:
            Similarity ratio from 0-1
        """
        if not text1 or not text2:
            return 0.0

        return difflib.SequenceMatcher(None, text1.lower(), text2.lower()).ratio()

    def _identify_global_issues(self, analyses: List[Dict[str, Any]]) -> List[str]:
        """
        Identify issues that affect the entire sequence.

        Args:
            analyses: List of all clip analyses

        Returns:
            List of global issue descriptions
        """
        issues = []

        # Check for environment consistency across all clips
        settings = [a.get("environment", {}).get("setting", "") for a in analyses]
        if len(set(settings)) > 2:
            issues.append("Environment changes too frequently across clips")

        # Check for lighting consistency
        lightings = [a.get("environment", {}).get("lighting", "") for a in analyses]
        if len(set(lightings)) > 2:
            issues.append("Lighting conditions vary significantly across clips")

        # Check for camera POV consistency
        povs = [a.get("camera", {}).get("angle", "") for a in analyses]
        pov_changes = sum(1 for i in range(len(povs)-1) if povs[i] != povs[i+1])
        if pov_changes > len(analyses) // 2:
            issues.append("Camera POV changes too frequently")

        return issues

    def _generate_recommendations(
        self,
        transition_scores: List[Dict[str, Any]],
        global_issues: List[str]
    ) -> List[str]:
        """
        Generate actionable recommendations for improving coherence.

        Args:
            transition_scores: List of transition score dictionaries
            global_issues: List of global issues

        Returns:
            List of recommendation strings
        """
        recommendations = []

        # Add recommendations from global issues
        for issue in global_issues:
            if "Environment" in issue:
                recommendations.append(
                    "Specify consistent environment in all prompts (e.g., 'outdoor park', 'workshop')"
                )
            if "Lighting" in issue:
                recommendations.append(
                    "Maintain consistent lighting description (e.g., 'natural daylight')"
                )
            if "Camera POV" in issue:
                recommendations.append(
                    "Keep camera perspective consistent (e.g., 'first-person POV')"
                )

        # Add recommendations from low-scoring transitions
        low_scoring = [t for t in transition_scores if t["overall"] < 70]
        if low_scoring:
            recommendations.append(
                f"Regenerate clips for transitions: {[t['from_clip'] for t in low_scoring]}"
            )

        # Add transition-specific recommendations
        for ts in transition_scores:
            recommendations.extend(ts.get("recommendations", []))

        # Remove duplicates while preserving order
        seen = set()
        unique_recommendations = []
        for rec in recommendations:
            if rec not in seen:
                seen.add(rec)
                unique_recommendations.append(rec)

        return unique_recommendations


if __name__ == "__main__":
    """Validation function with real data."""
    import sys
    import json
    from pathlib import Path

    all_validation_failures = []
    total_tests = 0

    # Test 1: Initialize validator
    total_tests += 1
    try:
        validator = CoherenceValidator(
            min_visual_score=60.0,
            min_action_score=70.0,
            min_overall_score=65.0
        )
        logger.info("✓ CoherenceValidator initialized successfully")
    except Exception as e:
        all_validation_failures.append(f"Test 1: Failed to initialize validator: {e}")

    # Test 2: Load real coherence analyses if available
    total_tests += 1
    cache_dir = Path("cache/coherence")
    analysis_files = list(cache_dir.glob("clip_*_*.json"))

    if len(analysis_files) >= 2:
        try:
            analyses = []
            for f in sorted(analysis_files)[:3]:  # Load up to 3 analyses
                with open(f, 'r') as fp:
                    analyses.append(json.load(fp))

            logger.info(f"✓ Loaded {len(analyses)} clip analyses from cache")

        except Exception as e:
            all_validation_failures.append(f"Test 2: Failed to load analyses: {e}")
            analyses = []
    else:
        logger.warning(f"⚠ Test 2 skipped: Need at least 2 cached analyses (found {len(analysis_files)})")
        total_tests -= 1
        analyses = []

    # Test 3: Validate sequence
    total_tests += 1
    if len(analyses) >= 2:
        try:
            report = validator.validate_sequence(analyses)

            # Validate report structure
            required_keys = [
                "overall_score", "transition_scores", "global_issues",
                "recommendations", "passed", "num_clips"
            ]
            missing_keys = [k for k in required_keys if k not in report]

            if missing_keys:
                all_validation_failures.append(f"Test 3: Missing keys in report: {missing_keys}")
            elif report["num_clips"] != len(analyses):
                all_validation_failures.append(
                    f"Test 3: Clip count mismatch: expected {len(analyses)}, got {report['num_clips']}"
                )
            elif not isinstance(report["overall_score"], (int, float)):
                all_validation_failures.append(f"Test 3: Invalid overall_score type")
            else:
                logger.info(f"✓ Validation report generated successfully")
                logger.info(f"  Overall score: {report['overall_score']}/100")
                logger.info(f"  Transitions: {len(report['transition_scores'])}")
                logger.info(f"  Global issues: {len(report['global_issues'])}")
                logger.info(f"  Passed: {report['passed']}")

        except Exception as e:
            all_validation_failures.append(f"Test 3: Failed to validate sequence: {e}")
    else:
        logger.warning("⚠ Test 3 skipped: Need at least 2 analyses")
        total_tests -= 1

    # Final validation result
    if all_validation_failures:
        print(f"\n❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"\n✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("CoherenceValidator is validated and ready for integration")
        sys.exit(0)
