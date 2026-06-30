"""
FingguLoopForge — FingguLoopComposer
Chain multiple loops into a single mega-workflow.

Example mega-workflow:
    BuildLoop("Build a FastAPI app")
        → DebugLoop(output of BuildLoop)
        → TestLoop(output of DebugLoop)
        → DocLoop(output of TestLoop)
        → DeployLoop(output of DocLoop)

One goal. Five loops. Fully autonomous. Production-ready output.

Finggu Naming: Classes=Finggu*, Functions=finggu_*, Constants=FINGGU_*
"""

import time
from dataclasses import dataclass, field
from typing import Optional, Callable
from ..core.engine import FingguLoopEngine, FingguLoopType, FingguLoopResult

FINGGU_COMPOSER_PRESETS: dict = {
    "full_product": [
        FingguLoopType.BUILD,
        FingguLoopType.DEBUG,
        FingguLoopType.FEATURE,
        FingguLoopType.TEST,
        FingguLoopType.DOC,
        FingguLoopType.DEPLOY,
    ],
    "quality_check": [
        FingguLoopType.REVIEW,
        FingguLoopType.DEBUG,
        FingguLoopType.REFACTOR,
        FingguLoopType.TEST,
    ],
    "ship_fast": [
        FingguLoopType.BUILD,
        FingguLoopType.DEBUG,
        FingguLoopType.DEPLOY,
    ],
    "existing_project": [
        FingguLoopType.REVIEW,
        FingguLoopType.FEATURE,
        FingguLoopType.REFACTOR,
        FingguLoopType.TEST,
        FingguLoopType.DOC,
    ],
}


@dataclass
class FingguComposerStep:
    """One loop step inside a composed workflow."""
    loop_type: FingguLoopType
    max_iterations: int = 10
    quality_threshold: float = 0.80
    skip_if_score_above: float = 1.1   # Skip this step if previous score exceeds this
    label: str = ""

    def __post_init__(self):
        if not self.label:
            self.label = self.loop_type.value.upper()


@dataclass
class FingguComposerResult:
    """Result of a full composed multi-loop workflow."""
    workflow_name: str
    goal: str
    steps_completed: int
    steps_skipped: int
    steps_failed: int
    loop_results: list = field(default_factory=list)
    final_output: str = ""
    final_quality_score: float = 0.0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    total_duration_seconds: float = 0.0

    def finggu_summary(self) -> str:
        fingguVar_lines = [
            f"🔗 FingguLoopComposer — {self.workflow_name}",
            f"Goal: {self.goal[:80]}",
            f"Steps: {self.steps_completed} done, {self.steps_skipped} skipped, {self.steps_failed} failed",
            f"Final quality: {self.final_quality_score:.0%}",
            f"Total tokens: {self.total_tokens:,} | Cost: ${self.total_cost_usd:.4f} | Time: {self.total_duration_seconds:.1f}s",
        ]
        return "\n".join(fingguVar_lines)

    def finggu_to_dict(self) -> dict:
        return {
            "workflow_name": self.workflow_name,
            "goal": self.goal,
            "steps_completed": self.steps_completed,
            "steps_skipped": self.steps_skipped,
            "steps_failed": self.steps_failed,
            "final_quality_score": self.final_quality_score,
            "total_tokens": self.total_tokens,
            "total_cost_usd": round(self.total_cost_usd, 4),
            "total_duration_seconds": round(self.total_duration_seconds, 2),
            "loop_results": [r.finggu_to_dict() for r in self.loop_results],
        }


class FingguLoopComposer:
    """
    Chains multiple FingguLoopEngine runs into a single autonomous workflow.

    The output of each loop becomes the input context of the next.
    Loops can be skipped if quality is already high enough.

    Usage:
        composer = FingguLoopComposer(ai_fn=my_ai_call)

        # Use a preset:
        result = composer.finggu_run_preset(
            preset="full_product",
            goal="Build a blog platform with auth and comments",
        )

        # Or build custom:
        result = composer.finggu_run_steps(
            goal="Build a FastAPI app",
            steps=[
                FingguComposerStep(FingguLoopType.BUILD, max_iterations=10),
                FingguComposerStep(FingguLoopType.DEBUG, max_iterations=5),
                FingguComposerStep(FingguLoopType.TEST, max_iterations=5),
            ]
        )
        print(result.finggu_summary())
    """

    def __init__(
        self,
        ai_fn: Callable[[str, str], str],
        verify_fn: Optional[Callable] = None,
        on_step_complete: Optional[Callable[[str, FingguLoopResult], None]] = None,
    ):
        self._fingguVar_ai_fn = ai_fn
        self._fingguVar_verify_fn = verify_fn
        self._fingguVar_on_step = on_step_complete

    def finggu_run_preset(
        self,
        preset: str,
        goal: str,
        max_iterations_per_loop: int = 10,
    ) -> FingguComposerResult:
        """Run a predefined workflow preset."""
        fingguVar_types = FINGGU_COMPOSER_PRESETS.get(preset)
        if not fingguVar_types:
            raise ValueError(
                f"Unknown preset '{preset}'. Available: {list(FINGGU_COMPOSER_PRESETS.keys())}"
            )
        fingguVar_steps = [
            FingguComposerStep(
                loop_type=lt,
                max_iterations=max_iterations_per_loop,
            )
            for lt in fingguVar_types
        ]
        return self.finggu_run_steps(
            goal=goal,
            steps=fingguVar_steps,
            workflow_name=f"{preset} preset",
        )

    def finggu_run_steps(
        self,
        goal: str,
        steps: list[FingguComposerStep],
        workflow_name: str = "custom",
    ) -> FingguComposerResult:
        """Run a custom sequence of loop steps."""
        fingguVar_start = time.time()
        fingguVar_results = []
        fingguVar_context = ""
        fingguVar_done = 0
        fingguVar_skipped = 0
        fingguVar_failed = 0
        fingguVar_total_tokens = 0
        fingguVar_total_cost = 0.0
        fingguVar_last_score = 0.0

        for step in steps:
            # Skip step if previous quality exceeds skip threshold
            if fingguVar_last_score >= step.skip_if_score_above:
                fingguVar_skipped += 1
                continue

            engine = FingguLoopEngine(
                ai_fn=self._fingguVar_ai_fn,
                verify_fn=self._fingguVar_verify_fn,
                max_iterations=step.max_iterations,
                quality_threshold=step.quality_threshold,
            )

            try:
                fingguVar_result = engine.finggu_run(
                    goal=goal,
                    loop_type=step.loop_type,
                    initial_context=fingguVar_context,
                )
                fingguVar_results.append(fingguVar_result)
                fingguVar_total_tokens += fingguVar_result.total_tokens
                fingguVar_total_cost += fingguVar_result.total_cost_usd
                fingguVar_last_score = fingguVar_result.final_quality_score

                # Pass output as context to the next loop
                if fingguVar_result.final_output:
                    fingguVar_context = fingguVar_result.final_output

                fingguVar_done += 1

                if self._fingguVar_on_step:
                    self._fingguVar_on_step(step.label, fingguVar_result)

            except Exception:
                fingguVar_failed += 1

        return FingguComposerResult(
            workflow_name=workflow_name,
            goal=goal,
            steps_completed=fingguVar_done,
            steps_skipped=fingguVar_skipped,
            steps_failed=fingguVar_failed,
            loop_results=fingguVar_results,
            final_output=fingguVar_context,
            final_quality_score=fingguVar_last_score,
            total_tokens=fingguVar_total_tokens,
            total_cost_usd=fingguVar_total_cost,
            total_duration_seconds=round(time.time() - fingguVar_start, 2),
        )

    @staticmethod
    def finggu_list_presets() -> dict:
        """List all available presets and their step sequences."""
        return {
            fingguVar_name: [lt.value for lt in fingguVar_steps]
            for fingguVar_name, fingguVar_steps in FINGGU_COMPOSER_PRESETS.items()
        }
