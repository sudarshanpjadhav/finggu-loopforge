"""
FingguLoopForge CLI
finggu-loopforge <command> [options]

Commands:
  run       Run any loop type on a goal
  compose   Run a multi-loop workflow preset
  estimate  Estimate cost before running
  record    Manage loop recordings
  loops     List all available loop types
  version   Show version

Finggu Naming: Classes=Finggu*, Functions=finggu_*, Constants=FINGGU_*
"""

import sys
import os
import json
import argparse
from finggu_loopforge import FINGGU_VERSION

FINGGU_ANSI_GREEN  = "\033[92m"
FINGGU_ANSI_YELLOW = "\033[93m"
FINGGU_ANSI_RED    = "\033[91m"
FINGGU_ANSI_CYAN   = "\033[96m"
FINGGU_ANSI_BOLD   = "\033[1m"
FINGGU_ANSI_RESET  = "\033[0m"
FINGGU_ANSI_DIM    = "\033[2m"


def finggu_color(text: str, color: str) -> str:
    return f"{color}{text}{FINGGU_ANSI_RESET}" if sys.stdout.isatty() else text


def fingguFn_printBanner():
    print(finggu_color(f"""
╔══════════════════════════════════════════════════════════════╗
║      🔁 FingguLoopForge v{FINGGU_VERSION}                              ║
║  Autonomous Self-Improving AI Loop Engine                    ║
║  One prompt. AI writes, tests, fixes & ships by itself.      ║
║  Built by Finggu · finggu.com                                ║
╚══════════════════════════════════════════════════════════════╝
""", FINGGU_ANSI_CYAN))


def fingguFn_getAiFn():
    """Build the AI function from available providers."""
    from finggu_loopforge.providers import FingguAIProvider
    fingguVar_provider = FingguAIProvider()
    fingguVar_available = fingguVar_provider.finggu_available_providers()
    if not fingguVar_available:
        print(finggu_color(
            "⚠️  No AI provider keys found. Set at least one in your .env:\n"
            "   FINGGU_GEMINI_KEY=...  (free)\n"
            "   FINGGU_GROQ_KEY=...    (free)\n"
            "   FINGGU_OPENROUTER_KEY=... (free)\n",
            FINGGU_ANSI_YELLOW
        ))
        sys.exit(1)
    print(finggu_color(f"✅ Providers ready: {', '.join(fingguVar_available)}", FINGGU_ANSI_GREEN))

    def fingguFn_aiCall(system: str, prompt: str) -> str:
        result = fingguVar_provider.finggu_call(system, prompt)
        if not result.success:
            raise RuntimeError(result.error)
        return result.text

    return fingguFn_aiCall


def fingguFn_onIteration(iteration):
    """Print live progress after each iteration."""
    fingguVar_bar = "█" * int(iteration.quality_score * 20) + "░" * (20 - int(iteration.quality_score * 20))
    fingguVar_issues = f" | Issues: {len(iteration.issues_found)}" if iteration.issues_found else ""
    print(
        finggu_color(f"  [{iteration.iteration_number:02d}]", FINGGU_ANSI_DIM) +
        finggu_color(f" [{fingguVar_bar}]", FINGGU_ANSI_CYAN) +
        finggu_color(f" {iteration.quality_score:.0%}", FINGGU_ANSI_BOLD) +
        finggu_color(f" {iteration.duration_seconds:.1f}s{fingguVar_issues}", FINGGU_ANSI_DIM)
    )
    if iteration.improvements_made:
        for fingguVar_imp in iteration.improvements_made[:2]:
            print(finggu_color(f"       ✓ {fingguVar_imp}", FINGGU_ANSI_GREEN))
    if iteration.issues_found:
        for fingguVar_iss in iteration.issues_found[:2]:
            print(finggu_color(f"       → {fingguVar_iss}", FINGGU_ANSI_YELLOW))


def fingguFn_cmdRun(args):
    """Run a single loop type."""
    from finggu_loopforge.loops import finggu_get_loop
    fingguFn_printBanner()

    fingguVar_goal = args.goal
    fingguVar_context = ""

    # Load context from file if provided
    if args.file:
        try:
            with open(args.file) as f:
                fingguVar_context = f.read()
            print(finggu_color(f"📄 Loaded context: {args.file} ({len(fingguVar_context):,} chars)", FINGGU_ANSI_DIM))
        except FileNotFoundError:
            print(finggu_color(f"❌ File not found: {args.file}", FINGGU_ANSI_RED))
            sys.exit(1)

    print(finggu_color(f"\n🎯 Goal: {fingguVar_goal}", FINGGU_ANSI_BOLD))
    print(finggu_color(f"🔁 Loop: {args.type.upper()} | Max iterations: {args.max_iter}", FINGGU_ANSI_DIM))
    print(finggu_color(f"Quality threshold: {args.quality:.0%}\n", FINGGU_ANSI_DIM))
    print(finggu_color("─" * 60, FINGGU_ANSI_DIM))

    fingguVar_ai_fn = fingguFn_getAiFn()
    fingguVar_loop = finggu_get_loop(
        loop_type=args.type,
        ai_fn=fingguVar_ai_fn,
        on_iteration=fingguFn_onIteration,
    )
    fingguVar_loop._fingguVar_engine._fingguVar_max_iter = args.max_iter
    fingguVar_loop._fingguVar_engine._fingguVar_quality_threshold = args.quality

    result = fingguVar_loop.finggu_run(goal=fingguVar_goal, context=fingguVar_context)

    print(finggu_color("\n" + "─" * 60, FINGGU_ANSI_DIM))
    print(finggu_color(result.finggu_summary(), FINGGU_ANSI_GREEN))

    # Save output
    if args.output:
        with open(args.output, "w") as f:
            f.write(result.final_output)
        print(finggu_color(f"\n💾 Output saved to: {args.output}", FINGGU_ANSI_GREEN))
    else:
        print(finggu_color("\n── FINAL OUTPUT ──", FINGGU_ANSI_BOLD))
        print(result.final_output[:3000])
        if len(result.final_output) > 3000:
            print(finggu_color(f"\n... ({len(result.final_output):,} chars total. Use --output to save)", FINGGU_ANSI_DIM))

    # Save JSON report
    if args.report:
        with open(args.report, "w") as f:
            json.dump(result.finggu_to_dict(), f, indent=2, default=str)
        print(finggu_color(f"📊 Report saved to: {args.report}", FINGGU_ANSI_DIM))

    # Auto-record if quality is good
    if result.final_quality_score >= 0.80:
        from finggu_loopforge.providers import FingguLoopRecorder
        recorder = FingguLoopRecorder()
        recording = recorder.finggu_record(result, tags=[args.type])
        if recording:
            print(finggu_color(f"🎥 Loop recorded: {recording.recording_id}", FINGGU_ANSI_DIM))


def fingguFn_cmdCompose(args):
    """Run a multi-loop composer preset."""
    from finggu_loopforge.providers import FingguLoopComposer
    fingguFn_printBanner()

    fingguVar_ai_fn = fingguFn_getAiFn()

    def fingguFn_onStep(label: str, result):
        print(finggu_color(
            f"\n✅ Step [{label}] done — quality: {result.final_quality_score:.0%} "
            f"| {result.total_iterations} iterations | {result.total_tokens:,} tokens",
            FINGGU_ANSI_GREEN
        ))

    composer = FingguLoopComposer(
        ai_fn=fingguVar_ai_fn,
        on_step_complete=fingguFn_onStep,
    )

    print(finggu_color(f"\n🎯 Goal: {args.goal}", FINGGU_ANSI_BOLD))
    print(finggu_color(f"🔗 Preset: {args.preset}", FINGGU_ANSI_DIM))
    print(finggu_color(f"Steps: {', '.join(FingguLoopComposer.finggu_list_presets().get(args.preset, []))}\n", FINGGU_ANSI_DIM))

    result = composer.finggu_run_preset(
        preset=args.preset,
        goal=args.goal,
        max_iterations_per_loop=args.max_iter,
    )

    print(finggu_color("\n" + "─" * 60, FINGGU_ANSI_DIM))
    print(finggu_color(result.finggu_summary(), FINGGU_ANSI_GREEN))

    if args.output:
        with open(args.output, "w") as f:
            f.write(result.final_output)
        print(finggu_color(f"\n💾 Final output saved to: {args.output}", FINGGU_ANSI_GREEN))


def fingguFn_cmdEstimate(args):
    """Estimate cost before running."""
    from finggu_loopforge.providers import FingguCostEstimator
    from finggu_loopforge.core import FingguLoopType
    fingguFn_printBanner()

    estimator = FingguCostEstimator()
    fingguVar_lt = FingguLoopType(args.type)
    estimate = estimator.finggu_estimate(
        loop_type=fingguVar_lt,
        goal=args.goal,
        max_iterations=args.max_iter,
    )
    print(estimate.finggu_to_markdown())

    print(finggu_color("\n── Provider Comparison ──", FINGGU_ANSI_BOLD))
    fingguVar_comparison = estimator.finggu_compare_all(estimate.total_tokens_estimated)
    for item in fingguVar_comparison:
        fingguVar_free_tag = finggu_color(" (FREE)", FINGGU_ANSI_GREEN) if item["free_tier"] else ""
        print(f"  {item['provider']:<22} ${item['estimated_cost_usd']:.6f}{fingguVar_free_tag}")


def fingguFn_cmdRecord(args):
    """Manage loop recordings."""
    from finggu_loopforge.providers import FingguLoopRecorder
    recorder = FingguLoopRecorder()

    if args.record_cmd == "list":
        recordings = recorder.finggu_list(loop_type=args.type or "")
        if not recordings:
            print("No recordings found.")
            return
        print(finggu_color(f"{'ID':<18} {'Type':<10} {'Quality':<10} {'Iter':<6} {'Goal'}", FINGGU_ANSI_BOLD))
        print("─" * 70)
        for r in recordings:
            print(f"{r['id']:<18} {r['loop_type']:<10} {r['quality']:.0%}{'':6} {r.get('iterations','?'):<6} {r['goal_template'][:40]}")

    elif args.record_cmd == "delete":
        if recorder.finggu_delete(args.id):
            print(finggu_color(f"✅ Deleted recording {args.id}", FINGGU_ANSI_GREEN))
        else:
            print(finggu_color(f"❌ Recording not found: {args.id}", FINGGU_ANSI_RED))


def fingguFn_cmdLoops(args):
    """List all available loop types."""
    from finggu_loopforge.providers.finggu_composer import FINGGU_COMPOSER_PRESETS
    print(finggu_color("\n🔁 Available Loop Types:\n", FINGGU_ANSI_BOLD))
    FINGGU_LOOP_DESCRIPTIONS = {
        "build":    "Write a full project from scratch, self-improve until production-ready",
        "debug":    "Find all bugs, fix them, re-test until zero errors remain",
        "feature":  "Scan existing code, auto-identify and add missing features",
        "review":   "Deep code quality, security & performance audit with fixes",
        "test":     "Write comprehensive tests, simulate runs, fix all failures",
        "doc":      "Generate README, API docs, inline comments and usage examples",
        "refactor": "Clean code structure and patterns without breaking functionality",
        "deploy":   "Check production readiness: Docker, envs, CI/CD, health checks",
    }
    for fingguVar_name, fingguVar_desc in FINGGU_LOOP_DESCRIPTIONS.items():
        print(finggu_color(f"  {fingguVar_name:<12}", FINGGU_ANSI_CYAN) + fingguVar_desc)

    print(finggu_color("\n🔗 Composer Presets:\n", FINGGU_ANSI_BOLD))
    for fingguVar_preset, fingguVar_steps in FINGGU_COMPOSER_PRESETS.items():
        fingguVar_chain = " → ".join(lt.value for lt in fingguVar_steps)
        print(f"  {finggu_color(fingguVar_preset, FINGGU_ANSI_CYAN):<22} {fingguVar_chain}")


def fingguFn_cmdVersion(args):
    print(f"FingguLoopForge v{FINGGU_VERSION} | finggu.com | github.com/sudarshanpjadhav/finggu-loopforge")


def finggu_main():
    parser = argparse.ArgumentParser(
        prog="finggu-loopforge",
        description="Autonomous Self-Improving AI Loop Engine by Finggu",
    )
    subs = parser.add_subparsers(dest="command")

    # run
    p_run = subs.add_parser("run", help="Run a loop on a goal")
    p_run.add_argument("type", choices=["build","debug","feature","review","test","doc","refactor","deploy"])
    p_run.add_argument("goal", help="Your goal in plain English")
    p_run.add_argument("--file", help="Path to existing code/context file")
    p_run.add_argument("--output", help="Save final output to this file")
    p_run.add_argument("--report", help="Save JSON report to this file")
    p_run.add_argument("--max-iter", type=int, default=15, dest="max_iter")
    p_run.add_argument("--quality", type=float, default=0.85)

    # compose
    p_comp = subs.add_parser("compose", help="Run a multi-loop preset workflow")
    p_comp.add_argument("preset", choices=["full_product","quality_check","ship_fast","existing_project"])
    p_comp.add_argument("goal", help="Your goal in plain English")
    p_comp.add_argument("--output", help="Save final output")
    p_comp.add_argument("--max-iter", type=int, default=8, dest="max_iter")

    # estimate
    p_est = subs.add_parser("estimate", help="Estimate cost before running")
    p_est.add_argument("type", choices=["build","debug","feature","review","test","doc","refactor","deploy"])
    p_est.add_argument("goal")
    p_est.add_argument("--max-iter", type=int, default=15, dest="max_iter")

    # record
    p_rec = subs.add_parser("record", help="Manage loop recordings")
    rec_subs = p_rec.add_subparsers(dest="record_cmd")
    p_rec_list = rec_subs.add_parser("list")
    p_rec_list.add_argument("--type", default="")
    p_rec_del = rec_subs.add_parser("delete")
    p_rec_del.add_argument("id")

    # loops
    subs.add_parser("loops", help="List all loop types and presets")

    # version
    subs.add_parser("version")

    args = parser.parse_args()

    FINGGU_CMD_MAP = {
        "run": fingguFn_cmdRun,
        "compose": fingguFn_cmdCompose,
        "estimate": fingguFn_cmdEstimate,
        "record": fingguFn_cmdRecord,
        "loops": fingguFn_cmdLoops,
        "version": fingguFn_cmdVersion,
    }

    if args.command in FINGGU_CMD_MAP:
        FINGGU_CMD_MAP[args.command](args)
    else:
        fingguFn_printBanner()
        parser.print_help()


if __name__ == "__main__":
    finggu_main()
