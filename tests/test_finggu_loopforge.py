"""
FingguLoopForge — Test Suite
Tests for core engine, loop types, providers, and CLI utilities.
Finggu Naming: Classes=Finggu*, Functions=finggu_*, Constants=FINGGU_*
"""

import pytest
import time
from finggu_loopforge.core.engine import (
    FingguLoopEngine, FingguLoopType, FingguLoopMemory,
    FingguLoopIteration, FingguLoopResult,
    finggu_build_initial_prompt, finggu_generate_next_prompt,
    finggu_default_verifier, finggu_estimate_tokens, finggu_estimate_cost,
    fingguFn_checkStopConditions,
    FINGGU_LOOP_MIN_QUALITY_SCORE,
)
from finggu_loopforge.loops import finggu_get_loop, FINGGU_LOOP_REGISTRY
from finggu_loopforge.providers import FingguCostEstimator, FingguLoopRecorder
from finggu_loopforge.providers.finggu_composer import FingguLoopComposer, FINGGU_COMPOSER_PRESETS


# ── Mock AI Function ──────────────────────────────────────────────────────────

FINGGU_MOCK_QUALITY = 0.88
FINGGU_MOCK_ITERATION_COUNT = 0


def fingguFn_mockAI(system: str, prompt: str) -> str:
    """Mock AI that returns increasingly better quality scores."""
    global FINGGU_MOCK_ITERATION_COUNT
    FINGGU_MOCK_ITERATION_COUNT += 1
    fingguVar_score = min(0.95, 0.60 + (FINGGU_MOCK_ITERATION_COUNT * 0.10))
    return f"""
Here is the improved code:

```python
def finggu_hello():
    return "Hello from FingguLoopForge!"

class FingguApp:
    def __init__(self):
        self.running = True
    
    def finggu_start(self):
        return "App started"
```

Analysis complete.

```json
{{
  "quality_score": {fingguVar_score:.2f},
  "issues_resolved": ["Added proper class structure", "Added docstrings"],
  "issues_remaining": {["Minor edge cases"] if fingguVar_score < 0.90 else []},
  "features_added": ["FingguApp class", "finggu_hello function"],
  "next_action": "Add error handling and tests",
  "is_complete": {str(fingguVar_score >= 0.90).lower()}
}}
```
"""


def fingguFn_mockAIReset():
    global FINGGU_MOCK_ITERATION_COUNT
    FINGGU_MOCK_ITERATION_COUNT = 0


# ── Core Engine Tests ─────────────────────────────────────────────────────────

def finggu_test_engine_runs_and_returns_result():
    fingguFn_mockAIReset()
    engine = FingguLoopEngine(ai_fn=fingguFn_mockAI, max_iterations=3)
    result = engine.finggu_run(
        goal="Build a simple Python app",
        loop_type=FingguLoopType.BUILD,
    )
    assert isinstance(result, FingguLoopResult)
    assert result.loop_type == "build"
    assert result.total_iterations >= 1
    assert result.final_output != ""


def finggu_test_engine_stops_on_quality_threshold():
    fingguFn_mockAIReset()
    engine = FingguLoopEngine(
        ai_fn=fingguFn_mockAI,
        max_iterations=20,
        quality_threshold=0.70,   # Low threshold — should stop early
    )
    result = engine.finggu_run(goal="Test goal", loop_type=FingguLoopType.BUILD)
    assert result.total_iterations < 20
    assert "quality_threshold_met" in result.exit_reason or "ai_declared_complete" in result.exit_reason


def finggu_test_engine_respects_max_iterations():
    def fingguFn_badAI(system, prompt):
        return "bad output with no quality block"  # Always low quality
    engine = FingguLoopEngine(ai_fn=fingguFn_badAI, max_iterations=3, quality_threshold=0.99)
    result = engine.finggu_run(goal="Test", loop_type=FingguLoopType.DEBUG)
    assert result.total_iterations == 3
    assert result.exit_reason == "max_iterations_reached"


def finggu_test_engine_memory_accumulates():
    fingguFn_mockAIReset()
    engine = FingguLoopEngine(ai_fn=fingguFn_mockAI, max_iterations=3)
    result = engine.finggu_run(goal="Build app", loop_type=FingguLoopType.BUILD)
    assert result.memory is not None
    assert len(result.memory.quality_history) == result.total_iterations


def finggu_test_engine_callback_fires():
    fingguFn_mockAIReset()
    fingguVar_calls = []
    def fingguFn_callback(iteration):
        fingguVar_calls.append(iteration.iteration_number)
    engine = FingguLoopEngine(ai_fn=fingguFn_mockAI, on_iteration=fingguFn_callback, max_iterations=2)
    engine.finggu_run(goal="Test", loop_type=FingguLoopType.BUILD)
    assert len(fingguVar_calls) >= 1


# ── Prompt Tests ──────────────────────────────────────────────────────────────

def finggu_test_initial_prompt_all_types():
    for lt in FingguLoopType:
        prompt = finggu_build_initial_prompt("Build a todo app", lt, "some context")
        assert "todo app" in prompt
        assert len(prompt) > 50


def finggu_test_next_prompt_low_quality():
    iteration = FingguLoopIteration(
        iteration_number=1, prompt_used="test",
        quality_score=0.40,
        issues_found=["No error handling", "Missing tests", "Bad naming"],
    )
    memory = FingguLoopMemory(goal="Build app", loop_type="build")
    next_p = finggu_generate_next_prompt(iteration, memory, FingguLoopType.BUILD)
    assert "issue" in next_p.lower() or "fix" in next_p.lower() or "rewrite" in next_p.lower()


def finggu_test_next_prompt_high_quality():
    iteration = FingguLoopIteration(
        iteration_number=5, prompt_used="test",
        quality_score=0.96,
        issues_found=[],
    )
    memory = FingguLoopMemory(goal="Build app", loop_type="build")
    next_p = finggu_generate_next_prompt(iteration, memory, FingguLoopType.BUILD)
    assert "polish" in next_p.lower() or "perfect" in next_p.lower() or "final" in next_p.lower()


# ── Verifier Tests ────────────────────────────────────────────────────────────

def finggu_test_default_verifier_parses_json_block():
    fingguVar_output = """
Here is the code.

```json
{
  "quality_score": 0.87,
  "issues_resolved": ["Fixed auth bug"],
  "issues_remaining": ["Missing tests"],
  "features_added": ["JWT auth"],
  "next_action": "Add tests",
  "is_complete": false
}
```
"""
    result = finggu_default_verifier(fingguVar_output, "Build app")
    assert result["score"] == 0.87
    assert "Missing tests" in result["issues"]
    assert "Fixed auth bug" in result["improvements"]


def finggu_test_default_verifier_fallback_heuristic():
    fingguVar_output = "Some output with no JSON block but has def and class and code blocks ``` ```"
    result = finggu_default_verifier(fingguVar_output, "Build app")
    assert 0.0 <= result["score"] <= 1.0


# ── Stop Condition Tests ──────────────────────────────────────────────────────

def finggu_test_stop_on_ai_complete():
    iteration = FingguLoopIteration(
        iteration_number=3, prompt_used="test",
        ai_output='```json\n{"is_complete": true}\n```',
        quality_score=0.92,
    )
    memory = FingguLoopMemory(goal="Test", loop_type="build")
    reason = fingguFn_checkStopConditions(iteration, memory, 0.1, 1.0, 0.85)
    assert reason == "ai_declared_complete"


def finggu_test_stop_on_cost_limit():
    iteration = FingguLoopIteration(iteration_number=5, prompt_used="t", quality_score=0.5)
    memory = FingguLoopMemory(goal="Test", loop_type="build")
    reason = fingguFn_checkStopConditions(iteration, memory, total_cost=1.5, cost_limit=1.0, quality_threshold=0.95)
    assert reason is not None and "cost_limit" in reason


def finggu_test_stop_on_stagnation():
    iteration = FingguLoopIteration(iteration_number=5, prompt_used="t", quality_score=0.75)
    memory = FingguLoopMemory(goal="Test", loop_type="build")
    memory.quality_history = [0.75, 0.75, 0.75]
    reason = fingguFn_checkStopConditions(iteration, memory, 0.0, 1.0, 0.95)
    assert reason is not None and "stagnated" in reason


# ── Loop Registry Tests ───────────────────────────────────────────────────────

def finggu_test_all_loop_types_in_registry():
    for lt in FingguLoopType:
        assert lt.value in FINGGU_LOOP_REGISTRY, f"Missing: {lt.value}"


def finggu_test_finggu_get_loop_factory():
    fingguFn_mockAIReset()
    loop = finggu_get_loop("build", ai_fn=fingguFn_mockAI)
    assert hasattr(loop, "finggu_run")


def finggu_test_finggu_get_loop_invalid():
    with pytest.raises(ValueError):
        finggu_get_loop("invalid_type", ai_fn=fingguFn_mockAI)


# ── Cost Estimator Tests ──────────────────────────────────────────────────────

def finggu_test_estimator_returns_estimate():
    estimator = FingguCostEstimator()
    estimate = estimator.finggu_estimate(
        loop_type=FingguLoopType.BUILD,
        goal="Build a blog platform",
        max_iterations=10,
    )
    assert estimate.estimated_iterations > 0
    assert estimate.total_tokens_estimated > 0
    assert isinstance(estimate.can_run_free, bool)
    assert isinstance(estimate.recommendation, str)


def finggu_test_estimator_compare_all():
    estimator = FingguCostEstimator()
    comparison = estimator.finggu_compare_all(total_tokens=10000)
    assert len(comparison) > 0
    # Should be sorted by cost ascending
    fingguVar_costs = [c["estimated_cost_usd"] for c in comparison]
    assert fingguVar_costs == sorted(fingguVar_costs)


def finggu_test_estimator_markdown():
    estimator = FingguCostEstimator()
    estimate = estimator.finggu_estimate(FingguLoopType.DEBUG, "Fix bugs", max_iterations=5)
    md = estimate.finggu_to_markdown()
    assert "DEBUG" in md
    assert "tokens" in md.lower()


# ── Composer Presets Tests ────────────────────────────────────────────────────

def finggu_test_composer_presets_exist():
    presets = FingguLoopComposer.finggu_list_presets()
    assert "full_product" in presets
    assert "ship_fast" in presets
    assert "quality_check" in presets
    assert "existing_project" in presets


def finggu_test_composer_preset_invalid():
    composer = FingguLoopComposer(ai_fn=fingguFn_mockAI)
    with pytest.raises(ValueError):
        composer.finggu_run_preset("nonexistent_preset", "Test goal")


# ── Utility Tests ─────────────────────────────────────────────────────────────

def finggu_test_token_estimator():
    fingguVar_tokens = finggu_estimate_tokens("Hello world this is a test string")
    assert fingguVar_tokens > 0
    assert fingguVar_tokens < 100


def finggu_test_cost_estimator_free():
    fingguVar_cost = finggu_estimate_cost(10000, model="gemini-flash")
    assert fingguVar_cost == 0.0


def finggu_test_loop_result_summary():
    result = FingguLoopResult(
        loop_id="test-id-123",
        loop_type="build",
        goal="Build a test app",
        status="done",
        exit_reason="quality_threshold_met",
        total_iterations=5,
        final_quality_score=0.91,
        total_tokens=5000,
        total_cost_usd=0.0,
        total_duration_seconds=45.2,
    )
    summary = result.finggu_summary()
    assert "build" in summary.upper()
    assert "91%" in summary
    assert "5,000" in summary


def finggu_test_loop_memory_context_string():
    memory = FingguLoopMemory(
        goal="Build a todo app",
        loop_type="build",
        known_issues=["Missing auth", "No tests"],
        features_completed=["CRUD operations"],
    )
    ctx = memory.finggu_to_context_string()
    assert "Build a todo app" in ctx
    assert "Missing auth" in ctx
    assert "CRUD operations" in ctx
