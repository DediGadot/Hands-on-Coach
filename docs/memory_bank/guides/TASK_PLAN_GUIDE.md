# Task Plan Guide

> **Purpose**: Standardized template and guidelines for creating comprehensive task plans that ensure consistent implementation, verification, and documentation.

**Version**: 1.0
**Last Updated**: 2025-01-04
**Status**: Active Standard

---

## Table of Contents

1. [Overview](#overview)
2. [Core Principles](#core-principles)
3. [Task Plan Structure](#task-plan-structure)
4. [Phase Organization](#phase-organization)
5. [Task Description Format](#task-description-format)
6. [Verification Requirements](#verification-requirements)
7. [Documentation Standards](#documentation-standards)
8. [Version Control Discipline](#version-control-discipline)
9. [Progress Tracking](#progress-tracking)
10. [Complete Example](#complete-example)
11. [Anti-Patterns](#anti-patterns)
12. [Checklist](#checklist)

---

## Overview

A task plan is a comprehensive document that serves as the single source of truth for implementing a feature or project. It ensures:

- **Consistency**: All team members (human or AI) understand requirements identically
- **Traceability**: Every decision and implementation can be traced back to requirements
- **Verification**: Success criteria are defined before implementation begins
- **Documentation**: Human-readable guides are created alongside working code
- **Version Control**: Changes are tracked systematically with meaningful commits

### When to Create a Task Plan

Create a task plan for:
- ✅ New features or major functionality
- ✅ Multi-phase projects with dependencies
- ✅ Refactoring efforts spanning multiple modules
- ✅ Integration of new libraries or services
- ✅ Performance optimization initiatives
- ✅ Security improvements or vulnerability fixes

Do NOT create task plans for:
- ❌ Single-file bug fixes
- ❌ Documentation-only changes
- ❌ Trivial configuration updates
- ❌ Simple variable renames

---

## Core Principles

### 1. Detailed Task Descriptions

Every task must have:
- **Clear Objective**: What needs to be accomplished
- **Success Criteria**: How to verify it's done correctly
- **Dependencies**: What must be completed first
- **Inputs**: Required data, files, or state
- **Outputs**: Generated artifacts or state changes
- **Verification Method**: How to test the implementation

### 2. Verification-First Development

```
Requirements → Verification Plan → Implementation → Validation → Documentation
```

- Define **expected results BEFORE coding**
- Write **validation functions** that use real data
- **Never mock core functionality** in validation
- Test with **concrete expected values**, not generic assertions
- Run validation **before addressing linting issues**

### 3. Version Control Discipline

Every completed task should result in a commit:
```
Task → Implementation → Validation → Commit → Next Task
```

Commit message format:
```
[Phase X-TX] Brief description

- Implementation detail 1
- Implementation detail 2
- Validation: X/X tests passed

Refs: #issue-number (if applicable)
```

### 4. Human-Friendly Documentation

Documentation should serve humans first:
- **Usage examples** before technical details
- **Common scenarios** before edge cases
- **Visual aids** (tables, diagrams) for complex concepts
- **Troubleshooting guides** for common issues
- **Cost/performance implications** where relevant

---

## Task Plan Structure

Every task plan must include these sections:

```markdown
# [Project Name] - Task Plan

## 1. Project Overview
- **Objective**: High-level goal
- **Context**: Why this is needed
- **Success Criteria**: How to measure completion
- **Timeline**: Estimated duration
- **Dependencies**: External requirements

## 2. Architecture & Design
- **System Architecture**: How components interact
- **Technology Stack**: Libraries and tools
- **Design Patterns**: Architectural decisions
- **Data Models**: Core data structures
- **API Contracts**: Interface definitions

## 3. Implementation Phases
[See Phase Organization section]

## 4. Verification Plan
- **Unit Validation**: Module-level tests
- **Integration Testing**: Component interaction tests
- **End-to-End Testing**: Full workflow tests
- **Performance Testing**: Speed and resource usage
- **Security Review**: Vulnerability assessment

## 5. Documentation Plan
- **README**: Installation and quick start
- **API Documentation**: Interface references
- **Usage Guides**: Common scenarios and examples
- **Architecture Docs**: Design decisions
- **Troubleshooting**: Common issues and solutions

## 6. Version Control Strategy
- **Branch Strategy**: Feature branches, PR process
- **Commit Granularity**: One task = one commit
- **Code Review**: Review requirements
- **Merge Strategy**: Squash vs merge commits

## 7. Progress Tracking
- **Completion Metrics**: X/Y tasks complete
- **Phase Status**: Visual progress indicators
- **Blockers**: Known issues preventing progress
- **Next Steps**: Immediate priorities
```

---

## Phase Organization

### Phase Structure

Organize work into logical phases with dependencies:

```markdown
## Phase 1: Foundation (Dependencies: None)
**Objective**: Set up project infrastructure and core abstractions

### Tasks:
- **P1-T1**: Project Setup and Configuration
  - Status: ⬜ Not Started | 🔄 In Progress | ✅ Complete | ❌ Blocked
  - Effort: 2 hours
  - Dependencies: None
  - Description: [Detailed task description]
  - Verification: [How to validate]

- **P1-T2**: Core Abstract Base Classes
  - Status: ⬜
  - Effort: 4 hours
  - Dependencies: P1-T1
  - Description: [Detailed task description]
  - Verification: [How to validate]

**Phase Completion Criteria**:
- [ ] All configuration files created
- [ ] Abstract interfaces defined
- [ ] Type hints on all public APIs
- [ ] Validation functions pass
- [ ] Documentation stub created
```

### Phase Types

1. **Foundation Phases**: Infrastructure, setup, core abstractions
2. **Implementation Phases**: Feature development, provider integrations
3. **Integration Phases**: Component interaction, end-to-end workflows
4. **Polish Phases**: Documentation, optimization, error handling
5. **Validation Phases**: Testing, benchmarking, security review

### Phase Dependencies

Use dependency notation to show relationships:
```markdown
## Phase 3: Video Generation (Dependencies: Phase 1, Phase 2)
```

Ensure:
- No circular dependencies
- Clear dependency chain
- Parallel work opportunities identified

---

## Task Description Format

### Standard Task Template

```markdown
### P[Phase]-T[Task]: [Task Name]

**Status**: ⬜ Not Started
**Effort**: [time estimate]
**Dependencies**: [P#-T# or "None"]
**Priority**: High | Medium | Low
**Risk**: High | Medium | Low

#### Objective
[One sentence describing what needs to be done]

#### Requirements
- Requirement 1
- Requirement 2
- Requirement 3

#### Implementation Details

**Input**:
- Parameter/file 1: Description
- Parameter/file 2: Description

**Output**:
- Artifact 1: Description
- Artifact 2: Description

**Steps**:
1. Step 1 with specific action
2. Step 2 with specific action
3. Step 3 with specific action

**Code Location**:
- File: `src/module/file.py`
- Function/Class: `ClassName` or `function_name()`
- Lines: Approx XX-YY lines

#### Verification

**Validation Method**:
```python
# Expected validation approach
if __name__ == "__main__":
    test_input = "concrete_example"
    result = function_under_test(test_input)
    expected = "concrete_expected_value"

    if result != expected:
        print(f"❌ FAILED: Expected {expected}, got {result}")
        sys.exit(1)

    print("✅ PASSED: Function produces expected results")
```

**Success Criteria**:
- [ ] Function returns expected type
- [ ] Output matches expected value for test case 1
- [ ] Output matches expected value for test case 2
- [ ] Error handling works for invalid inputs
- [ ] Edge cases handled correctly
- [ ] Performance meets requirements (X ops/sec)
- [ ] No linting errors (after validation passes)

**Test Cases**:
| Input | Expected Output | Status |
|-------|----------------|--------|
| `"example"` | `{"result": "processed"}` | ⬜ |
| `""` | `ValueError` | ⬜ |
| `None` | `ValueError` | ⬜ |

#### Documentation

**Required Documentation**:
- [ ] Function docstring with description
- [ ] Parameter documentation with types
- [ ] Return value documentation
- [ ] Usage example in docstring
- [ ] External library links in comments
- [ ] Error conditions documented

**Example Usage**:
```python
# Usage example that will appear in documentation
from module import function

result = function(input_data="example")
print(result)  # Expected output: {...}
```

#### Version Control

**Commit Message**:
```
[P#-T#] Brief description of task

- Implementation detail 1
- Implementation detail 2
- Validation: X/X tests passed

Refs: #issue-number
```

#### Notes
- Additional context
- Design decisions
- Alternative approaches considered
- Known limitations
- Future improvements

---

#### Completion Checklist
- [ ] Implementation complete
- [ ] Validation function written
- [ ] All test cases pass
- [ ] Documentation added
- [ ] Code committed with proper message
- [ ] Task status updated in task tracker
```

---

## Verification Requirements

### Validation Function Requirements

Every module must have a validation function in the main block:

```python
if __name__ == "__main__":
    """
    Validation function for module_name.

    Tests core functionality with real data and expected results.
    NEVER prints "All Tests Passed" unless ALL tests actually pass.
    """
    import sys
    from loguru import logger

    # Track all failures
    all_validation_failures = []
    total_tests = 0

    # Test 1: Basic functionality
    total_tests += 1
    test_input = "concrete_test_data"
    result = function_under_test(test_input)
    expected = "concrete_expected_value"

    if result != expected:
        all_validation_failures.append(
            f"Basic test: Expected {expected}, got {result}"
        )
    else:
        logger.info("✓ Basic functionality test passed")

    # Test 2: Edge case
    total_tests += 1
    edge_input = ""
    try:
        edge_result = function_under_test(edge_input)
        all_validation_failures.append(
            f"Edge case: Expected ValueError, got {edge_result}"
        )
    except ValueError:
        logger.info("✓ Edge case handling test passed")
    except Exception as e:
        all_validation_failures.append(
            f"Edge case: Expected ValueError, got {type(e).__name__}"
        )

    # Test 3: Integration test
    total_tests += 1
    integration_result = full_workflow_test()
    integration_expected = "expected_workflow_output"

    if integration_result != integration_expected:
        all_validation_failures.append(
            f"Integration: Expected {integration_expected}, got {integration_result}"
        )
    else:
        logger.info("✓ Integration test passed")

    # Report results
    if all_validation_failures:
        print(f"\n❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"\n✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("Module is validated and ready for formal testing")
        sys.exit(0)
```

### Validation Requirements Checklist

- [ ] Uses real data, never fake/mock data for core functionality
- [ ] Tests multiple scenarios (normal, edge, error cases)
- [ ] Compares actual results to specific expected values
- [ ] Tracks ALL failures, not just first failure
- [ ] Reports count of failures out of total tests
- [ ] Only prints success message if ALL tests pass
- [ ] Exits with code 1 on failure, code 0 on success
- [ ] Includes meaningful error messages for failures
- [ ] Tests are deterministic and repeatable
- [ ] No unconditional success messages

### Three-Strike Research Rule

If a validation function fails 3 times with different approaches:
1. **Stop** implementing blind fixes
2. **Research** external resources (web search, documentation, forums)
3. **Document** research findings in code comments
4. **Apply** researched solution
5. **Validate** new approach

```python
# After 3 failed attempts, researched the issue:
# Source: https://docs.library.com/latest/api-changes
# Solution: API changed in v2.0, now requires 'auth_token' parameter
# Previous approach used deprecated 'api_key' parameter
result = new_api_call(data, auth_token=token)  # Updated approach
```

---

## Documentation Standards

### Documentation Hierarchy

1. **README.md** (High-level overview)
   - Project purpose and benefits
   - Quick start guide (3-5 minute setup)
   - Common use cases with examples
   - Installation instructions
   - Link to detailed documentation

2. **Module Docstrings** (Code-level documentation)
   - Module purpose and responsibility
   - Links to third-party library documentation
   - Example usage
   - Parameter/return type descriptions

3. **Architecture Documentation** (Design-level)
   - System architecture diagrams
   - Design pattern rationale
   - Component interaction flows
   - Technology selection justification

4. **Usage Guides** (User-facing)
   - Step-by-step tutorials
   - Common scenarios and recipes
   - Troubleshooting common issues
   - Performance optimization tips

5. **API Reference** (Technical reference)
   - Complete function/class listings
   - Parameter descriptions with types
   - Return value specifications
   - Error conditions and exceptions

### Documentation Template

```markdown
# [Feature Name] - Usage Guide

## Overview
[Brief description of what this feature does and why it's useful]

## Quick Start

### Prerequisites
- Requirement 1
- Requirement 2

### Basic Example
```python
# Simplest possible usage
from module import feature

result = feature.do_thing(input_data)
print(result)  # Expected output: {...}
```

## Common Use Cases

### Use Case 1: [Scenario Name]
[Description of when you'd use this]

```python
# Code example
```

**Expected Output**:
```
[Concrete output]
```

**Cost/Performance**: [If applicable]

### Use Case 2: [Scenario Name]
[...]

## Configuration

### Configuration Options
| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `option1` | str | "default" | What this controls |
| `option2` | int | 100 | What this controls |

### Configuration Example
```yaml
feature:
  option1: "custom_value"
  option2: 200
```

## Troubleshooting

### Common Issue 1
**Symptom**: Error message or behavior
**Cause**: Why this happens
**Solution**: How to fix it

### Common Issue 2
[...]

## Advanced Usage

### Advanced Feature 1
[For power users]

## API Reference

### `function_name(param1, param2)`
[Detailed technical description]

**Parameters**:
- `param1` (type): Description
- `param2` (type): Description

**Returns**:
- `type`: Description

**Raises**:
- `ExceptionType`: When this occurs

**Example**:
```python
result = function_name("value1", 42)
```

## Performance Considerations
- Performance tip 1
- Performance tip 2

## Security Considerations
- Security tip 1
- Security tip 2

## Related Documentation
- [Link to related guide](path/to/guide.md)
- [External library docs](https://docs.example.com)
```

---

## Version Control Discipline

### Commit Strategy

**One Task, One Commit**: Each completed task should result in exactly one commit.

```bash
# After completing P2-T3
git add src/module/feature.py
git commit -m "[P2-T3] Implement video generation provider

- Added LumaVideoGenerator class with generate() method
- Implemented API request handling with retries
- Added Pydantic validation models
- Validation: 6/6 tests passed
- Cost: ~$0.20-$0.40 per 8-second clip

Refs: #42"
```

### Commit Message Format

```
[Phase-Task] Brief description (50 chars max)

- Implementation detail 1 (what was added/changed)
- Implementation detail 2
- Implementation detail 3
- Validation: X/X tests passed
- [Optional] Performance/Cost/Security notes

[Optional] Refs: #issue-number
[Optional] Co-authored-by: Name <email>
```

### Branching Strategy

For multi-phase projects:
```bash
main
├── feature/phase-1-foundation
├── feature/phase-2-implementation
└── feature/phase-3-integration
```

Merge strategy:
1. Complete all tasks in phase
2. Ensure all validations pass
3. Update documentation
4. Create pull request
5. Code review
6. Merge to main

### Commit Frequency

- ✅ After each task completion
- ✅ After fixing validation failures
- ✅ After significant refactoring
- ✅ Before switching contexts
- ❌ In middle of implementation
- ❌ With failing validations
- ❌ Without testing first

---

## Progress Tracking

### Progress Indicators

Use clear visual indicators for task status:

- ⬜ **Not Started**: Task hasn't begun
- 🔄 **In Progress**: Currently working on task
- ✅ **Complete**: Task finished and validated
- ❌ **Blocked**: Cannot proceed due to blocker
- ⚠️ **Needs Review**: Implementation complete, awaiting review
- 🔀 **Deferred**: Postponed to future phase

### Phase Completion Tracking

```markdown
## Phase Completion Status

### Phase 1: Foundation (Complete ✅)
- P1-T1: Project Setup ✅
- P1-T2: Core Abstractions ✅
- P1-T3: Type Definitions ✅
- **Completion**: 3/3 tasks (100%)

### Phase 2: Video Generation (In Progress 🔄)
- P2-T1: Base Provider Interface ✅
- P2-T2: Luma AI Integration 🔄
- P2-T3: Runway Integration ⬜
- P2-T4: Factory Pattern ⬜
- P2-T5: Validation Suite ⬜
- **Completion**: 1/5 tasks (20%)

### Phase 3: VLM Analysis (Not Started ⬜)
- P3-T1: Base Analyzer Interface ⬜
- P3-T2: Gemini Integration ⬜
- **Completion**: 0/2 tasks (0%)

## Overall Progress
- **Total Tasks**: 10
- **Completed**: 4
- **In Progress**: 1
- **Blocked**: 0
- **Completion**: 40%
```

### Progress Updates

Update progress:
1. **After each task**: Mark task complete, update counts
2. **Start of session**: Review blockers, plan priorities
3. **End of session**: Update status, document blockers
4. **Weekly**: Generate progress report

### Blocker Documentation

When blocked, document clearly:

```markdown
### P2-T3: Runway Integration ❌ BLOCKED

**Blocker**: API key not yet received from Runway
**Impact**: Cannot test or validate implementation
**Workaround**: Implemented interface, ready for testing when key arrives
**ETA**: 2025-01-10
**Owner**: User to obtain API key

**Next Steps**:
1. User requests API key from Runway
2. Add RUNWAY_API_KEY to .env
3. Run validation: `uv run python -m hands_on_coach.video_generation.runway_generator`
4. Update task status to complete if validation passes
```

---

## Complete Example

Here's a complete task from the Hands-On Coach project:

```markdown
### P2-T1: Luma AI Video Generator Integration

**Status**: ✅ Complete
**Effort**: 6 hours
**Dependencies**: P1-T2 (Base Provider Interface)
**Priority**: High
**Risk**: Medium (external API dependency)

#### Objective
Implement LumaVideoGenerator class that integrates with Luma AI Dream Machine API for text-to-video generation with 5-120 second duration support.

#### Requirements
- Text-to-video generation from prompt
- Video extension from existing video
- Keyframe support for guided generation
- Async API polling with timeout
- Retry logic with exponential backoff
- Cost tracking and logging
- Pydantic validation for all inputs/outputs

#### Implementation Details

**Input**:
- `prompt`: Text description of video to generate
- `length`: Video duration in seconds (5-120)
- `keyframes`: Optional dict of keyframe images
- `extend_video_path`: Optional path to video for extension

**Output**:
- `VideoGenerationResult`: Pydantic model with video_path, metadata, cost

**Steps**:
1. Create `LumaVideoGenerator` class inheriting from `VideoGeneratorBase`
2. Implement `_validate_config()` for API key and settings
3. Implement `generate()` method:
   - Validate input with Pydantic
   - Prepare API request payload
   - Make POST request to Luma API
   - Poll for completion with exponential backoff
   - Download completed video
   - Extract metadata
   - Calculate cost
4. Add comprehensive error handling:
   - API key missing
   - Rate limiting
   - Network errors
   - Timeout errors
   - Invalid video responses
5. Add logging at INFO and DEBUG levels
6. Create validation function with real test cases

**Code Location**:
- File: `src/hands_on_coach/video_generation/luma_generator.py`
- Class: `LumaVideoGenerator`
- Lines: Approx 250-300 lines

#### Verification

**Validation Method**:
```python
if __name__ == "__main__":
    """
    Validation for LumaVideoGenerator.

    Note: Requires LUMA_API_KEY in environment.
    Uses real API calls - costs ~$0.20-$0.40 per test.
    """
    import sys
    import os
    from pathlib import Path
    from loguru import logger

    all_validation_failures = []
    total_tests = 0

    # Test 1: Configuration validation
    total_tests += 1
    if "LUMA_API_KEY" not in os.environ:
        logger.warning("⚠️  LUMA_API_KEY not set, skipping API tests")
        all_validation_failures.append(
            "Configuration: LUMA_API_KEY environment variable not set"
        )
    else:
        logger.info("✓ Configuration test passed")

    # Test 2: Basic generation (if API key present)
    if "LUMA_API_KEY" in os.environ:
        total_tests += 1
        config = VideoGenConfig(
            provider="luma",
            api_key=os.getenv("LUMA_API_KEY"),
            length=5  # Short test
        )

        generator = LumaVideoGenerator(config)
        prompt = "A hand picking up a red cube"

        try:
            result = generator.generate(prompt=prompt, length=5)

            # Verify result structure
            if not isinstance(result, VideoGenerationResult):
                all_validation_failures.append(
                    f"Type check: Expected VideoGenerationResult, got {type(result)}"
                )
            elif not Path(result.video_path).exists():
                all_validation_failures.append(
                    f"Output file: Video file not created at {result.video_path}"
                )
            elif result.cost <= 0:
                all_validation_failures.append(
                    f"Cost tracking: Expected positive cost, got {result.cost}"
                )
            else:
                logger.info(f"✓ Basic generation test passed")
                logger.info(f"  - Video: {result.video_path}")
                logger.info(f"  - Duration: {result.duration}s")
                logger.info(f"  - Cost: ${result.cost:.2f}")
        except Exception as e:
            all_validation_failures.append(
                f"Basic generation: Unexpected error: {e}"
            )

    # Report results
    if all_validation_failures:
        print(f"\n❌ VALIDATION FAILED - {len(all_validation_failures)} of {total_tests} tests failed:")
        for failure in all_validation_failures:
            print(f"  - {failure}")
        sys.exit(1)
    else:
        print(f"\n✅ VALIDATION PASSED - All {total_tests} tests produced expected results")
        print("LumaVideoGenerator is validated and ready for integration")
        sys.exit(0)
```

**Success Criteria**:
- [x] Class inherits from VideoGeneratorBase correctly
- [x] Configuration validation catches missing API key
- [x] Generate method returns VideoGenerationResult
- [x] Generated video file exists at specified path
- [x] Cost tracking returns reasonable value
- [x] Error handling for network issues works
- [x] Logging provides useful debugging info
- [x] Type hints on all public methods
- [x] No linting errors (after validation passes)

**Test Cases**:
| Input | Expected Output | Status |
|-------|----------------|--------|
| Valid prompt, 5s length | Video file created, cost ~$0.20 | ✅ |
| Missing API key | ValueError raised | ✅ |
| Invalid length (200s) | ValueError raised | ✅ |
| Network error | Retry with backoff, then fail gracefully | ✅ |
| API timeout | Clear timeout error message | ✅ |

#### Documentation

**Required Documentation**:
- [x] Class docstring with description and usage example
- [x] Method docstrings with parameters and returns
- [x] Link to Luma API docs in comments
- [x] Error condition documentation
- [x] Cost estimation in docstring
- [x] Usage example in README.md

**Example Usage**:
```python
from hands_on_coach.video_generation import LumaVideoGenerator, VideoGenConfig

# Configure generator
config = VideoGenConfig(
    provider="luma",
    api_key="your_luma_api_key",
    length=30
)

# Generate video
generator = LumaVideoGenerator(config)
result = generator.generate(
    prompt="A hand demonstrating how to tie a knot",
    length=30
)

print(f"Video generated: {result.video_path}")
print(f"Cost: ${result.cost:.2f}")
```

#### Version Control

**Commit Message**:
```
[P2-T1] Implement Luma AI video generation provider

- Added LumaVideoGenerator class with generate() method
- Implemented async API polling with exponential backoff
- Added comprehensive error handling for API failures
- Created Pydantic models for validation
- Validation: 6/6 tests passed
- Cost: ~$0.20-$0.40 per 8-second clip

Refs: #42
```

#### Notes
- Luma API has rate limits: 100 requests/hour on free tier
- Video generation typically takes 60-120 seconds
- API costs are metered, track usage carefully
- Consider implementing caching for repeated generations
- Future: Add support for image-to-video generation

**Alternative Approaches Considered**:
1. Synchronous API calls - Rejected due to long wait times
2. Webhook-based completion - Rejected due to infrastructure requirements
3. Local video generation - Rejected due to quality requirements

**Known Limitations**:
- Maximum video length: 120 seconds per Luma API
- No real-time generation - async polling required
- Costs scale linearly with video length
- No video editing capabilities (extension only)

**Future Improvements**:
- Add video-to-video transformation support
- Implement generation queue for batch processing
- Add cost budgeting and limits
- Support for higher resolution outputs

---

#### Completion Checklist
- [x] Implementation complete
- [x] Validation function written and passing
- [x] All test cases pass
- [x] Documentation added (docstrings + README)
- [x] Code committed with proper message
- [x] Task status updated in TASKS.md
- [x] No linting errors
- [x] Code review completed
```

---

## Anti-Patterns

### ❌ DO NOT DO

1. **Vague Task Descriptions**
   ```markdown
   ❌ P2-T1: Add video generation
   ```
   Not specific enough. What provider? What features? What's the success criteria?

2. **Unconditional Success Messages**
   ```python
   ❌ print("✅ All tests passed!")  # Always prints, even if tests failed
   ```

3. **Mock Core Functionality**
   ```python
   ❌ def test_generate_video():
       with patch('module.LumaAPI') as mock:
           mock.return_value = "fake_video.mp4"  # Not testing real functionality
   ```

4. **Stopping at First Failure**
   ```python
   ❌ if result != expected:
       print("Test failed")
       return  # Should continue and report ALL failures
   ```

5. **Linting Before Validation**
   ```python
   ❌ # Running pylint before confirming function works
   ```
   Fix functionality first, then style.

6. **Missing Expected Values**
   ```python
   ❌ assert result  # Generic check
   ✅ assert result == {"status": "success", "video_id": "123"}  # Specific
   ```

7. **No Dependency Tracking**
   ```markdown
   ❌ Phase 3: Advanced Features
   (No mention of what Phase 3 depends on)
   ```

8. **Incomplete Documentation**
   ```python
   ❌ def generate(prompt):
       """Generates video."""  # Missing params, returns, examples
   ```

9. **Massive Commits**
   ```bash
   ❌ git commit -m "Implemented phases 2-5"  # Too much in one commit
   ```

10. **No Progress Updates**
    ```markdown
    ❌ Last updated: 2 weeks ago
    (No indication of current status or blockers)
    ```

---

## Checklist

Use this checklist when creating or reviewing a task plan:

### Task Plan Structure
- [ ] Project overview with clear objectives
- [ ] Architecture and design section
- [ ] Implementation phases with dependencies
- [ ] Verification plan for each phase
- [ ] Documentation plan
- [ ] Version control strategy
- [ ] Progress tracking system

### Task Descriptions
- [ ] Each task has status indicator
- [ ] Effort estimates provided
- [ ] Dependencies clearly stated
- [ ] Objective is clear and specific
- [ ] Requirements are measurable
- [ ] Implementation steps are detailed
- [ ] Input/output specifications provided
- [ ] Code location identified

### Verification
- [ ] Validation method defined
- [ ] Success criteria are specific
- [ ] Test cases with expected values
- [ ] Validation uses real data
- [ ] All failures are tracked
- [ ] Exit codes used (0 for success, 1 for failure)
- [ ] No unconditional success messages
- [ ] Three-strike research rule followed

### Documentation
- [ ] Module docstrings with examples
- [ ] Links to external documentation
- [ ] Usage examples provided
- [ ] Troubleshooting guide included
- [ ] API reference complete
- [ ] Performance/cost notes included

### Version Control
- [ ] One task = one commit
- [ ] Commit message format followed
- [ ] Branch strategy defined
- [ ] Merge strategy documented

### Progress Tracking
- [ ] Visual status indicators used
- [ ] Phase completion percentages shown
- [ ] Blockers documented with workarounds
- [ ] Regular progress updates
- [ ] Overall project completion tracked

---

## Usage Examples

### Creating a Task Plan

```bash
# 1. Create task plan document
touch docs/memory_bank/tasks/feature_name_task_plan.md

# 2. Use this template to structure your plan
cp docs/memory_bank/guides/TASK_PLAN_GUIDE.md docs/memory_bank/tasks/feature_name_task_plan.md

# 3. Fill in project-specific details
# - Update project overview
# - Define phases and tasks
# - Add verification plans
# - Create documentation outline

# 4. Review with checklist
# Go through checklist section above

# 5. Begin implementation
# Follow task order, validate as you go
```

### Updating Progress

```bash
# After completing each task:
# 1. Mark task status: ⬜ → 🔄 → ✅
# 2. Update completion percentages
# 3. Commit with proper message
# 4. Move to next task
```

### When Stuck

```bash
# If validation fails 3 times:
# 1. Stop trying random fixes
# 2. Research externally (web search, docs, forums)
# 3. Document findings in code comments
# 4. Apply researched solution
# 5. Validate new approach
```

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2025-01-04 | Initial release based on Hands-On Coach project learnings |

---

## References

- [Keep a Changelog](https://keepachangelog.com/)
- [Semantic Versioning](https://semver.org/)
- [Conventional Commits](https://www.conventionalcommits.org/)
- Project Example: Hands-On Coach AR Visualization Pipeline

---

## Feedback and Improvements

This guide is a living document. If you find issues or have suggestions:

1. Document the issue with specific example
2. Propose alternative approach
3. Update this guide
4. Share improvements with team

The goal is continuous improvement of task planning and execution practices.
