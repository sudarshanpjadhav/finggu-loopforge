"""
FingguLoopForge — Usage Examples
Real examples developers can copy-paste and run immediately.

Finggu Naming: Classes=Finggu*, Functions=finggu_*, Constants=FINGGU_*
"""

import os
from finggu_loopforge.providers import FingguAIProvider, FingguLoopComposer, FingguCostEstimator
from finggu_loopforge.loops import (
    FingguBuildLoop, FingguDebugLoop, FingguFeatureLoop,
    FingguTestLoop, FingguDocLoop, FingguDeployLoop,
)
from finggu_loopforge.core import FingguLoopType

# ── Setup: shared AI function ─────────────────────────────────────────────────

fingguVar_provider = FingguAIProvider()

def fingguFn_aiCall(system: str, prompt: str) -> str:
    result = fingguVar_provider.finggu_call(system, prompt)
    if not result.success:
        raise RuntimeError(f"All providers failed: {result.error}")
    print(f"  [via {result.provider}]")
    return result.text


def fingguFn_onIteration(iteration):
    print(f"  Iter {iteration.iteration_number}: quality={iteration.quality_score:.0%} | {iteration.duration_seconds:.1f}s")
    for imp in iteration.improvements_made[:2]:
        print(f"    ✓ {imp}")


# ── Example 1: Build a complete FastAPI app ───────────────────────────────────

def finggu_example_build_api():
    """
    One goal → complete FastAPI REST API with JWT auth.
    AI writes it, checks it, improves it, loops until done.
    """
    print("\n=== EXAMPLE 1: BUILD LOOP ===")

    loop = FingguBuildLoop(ai_fn=fingguFn_aiCall, on_iteration=fingguFn_onIteration)
    result = loop.finggu_run(
        goal="Build a FastAPI REST API with JWT authentication, SQLite database, "
             "user registration, login, and a protected /profile endpoint. "
             "Include Pydantic models, proper error handling, and a requirements.txt."
    )

    print(f"\nDone in {result.total_iterations} iterations | Quality: {result.final_quality_score:.0%}")
    print(f"Tokens: {result.total_tokens:,} | Cost: ${result.total_cost_usd:.4f}")

    # Save to file
    with open("examples/output/example1_api.py", "w") as f:
        f.write(result.final_output)
    print("Saved: examples/output/example1_api.py")
    return result


# ── Example 2: Debug an existing broken file ─────────────────────────────────

def finggu_example_debug():
    """
    Load broken code → DebugLoop finds and fixes all bugs autonomously.
    """
    print("\n=== EXAMPLE 2: DEBUG LOOP ===")

    fingguVar_broken_code = """
def calculate_average(numbers):
    total = 0
    for n in numbers:
        total += n
    return total / len(numbers)  # Bug: ZeroDivisionError if empty list

def find_user(users, user_id):
    for user in users:
        if user['id'] == user_id
            return user  # Bug: missing colon
    # Bug: no return for not found case

class UserManager:
    def __init__:  # Bug: missing self
        self.users = []

    def add_user(self, name, email):
        user = {'name': name, 'email': email}  # Bug: missing 'id' field
        self.users.append(user)
"""

    loop = FingguDebugLoop(ai_fn=fingguFn_aiCall, on_iteration=fingguFn_onIteration)
    result = loop.finggu_run(
        goal="Fix all bugs in this Python code. Ensure it is production-ready.",
        context=fingguVar_broken_code,
    )

    print(f"\nFixed in {result.total_iterations} iterations | Quality: {result.final_quality_score:.0%}")
    return result


# ── Example 3: Full product workflow via Composer ─────────────────────────────

def finggu_example_full_product():
    """
    ONE GOAL → Complete product.
    BuildLoop → DebugLoop → FeatureLoop → TestLoop → DocLoop → DeployLoop
    AI handles everything. You watch.
    """
    print("\n=== EXAMPLE 3: FULL PRODUCT COMPOSER ===")

    composer = FingguLoopComposer(
        ai_fn=fingguFn_aiCall,
        on_step_complete=lambda label, r: print(
            f"  ✅ [{label}] complete — {r.final_quality_score:.0%} quality | {r.total_iterations} iterations"
        ),
    )

    result = composer.finggu_run_preset(
        preset="full_product",
        goal="Build a URL shortener web service in Python with Flask. "
             "Features: shorten URL, redirect, click analytics, "
             "simple web UI, SQLite storage.",
        max_iterations_per_loop=8,
    )

    print(f"\n{result.finggu_summary()}")

    with open("examples/output/example3_url_shortener.py", "w") as f:
        f.write(result.final_output)
    return result


# ── Example 4: Estimate cost before running ───────────────────────────────────

def finggu_example_estimate():
    """Show cost estimate before spending any tokens."""
    print("\n=== EXAMPLE 4: COST ESTIMATOR ===")

    estimator = FingguCostEstimator()
    estimate = estimator.finggu_estimate(
        loop_type=FingguLoopType.BUILD,
        goal="Build a complete e-commerce platform with cart, payments, and admin dashboard",
        max_iterations=20,
    )
    print(estimate.finggu_to_markdown())


# ── Example 5: Add features to an existing project ───────────────────────────

def finggu_example_add_features():
    """
    Give FingguFeatureLoop your existing code.
    It will autonomously discover what's missing and add it.
    You don't specify what to add — the AI decides.
    """
    print("\n=== EXAMPLE 5: FEATURE LOOP ===")

    fingguVar_existing_code = """
# Simple todo app — basic version
todos = []

def add_todo(title):
    todos.append({'title': title, 'done': False})

def list_todos():
    for i, todo in enumerate(todos):
        print(f"{i}. {todo['title']} {'✓' if todo['done'] else '○'}")

def mark_done(index):
    todos[index]['done'] = True
"""

    loop = FingguFeatureLoop(ai_fn=fingguFn_aiCall, on_iteration=fingguFn_onIteration)
    result = loop.finggu_run(
        goal="Make this todo app production-ready and feature-rich",
        context=fingguVar_existing_code,
    )

    print(f"\nEnhanced in {result.total_iterations} iterations | Quality: {result.final_quality_score:.0%}")
    print("\nFeatures added (from memory):", result.memory.features_completed if result.memory else "see output")
    return result


# ── Run all examples ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    os.makedirs("examples/output", exist_ok=True)

    fingguVar_examples = {
        "1": ("Build FastAPI app", finggu_example_build_api),
        "2": ("Debug broken code", finggu_example_debug),
        "3": ("Full product composer", finggu_example_full_product),
        "4": ("Cost estimator (no API call)", finggu_example_estimate),
        "5": ("Feature loop", finggu_example_add_features),
    }

    if len(sys.argv) > 1:
        fingguVar_choice = sys.argv[1]
        if fingguVar_choice in fingguVar_examples:
            print(f"\nRunning: {fingguVar_examples[fingguVar_choice][0]}")
            fingguVar_examples[fingguVar_choice][1]()
        else:
            print(f"Unknown example. Choose: {list(fingguVar_examples.keys())}")
    else:
        print("\nAvailable examples:")
        for k, (label, _) in fingguVar_examples.items():
            print(f"  python examples/finggu_examples.py {k}  — {label}")
        print("\nRunning Example 4 (no API key required)...")
        finggu_example_estimate()
