"""
FingguLoopForge — All 8 Loop Types
Pre-configured loop classes. Just instantiate and call .finggu_run()

BuildLoop    → Write a project from scratch, self-improve
DebugLoop    → Find bugs, fix, re-test until zero errors
FeatureLoop  → Scan code, auto-add missing features
ReviewLoop   → Code quality + security + performance
TestLoop     → Write tests, run, fix failures automatically
DocLoop      → Generate full documentation from code
RefactorLoop → Clean code structure without breaking anything
DeployLoop   → Check deployment readiness, fix configs

Finggu Naming: Classes=Finggu*, Functions=finggu_*, Constants=FINGGU_*
"""

from typing import Optional, Callable
from ..core.engine import (
    FingguLoopEngine, FingguLoopType, FingguLoopResult,
    FINGGU_LOOP_MAX_ITERATIONS, FINGGU_LOOP_MIN_QUALITY_SCORE,
)


class FingguBuildLoop:
    """
    Writes a complete software project from ONE goal prompt.
    Iterates until the code is production-ready.

    Usage:
        loop = FingguBuildLoop(ai_fn=my_ai_call)
        result = loop.finggu_run("Build a FastAPI REST API with JWT auth and SQLite")
        print(result.final_output)
    """
    FINGGU_LOOP_TYPE = FingguLoopType.BUILD
    FINGGU_DEFAULT_ITERATIONS = 15
    FINGGU_DEFAULT_QUALITY = 0.85

    def __init__(self, ai_fn: Callable, verify_fn: Optional[Callable] = None, on_iteration: Optional[Callable] = None):
        self._fingguVar_engine = FingguLoopEngine(
            ai_fn=ai_fn, verify_fn=verify_fn, on_iteration=on_iteration,
            max_iterations=self.FINGGU_DEFAULT_ITERATIONS,
            quality_threshold=self.FINGGU_DEFAULT_QUALITY,
        )

    def finggu_run(self, goal: str, context: str = "") -> FingguLoopResult:
        return self._fingguVar_engine.finggu_run(
            goal=goal, loop_type=self.FINGGU_LOOP_TYPE, initial_context=context
        )


class FingguDebugLoop:
    """
    Takes broken/buggy code and loops until all bugs are fixed.
    Runs static analysis, identifies issues, rewrites, verifies.

    Usage:
        loop = FingguDebugLoop(ai_fn=my_ai_call)
        result = loop.finggu_run("Fix all bugs", context=broken_code)
    """
    FINGGU_LOOP_TYPE = FingguLoopType.DEBUG
    FINGGU_DEFAULT_ITERATIONS = 8
    FINGGU_DEFAULT_QUALITY = 0.90

    def __init__(self, ai_fn: Callable, verify_fn: Optional[Callable] = None, on_iteration: Optional[Callable] = None):
        self._fingguVar_engine = FingguLoopEngine(
            ai_fn=ai_fn, verify_fn=verify_fn, on_iteration=on_iteration,
            max_iterations=self.FINGGU_DEFAULT_ITERATIONS,
            quality_threshold=self.FINGGU_DEFAULT_QUALITY,
        )

    def finggu_run(self, goal: str, context: str = "") -> FingguLoopResult:
        return self._fingguVar_engine.finggu_run(
            goal=goal, loop_type=self.FINGGU_LOOP_TYPE, initial_context=context
        )


class FingguFeatureLoop:
    """
    Scans existing code and autonomously adds missing features.
    AI decides what to add — you don't need to specify features.

    Usage:
        loop = FingguFeatureLoop(ai_fn=my_ai_call)
        result = loop.finggu_run("Improve this API", context=existing_code)
    """
    FINGGU_LOOP_TYPE = FingguLoopType.FEATURE
    FINGGU_DEFAULT_ITERATIONS = 10
    FINGGU_DEFAULT_QUALITY = 0.82

    def __init__(self, ai_fn: Callable, verify_fn: Optional[Callable] = None, on_iteration: Optional[Callable] = None):
        self._fingguVar_engine = FingguLoopEngine(
            ai_fn=ai_fn, verify_fn=verify_fn, on_iteration=on_iteration,
            max_iterations=self.FINGGU_DEFAULT_ITERATIONS,
            quality_threshold=self.FINGGU_DEFAULT_QUALITY,
        )

    def finggu_run(self, goal: str, context: str = "") -> FingguLoopResult:
        return self._fingguVar_engine.finggu_run(
            goal=goal, loop_type=self.FINGGU_LOOP_TYPE, initial_context=context
        )


class FingguReviewLoop:
    """
    Deep code review for quality, security, and performance.
    Rates code, finds issues, prioritizes by severity, fixes critical ones.

    Usage:
        loop = FingguReviewLoop(ai_fn=my_ai_call)
        result = loop.finggu_run("Review and fix this code", context=code)
    """
    FINGGU_LOOP_TYPE = FingguLoopType.REVIEW
    FINGGU_DEFAULT_ITERATIONS = 6
    FINGGU_DEFAULT_QUALITY = 0.88

    def __init__(self, ai_fn: Callable, verify_fn: Optional[Callable] = None, on_iteration: Optional[Callable] = None):
        self._fingguVar_engine = FingguLoopEngine(
            ai_fn=ai_fn, verify_fn=verify_fn, on_iteration=on_iteration,
            max_iterations=self.FINGGU_DEFAULT_ITERATIONS,
            quality_threshold=self.FINGGU_DEFAULT_QUALITY,
        )

    def finggu_run(self, goal: str, context: str = "") -> FingguLoopResult:
        return self._fingguVar_engine.finggu_run(
            goal=goal, loop_type=self.FINGGU_LOOP_TYPE, initial_context=context
        )


class FingguTestLoop:
    """
    Writes comprehensive tests, simulates running them,
    fixes failures, and loops until all tests pass.

    Usage:
        loop = FingguTestLoop(ai_fn=my_ai_call)
        result = loop.finggu_run("Write full test suite", context=code)
    """
    FINGGU_LOOP_TYPE = FingguLoopType.TEST
    FINGGU_DEFAULT_ITERATIONS = 8
    FINGGU_DEFAULT_QUALITY = 0.90

    def __init__(self, ai_fn: Callable, verify_fn: Optional[Callable] = None, on_iteration: Optional[Callable] = None):
        self._fingguVar_engine = FingguLoopEngine(
            ai_fn=ai_fn, verify_fn=verify_fn, on_iteration=on_iteration,
            max_iterations=self.FINGGU_DEFAULT_ITERATIONS,
            quality_threshold=self.FINGGU_DEFAULT_QUALITY,
        )

    def finggu_run(self, goal: str, context: str = "") -> FingguLoopResult:
        return self._fingguVar_engine.finggu_run(
            goal=goal, loop_type=self.FINGGU_LOOP_TYPE, initial_context=context
        )


class FingguDocLoop:
    """
    Reads your code and generates complete documentation:
    README, API docs, inline comments, usage examples.

    Usage:
        loop = FingguDocLoop(ai_fn=my_ai_call)
        result = loop.finggu_run("Document this project", context=code)
    """
    FINGGU_LOOP_TYPE = FingguLoopType.DOC
    FINGGU_DEFAULT_ITERATIONS = 5
    FINGGU_DEFAULT_QUALITY = 0.85

    def __init__(self, ai_fn: Callable, verify_fn: Optional[Callable] = None, on_iteration: Optional[Callable] = None):
        self._fingguVar_engine = FingguLoopEngine(
            ai_fn=ai_fn, verify_fn=verify_fn, on_iteration=on_iteration,
            max_iterations=self.FINGGU_DEFAULT_ITERATIONS,
            quality_threshold=self.FINGGU_DEFAULT_QUALITY,
        )

    def finggu_run(self, goal: str, context: str = "") -> FingguLoopResult:
        return self._fingguVar_engine.finggu_run(
            goal=goal, loop_type=self.FINGGU_LOOP_TYPE, initial_context=context
        )


class FingguRefactorLoop:
    """
    Improves code structure, naming, patterns, and readability.
    Never breaks functionality. Shows before/after for every change.

    Usage:
        loop = FingguRefactorLoop(ai_fn=my_ai_call)
        result = loop.finggu_run("Refactor to clean architecture", context=code)
    """
    FINGGU_LOOP_TYPE = FingguLoopType.REFACTOR
    FINGGU_DEFAULT_ITERATIONS = 6
    FINGGU_DEFAULT_QUALITY = 0.85

    def __init__(self, ai_fn: Callable, verify_fn: Optional[Callable] = None, on_iteration: Optional[Callable] = None):
        self._fingguVar_engine = FingguLoopEngine(
            ai_fn=ai_fn, verify_fn=verify_fn, on_iteration=on_iteration,
            max_iterations=self.FINGGU_DEFAULT_ITERATIONS,
            quality_threshold=self.FINGGU_DEFAULT_QUALITY,
        )

    def finggu_run(self, goal: str, context: str = "") -> FingguLoopResult:
        return self._fingguVar_engine.finggu_run(
            goal=goal, loop_type=self.FINGGU_LOOP_TYPE, initial_context=context
        )


class FingguDeployLoop:
    """
    Checks your project for production deployment readiness.
    Validates Dockerfile, env vars, CI/CD, health checks, and security.

    Usage:
        loop = FingguDeployLoop(ai_fn=my_ai_call)
        result = loop.finggu_run("Make this production-ready", context=project_files)
    """
    FINGGU_LOOP_TYPE = FingguLoopType.DEPLOY
    FINGGU_DEFAULT_ITERATIONS = 5
    FINGGU_DEFAULT_QUALITY = 0.90

    def __init__(self, ai_fn: Callable, verify_fn: Optional[Callable] = None, on_iteration: Optional[Callable] = None):
        self._fingguVar_engine = FingguLoopEngine(
            ai_fn=ai_fn, verify_fn=verify_fn, on_iteration=on_iteration,
            max_iterations=self.FINGGU_DEFAULT_ITERATIONS,
            quality_threshold=self.FINGGU_DEFAULT_QUALITY,
        )

    def finggu_run(self, goal: str, context: str = "") -> FingguLoopResult:
        return self._fingguVar_engine.finggu_run(
            goal=goal, loop_type=self.FINGGU_LOOP_TYPE, initial_context=context
        )


# ── Convenience registry ──────────────────────────────────────────────────────

FINGGU_LOOP_REGISTRY: dict = {
    "build":    FingguBuildLoop,
    "debug":    FingguDebugLoop,
    "feature":  FingguFeatureLoop,
    "review":   FingguReviewLoop,
    "test":     FingguTestLoop,
    "doc":      FingguDocLoop,
    "refactor": FingguRefactorLoop,
    "deploy":   FingguDeployLoop,
}


def finggu_get_loop(loop_type: str, ai_fn: Callable, **kwargs):
    """Factory: get any loop by string name."""
    fingguVar_cls = FINGGU_LOOP_REGISTRY.get(loop_type.lower())
    if not fingguVar_cls:
        raise ValueError(
            f"Unknown loop type '{loop_type}'. "
            f"Available: {list(FINGGU_LOOP_REGISTRY.keys())}"
        )
    return fingguVar_cls(ai_fn=ai_fn, **kwargs)
