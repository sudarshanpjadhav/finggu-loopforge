"""
FingguLoopForge — Core Loop State Machine
The engine that powers ALL loop types.

How it works:
  1. You give ONE goal prompt
  2. FingguLoopEngine calls AI → gets output
  3. FingguVerifier checks quality / correctness
  4. If not good → AI generates its OWN next prompt
  5. Loop repeats until DONE or max_iterations

This is the "Loop" in Loop Engineering:
  Goal → Work → Check → Iterate → Repeat → Done

Finggu Naming: Classes=Finggu*, Functions=finggu_*, Constants=FINGGU_*
"""

import time
import json
import uuid
from dataclasses import dataclass, field
from typing import Optional, Callable
from enum import Enum

# ── Constants ────────────────────────────────────────────────────────────────

FINGGU_LOOP_MAX_ITERATIONS = 25
FINGGU_LOOP_DEFAULT_TIMEOUT = 600       # 10 minutes per loop
FINGGU_LOOP_MIN_QUALITY_SCORE = 0.80   # 80% quality threshold to exit
FINGGU_LOOP_COST_LIMIT_USD = 1.00      # Stop if estimated cost exceeds $1


# ── Enums ─────────────────────────────────────────────────────────────────────

class FingguLoopStatus(Enum):
    PENDING   = "pending"
    RUNNING   = "running"
    ITERATING = "iterating"
    VERIFYING = "verifying"
    DONE      = "done"
    FAILED    = "failed"
    STOPPED   = "stopped"


class FingguLoopType(Enum):
    BUILD    = "build"      # Write a full project from scratch
    DEBUG    = "debug"      # Find bugs, fix, re-test until clean
    FEATURE  = "feature"    # Scan code, add missing features
    REVIEW   = "review"     # Code quality + security + performance
    TEST     = "test"       # Write tests, run, fix failures
    DOC      = "doc"        # Generate full documentation
    REFACTOR = "refactor"   # Clean structure without breaking functionality
    DEPLOY   = "deploy"     # Check deployment readiness, fix configs


# ── Data Classes ──────────────────────────────────────────────────────────────

@dataclass
class FingguLoopIteration:
    """One complete iteration: prompt → AI output → verification."""
    iteration_number: int
    prompt_used: str
    ai_output: str = ""
    verification_result: dict = field(default_factory=dict)
    quality_score: float = 0.0
    issues_found: list = field(default_factory=list)
    improvements_made: list = field(default_factory=list)
    next_prompt: str = ""        # AI-generated prompt for next iteration
    tokens_used: int = 0
    duration_seconds: float = 0.0
    timestamp: float = field(default_factory=time.time)

    def finggu_to_dict(self) -> dict:
        return {
            "iteration_number": self.iteration_number,
            "prompt_used": self.prompt_used[:200] + "..." if len(self.prompt_used) > 200 else self.prompt_used,
            "quality_score": self.quality_score,
            "issues_found": self.issues_found,
            "improvements_made": self.improvements_made,
            "tokens_used": self.tokens_used,
            "duration_seconds": self.duration_seconds,
            "timestamp": self.timestamp,
        }


@dataclass
class FingguLoopMemory:
    """
    Persistent memory across all iterations of a loop.
    The AI reads this to understand what it has already done
    and what still needs to be improved.
    """
    goal: str
    loop_type: str
    project_context: str = ""
    accumulated_code: str = ""
    accumulated_docs: str = ""
    known_issues: list = field(default_factory=list)
    resolved_issues: list = field(default_factory=list)
    features_planned: list = field(default_factory=list)
    features_completed: list = field(default_factory=list)
    quality_history: list = field(default_factory=list)
    iteration_summaries: list = field(default_factory=list)

    def finggu_update(self, iteration: FingguLoopIteration) -> None:
        """Update memory after each iteration."""
        self.quality_history.append(iteration.quality_score)
        self.iteration_summaries.append({
            "n": iteration.iteration_number,
            "score": iteration.quality_score,
            "issues": iteration.issues_found,
            "improvements": iteration.improvements_made,
        })
        if iteration.ai_output:
            self.accumulated_code = iteration.ai_output

    def finggu_to_context_string(self) -> str:
        """Convert memory to a string the AI can read as context."""
        fingguVar_lines = [
            f"=== FINGGU LOOP MEMORY ===",
            f"Goal: {self.goal}",
            f"Loop Type: {self.loop_type}",
            f"Iterations completed: {len(self.quality_history)}",
            f"Quality trend: {' → '.join(f'{s:.0%}' for s in self.quality_history[-5:])}",
        ]
        if self.known_issues:
            fingguVar_lines.append(f"Known issues still open: {', '.join(self.known_issues[:5])}")
        if self.resolved_issues:
            fingguVar_lines.append(f"Already resolved: {', '.join(self.resolved_issues[:5])}")
        if self.features_completed:
            fingguVar_lines.append(f"Features done: {', '.join(self.features_completed[:5])}")
        if self.features_planned:
            fingguVar_lines.append(f"Features still planned: {', '.join(self.features_planned[:5])}")
        if self.accumulated_code:
            fingguVar_lines.append(f"\nCurrent code state (last iteration output):\n{self.accumulated_code[:2000]}")
        fingguVar_lines.append("=== END MEMORY ===")
        return "\n".join(fingguVar_lines)


@dataclass
class FingguLoopResult:
    """Final result of a complete loop run."""
    loop_id: str
    loop_type: str
    goal: str
    status: str
    exit_reason: str
    total_iterations: int
    final_output: str = ""
    final_quality_score: float = 0.0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    total_duration_seconds: float = 0.0
    iterations: list = field(default_factory=list)
    memory: Optional[FingguLoopMemory] = None

    def finggu_to_dict(self) -> dict:
        return {
            "loop_id": self.loop_id,
            "loop_type": self.loop_type,
            "goal": self.goal,
            "status": self.status,
            "exit_reason": self.exit_reason,
            "total_iterations": self.total_iterations,
            "final_quality_score": self.final_quality_score,
            "total_tokens": self.total_tokens,
            "total_cost_usd": round(self.total_cost_usd, 4),
            "total_duration_seconds": round(self.total_duration_seconds, 2),
            "iterations": [i.finggu_to_dict() for i in self.iterations],
        }

    def finggu_summary(self) -> str:
        fingguVar_icon = "✅" if self.status == "done" else "⚠️"
        return (
            f"{fingguVar_icon} Loop {self.loop_id[:8]} | {self.loop_type.upper()}\n"
            f"Goal: {self.goal[:80]}\n"
            f"Iterations: {self.total_iterations} | "
            f"Quality: {self.final_quality_score:.0%} | "
            f"Tokens: {self.total_tokens:,} | "
            f"Cost: ${self.total_cost_usd:.4f} | "
            f"Time: {self.total_duration_seconds:.1f}s\n"
            f"Exit: {self.exit_reason}"
        )


# ── Core Engine ───────────────────────────────────────────────────────────────

class FingguLoopEngine:
    """
    The core autonomous loop engine.

    Drives ALL loop types. Pluggable AI provider, verifier, and
    stop condition. You give the first prompt — the engine handles
    everything from there.

    Usage:
        engine = FingguLoopEngine(ai_fn=my_ai_call, verify_fn=my_verifier)
        result = engine.finggu_run(
            goal="Build a FastAPI todo app with JWT auth",
            loop_type=FingguLoopType.BUILD,
            max_iterations=15,
        )
        print(result.final_output)
    """

    def __init__(
        self,
        ai_fn: Callable[[str, str], str],
        verify_fn: Optional[Callable[[str, str], dict]] = None,
        on_iteration: Optional[Callable[[FingguLoopIteration], None]] = None,
        max_iterations: int = FINGGU_LOOP_MAX_ITERATIONS,
        quality_threshold: float = FINGGU_LOOP_MIN_QUALITY_SCORE,
        cost_limit_usd: float = FINGGU_LOOP_COST_LIMIT_USD,
    ):
        self._fingguVar_ai_fn = ai_fn
        self._fingguVar_verify_fn = verify_fn or finggu_default_verifier
        self._fingguVar_on_iteration = on_iteration
        self._fingguVar_max_iter = max_iterations
        self._fingguVar_quality_threshold = quality_threshold
        self._fingguVar_cost_limit = cost_limit_usd

    def finggu_run(
        self,
        goal: str,
        loop_type: FingguLoopType = FingguLoopType.BUILD,
        initial_context: str = "",
        stop_fn: Optional[Callable[[FingguLoopIteration, FingguLoopMemory], bool]] = None,
    ) -> FingguLoopResult:
        """
        Start the autonomous loop. Returns when done or stopped.
        AI generates its own prompts after the first iteration.
        """
        fingguVar_loop_id = str(uuid.uuid4())
        fingguVar_start = time.time()
        fingguVar_memory = FingguLoopMemory(
            goal=goal,
            loop_type=loop_type.value,
            project_context=initial_context,
        )
        fingguVar_iterations: list[FingguLoopIteration] = []
        fingguVar_total_tokens = 0
        fingguVar_total_cost = 0.0
        fingguVar_current_prompt = finggu_build_initial_prompt(goal, loop_type, initial_context)

        for fingguVar_n in range(1, self._fingguVar_max_iter + 1):
            fingguVar_iter_start = time.time()
            iteration = FingguLoopIteration(
                iteration_number=fingguVar_n,
                prompt_used=fingguVar_current_prompt,
            )

            # ── Step 1: Call AI ──────────────────────────────────────────
            try:
                fingguVar_system = finggu_build_system_prompt(
                    loop_type, fingguVar_memory, fingguVar_n
                )
                iteration.ai_output = self._fingguVar_ai_fn(
                    fingguVar_system, fingguVar_current_prompt
                )
                iteration.tokens_used = finggu_estimate_tokens(
                    fingguVar_current_prompt + iteration.ai_output
                )
                fingguVar_total_tokens += iteration.tokens_used
                fingguVar_total_cost += finggu_estimate_cost(iteration.tokens_used)
            except Exception as fingguVar_err:
                return FingguLoopResult(
                    loop_id=fingguVar_loop_id, loop_type=loop_type.value,
                    goal=goal, status="failed",
                    exit_reason=f"AI call failed: {fingguVar_err}",
                    total_iterations=fingguVar_n,
                    iterations=fingguVar_iterations,
                    total_tokens=fingguVar_total_tokens,
                    total_cost_usd=fingguVar_total_cost,
                    total_duration_seconds=time.time() - fingguVar_start,
                )

            # ── Step 2: Verify output ────────────────────────────────────
            iteration.verification_result = self._fingguVar_verify_fn(
                iteration.ai_output, goal
            )
            iteration.quality_score = iteration.verification_result.get("score", 0.5)
            iteration.issues_found = iteration.verification_result.get("issues", [])
            iteration.improvements_made = iteration.verification_result.get("improvements", [])

            # ── Step 3: Update memory ────────────────────────────────────
            fingguVar_memory.finggu_update(iteration)

            # ── Step 4: AI generates NEXT prompt ────────────────────────
            iteration.next_prompt = finggu_generate_next_prompt(
                iteration, fingguVar_memory, loop_type
            )
            iteration.duration_seconds = round(time.time() - fingguVar_iter_start, 2)
            fingguVar_iterations.append(iteration)

            # ── Step 5: Callback ─────────────────────────────────────────
            if self._fingguVar_on_iteration:
                self._fingguVar_on_iteration(iteration)

            # ── Step 6: Check stop conditions ───────────────────────────
            fingguVar_exit = fingguFn_checkStopConditions(
                iteration=iteration,
                memory=fingguVar_memory,
                total_cost=fingguVar_total_cost,
                cost_limit=self._fingguVar_cost_limit,
                quality_threshold=self._fingguVar_quality_threshold,
                custom_stop_fn=stop_fn,
            )
            if fingguVar_exit:
                return FingguLoopResult(
                    loop_id=fingguVar_loop_id, loop_type=loop_type.value,
                    goal=goal, status="done",
                    exit_reason=fingguVar_exit,
                    total_iterations=fingguVar_n,
                    final_output=iteration.ai_output,
                    final_quality_score=iteration.quality_score,
                    iterations=fingguVar_iterations,
                    memory=fingguVar_memory,
                    total_tokens=fingguVar_total_tokens,
                    total_cost_usd=fingguVar_total_cost,
                    total_duration_seconds=time.time() - fingguVar_start,
                )

            # ── Step 7: Set AI-generated prompt for next iteration ───────
            fingguVar_current_prompt = iteration.next_prompt

        # Max iterations reached
        fingguVar_last = fingguVar_iterations[-1] if fingguVar_iterations else None
        return FingguLoopResult(
            loop_id=fingguVar_loop_id, loop_type=loop_type.value,
            goal=goal, status="stopped",
            exit_reason="max_iterations_reached",
            total_iterations=self._fingguVar_max_iter,
            final_output=fingguVar_last.ai_output if fingguVar_last else "",
            final_quality_score=fingguVar_last.quality_score if fingguVar_last else 0.0,
            iterations=fingguVar_iterations,
            memory=fingguVar_memory,
            total_tokens=fingguVar_total_tokens,
            total_cost_usd=fingguVar_total_cost,
            total_duration_seconds=time.time() - fingguVar_start,
        )


# ── Helper Functions ──────────────────────────────────────────────────────────

def finggu_build_initial_prompt(goal: str, loop_type: FingguLoopType, context: str = "") -> str:
    """Build the very first prompt for the loop."""
    FINGGU_LOOP_STARTERS = {
        FingguLoopType.BUILD: (
            f"Build the following from scratch. Write complete, working code.\n"
            f"Goal: {goal}\n"
            f"{('Context:\n' + context) if context else ''}\n"
            f"Start with the core functionality. Be thorough."
        ),
        FingguLoopType.DEBUG: (
            f"Analyze the following code for bugs, errors, and issues.\n"
            f"Goal: {goal}\n"
            f"{('Code:\n' + context) if context else ''}\n"
            f"Find ALL issues and fix them. Show the fixed code."
        ),
        FingguLoopType.FEATURE: (
            f"Analyze this project and identify missing features that would make it better.\n"
            f"Goal: {goal}\n"
            f"{('Existing code:\n' + context) if context else ''}\n"
            f"Add the most impactful missing features. Show the improved code."
        ),
        FingguLoopType.REVIEW: (
            f"Do a thorough code review for quality, security, and performance.\n"
            f"Goal: {goal}\n"
            f"{('Code:\n' + context) if context else ''}\n"
            f"Rate quality 0-100. List all issues with severity. Fix critical ones."
        ),
        FingguLoopType.TEST: (
            f"Write comprehensive tests for this code.\n"
            f"Goal: {goal}\n"
            f"{('Code:\n' + context) if context else ''}\n"
            f"Cover happy paths, edge cases, and error cases."
        ),
        FingguLoopType.DOC: (
            f"Write complete documentation for this project.\n"
            f"Goal: {goal}\n"
            f"{('Code:\n' + context) if context else ''}\n"
            f"Include README, API docs, usage examples, and inline comments."
        ),
        FingguLoopType.REFACTOR: (
            f"Refactor this code to improve structure, readability, and maintainability.\n"
            f"Goal: {goal}\n"
            f"{('Code:\n' + context) if context else ''}\n"
            f"Do NOT break functionality. Show before/after comparison."
        ),
        FingguLoopType.DEPLOY: (
            f"Check this project for deployment readiness.\n"
            f"Goal: {goal}\n"
            f"{('Code/config:\n' + context) if context else ''}\n"
            f"Check Dockerfile, env vars, dependencies, health checks, security."
        ),
    }
    return FINGGU_LOOP_STARTERS.get(loop_type, f"Goal: {goal}\nContext: {context}")


def finggu_build_system_prompt(
    loop_type: FingguLoopType,
    memory: FingguLoopMemory,
    iteration_n: int,
) -> str:
    """Build the system prompt that tells the AI about its role in the loop."""
    return f"""You are FingguLoopForge — an autonomous self-improving AI coding engine.

You are on ITERATION {iteration_n} of a {loop_type.value.upper()} loop.
Your job: take the current state, improve it, and produce better output than last time.

{memory.finggu_to_context_string()}

RULES:
1. Always produce COMPLETE, working output — never partial
2. Fix ALL issues from the previous iteration
3. Make meaningful improvements every iteration
4. At the end of your response, output a JSON block like this:
   ```json
   {{
     "quality_score": 0.85,
     "issues_resolved": ["list of issues you fixed"],
     "issues_remaining": ["list of issues still present"],
     "features_added": ["list of features you added"],
     "next_action": "what should be done in the next iteration",
     "is_complete": false
   }}
   ```
5. If the project is truly complete and production-ready, set is_complete: true

You are not waiting for human input. Generate your own next steps. Loop until perfect."""


def finggu_generate_next_prompt(
    iteration: FingguLoopIteration,
    memory: FingguLoopMemory,
    loop_type: FingguLoopType,
) -> str:
    """
    AI-generated next prompt based on current iteration results.
    This is the core of 'self-prompting' — the AI decides what to do next.
    """
    fingguVar_issues = iteration.issues_found
    fingguVar_score = iteration.quality_score

    if fingguVar_score >= 0.95:
        return (
            f"The output is nearly perfect (score: {fingguVar_score:.0%}). "
            f"Do a final polish pass: optimize performance, improve error handling, "
            f"add any missing edge case handling, and ensure production readiness."
        )
    elif fingguVar_score >= 0.80:
        fingguVar_issue_str = ", ".join(fingguVar_issues[:3]) if fingguVar_issues else "minor quality issues"
        return (
            f"Good progress (score: {fingguVar_score:.0%}). Fix these remaining issues: {fingguVar_issue_str}. "
            f"Then enhance the code with better error handling and add missing tests."
        )
    elif fingguVar_score >= 0.60:
        fingguVar_issue_str = ", ".join(fingguVar_issues[:5]) if fingguVar_issues else "significant issues"
        return (
            f"Needs improvement (score: {fingguVar_score:.0%}). "
            f"Critical issues to fix: {fingguVar_issue_str}. "
            f"Rewrite problematic sections. Ensure core functionality works correctly."
        )
    else:
        return (
            f"Major issues found (score: {fingguVar_score:.0%}). "
            f"Start fresh with a better approach. Issues: {', '.join(fingguVar_issues[:5])}. "
            f"Focus on: {memory.goal}. Write clean, working code from scratch."
        )


def fingguFn_checkStopConditions(
    iteration: FingguLoopIteration,
    memory: FingguLoopMemory,
    total_cost: float,
    cost_limit: float,
    quality_threshold: float,
    custom_stop_fn: Optional[Callable] = None,
) -> Optional[str]:
    """Check all stop conditions. Returns exit reason string or None to continue."""

    # Custom stop condition takes priority
    if custom_stop_fn and custom_stop_fn(iteration, memory):
        return "custom_stop_condition_met"

    # AI declared completion
    fingguVar_output = iteration.ai_output or ""
    if '"is_complete": true' in fingguVar_output or '"is_complete":true' in fingguVar_output:
        return "ai_declared_complete"

    # Quality threshold met
    if iteration.quality_score >= quality_threshold:
        return f"quality_threshold_met ({iteration.quality_score:.0%} >= {quality_threshold:.0%})"

    # Cost limit
    if total_cost >= cost_limit:
        return f"cost_limit_reached (${total_cost:.4f} >= ${cost_limit})"

    # Stagnation: last 3 iterations same quality
    if len(memory.quality_history) >= 3:
        fingguVar_last3 = memory.quality_history[-3:]
        if max(fingguVar_last3) - min(fingguVar_last3) < 0.02:
            return "quality_stagnated (no improvement in 3 iterations)"

    return None


def finggu_default_verifier(output: str, goal: str) -> dict:
    """
    Default verifier — parses the AI's own quality JSON block from its output.
    If no JSON block found, does basic heuristic scoring.
    """
    import re
    # Try to parse AI's self-assessment JSON block
    fingguVar_pattern = r'```json\s*(\{.*?"quality_score".*?\})\s*```'
    fingguVar_match = re.search(fingguVar_pattern, output, re.DOTALL)
    if fingguVar_match:
        try:
            fingguVar_data = json.loads(fingguVar_match.group(1))
            return {
                "score": float(fingguVar_data.get("quality_score", 0.5)),
                "issues": fingguVar_data.get("issues_remaining", []),
                "improvements": fingguVar_data.get("issues_resolved", []),
                "is_complete": fingguVar_data.get("is_complete", False),
                "next_action": fingguVar_data.get("next_action", ""),
            }
        except Exception:
            pass

    # Heuristic fallback scoring
    fingguVar_score = 0.5
    fingguVar_issues = []
    if len(output) < 100:
        fingguVar_score -= 0.2
        fingguVar_issues.append("Output too short")
    if "error" in output.lower() and "fix" not in output.lower():
        fingguVar_score -= 0.1
        fingguVar_issues.append("Errors mentioned but not fixed")
    if "```" in output:
        fingguVar_score += 0.15   # Has code blocks
    if "def " in output or "class " in output or "function" in output:
        fingguVar_score += 0.1    # Has actual code
    if "TODO" in output or "FIXME" in output:
        fingguVar_score -= 0.05
        fingguVar_issues.append("Has TODO/FIXME items")

    return {
        "score": max(0.0, min(1.0, fingguVar_score)),
        "issues": fingguVar_issues,
        "improvements": [],
        "is_complete": fingguVar_score >= 0.9,
    }


def finggu_estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 chars per token."""
    return max(1, len(text) // 4)


def finggu_estimate_cost(tokens: int, model: str = "gemini-flash") -> float:
    """Estimate cost in USD. Gemini Flash free tier = $0."""
    FINGGU_COST_PER_1K: dict = {
        "gemini-flash": 0.0,        # Free tier
        "groq-llama": 0.0,          # Free tier
        "openrouter-free": 0.0,     # Free tier
        "gpt-4o": 0.005,
        "claude-sonnet": 0.003,
    }
    return (tokens / 1000) * FINGGU_COST_PER_1K.get(model, 0.0)
