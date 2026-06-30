"""
FingguLoopForge — FingguCostEstimator
Estimate token cost BEFORE running a loop.

Shows: expected iterations, tokens per iteration, total cost,
and which free providers can cover it with zero spend.

Finggu Naming: Classes=Finggu*, Functions=finggu_*, Constants=FINGGU_*
"""

from dataclasses import dataclass
from ..core.engine import FingguLoopType, FINGGU_LOOP_MAX_ITERATIONS

FINGGU_AVG_TOKENS_PER_ITER: dict = {
    FingguLoopType.BUILD:    3500,
    FingguLoopType.DEBUG:    2000,
    FingguLoopType.FEATURE:  3000,
    FingguLoopType.REVIEW:   2500,
    FingguLoopType.TEST:     2500,
    FingguLoopType.DOC:      2000,
    FingguLoopType.REFACTOR: 2500,
    FingguLoopType.DEPLOY:   1500,
}

FINGGU_AVG_ITERATIONS: dict = {
    FingguLoopType.BUILD:    10,
    FingguLoopType.DEBUG:    5,
    FingguLoopType.FEATURE:  7,
    FingguLoopType.REVIEW:   4,
    FingguLoopType.TEST:     6,
    FingguLoopType.DOC:      4,
    FingguLoopType.REFACTOR: 5,
    FingguLoopType.DEPLOY:   3,
}

FINGGU_PROVIDER_PRICING: dict = {
    "gemini-flash":      {"per_1k_input": 0.000075, "per_1k_output": 0.0003,  "free_tier": True,  "free_limit": "1M tokens/day"},
    "groq-llama3-70b":   {"per_1k_input": 0.0,      "per_1k_output": 0.0,     "free_tier": True,  "free_limit": "14.4K tokens/min"},
    "openrouter-free":   {"per_1k_input": 0.0,      "per_1k_output": 0.0,     "free_tier": True,  "free_limit": "200 req/day"},
    "mistral-small":     {"per_1k_input": 0.0002,   "per_1k_output": 0.0006,  "free_tier": False, "free_limit": ""},
    "gpt-4o-mini":       {"per_1k_input": 0.00015,  "per_1k_output": 0.0006,  "free_tier": False, "free_limit": ""},
    "claude-haiku":      {"per_1k_input": 0.00025,  "per_1k_output": 0.00125, "free_tier": False, "free_limit": ""},
}


@dataclass
class FingguCostEstimate:
    loop_type: str
    goal_length_chars: int
    estimated_iterations: int
    tokens_per_iteration: int
    total_tokens_estimated: int
    free_providers: list
    paid_estimates: dict
    recommendation: str
    can_run_free: bool

    def finggu_to_markdown(self) -> str:
        fingguVar_lines = [
            f"## 💰 FingguLoopForge Cost Estimate",
            f"**Loop type:** {self.loop_type.upper()}",
            f"**Estimated iterations:** ~{self.estimated_iterations}",
            f"**Tokens per iteration:** ~{self.tokens_per_iteration:,}",
            f"**Total tokens:** ~{self.total_tokens_estimated:,}",
            "",
        ]
        if self.can_run_free:
            fingguVar_lines.append(f"✅ **Can run completely FREE** using: {', '.join(self.free_providers)}")
        else:
            fingguVar_lines.append("⚠️ No free providers configured. Paid estimates:")
            for fingguVar_prov, fingguVar_cost in self.paid_estimates.items():
                fingguVar_lines.append(f"  - {fingguVar_prov}: ~${fingguVar_cost:.4f}")

        fingguVar_lines += ["", f"**Recommendation:** {self.recommendation}"]
        return "\n".join(fingguVar_lines)

    def finggu_to_dict(self) -> dict:
        return {
            "loop_type": self.loop_type,
            "estimated_iterations": self.estimated_iterations,
            "total_tokens_estimated": self.total_tokens_estimated,
            "can_run_free": self.can_run_free,
            "free_providers": self.free_providers,
            "paid_estimates": self.paid_estimates,
            "recommendation": self.recommendation,
        }


class FingguCostEstimator:
    """
    Estimate token usage and cost before running any loop.

    Usage:
        estimator = FingguCostEstimator()
        estimate = estimator.finggu_estimate(
            loop_type=FingguLoopType.BUILD,
            goal="Build a FastAPI todo app",
            max_iterations=10,
        )
        print(estimate.finggu_to_markdown())
    """

    def finggu_estimate(
        self,
        loop_type: FingguLoopType,
        goal: str,
        max_iterations: int = FINGGU_LOOP_MAX_ITERATIONS,
        configured_providers: list = None,
    ) -> FingguCostEstimate:
        import os
        fingguVar_avg_iter = min(
            FINGGU_AVG_ITERATIONS.get(loop_type, 8),
            max_iterations
        )
        fingguVar_tokens_per_iter = FINGGU_AVG_TOKENS_PER_ITER.get(loop_type, 2500)
        fingguVar_goal_bonus = len(goal) // 10    # longer goal = more tokens
        fingguVar_tokens_per_iter += fingguVar_goal_bonus
        fingguVar_total = fingguVar_avg_iter * fingguVar_tokens_per_iter

        # Detect configured providers
        fingguVar_key_env_map = {
            "gemini-flash":    ["FINGGU_GEMINI_KEY", "GEMINI_API_KEY"],
            "groq-llama3-70b": ["FINGGU_GROQ_KEY", "GROQ_API_KEY"],
            "openrouter-free": ["FINGGU_OPENROUTER_KEY", "OPENROUTER_API_KEY"],
            "mistral-small":   ["FINGGU_MISTRAL_KEY", "MISTRAL_API_KEY"],
            "gpt-4o-mini":     ["OPENAI_API_KEY"],
            "claude-haiku":    ["FINGGU_ANTHROPIC_KEY", "ANTHROPIC_API_KEY"],
        }
        fingguVar_free_providers = []
        fingguVar_paid_estimates = {}

        for fingguVar_prov, fingguVar_keys in fingguVar_key_env_map.items():
            if configured_providers and fingguVar_prov not in configured_providers:
                continue
            fingguVar_has_key = any(os.environ.get(k) for k in fingguVar_keys)
            if not fingguVar_has_key:
                continue
            fingguVar_info = FINGGU_PROVIDER_PRICING.get(fingguVar_prov, {})
            if fingguVar_info.get("free_tier"):
                fingguVar_free_providers.append(
                    f"{fingguVar_prov} ({fingguVar_info.get('free_limit', 'free')})"
                )
            else:
                fingguVar_cost = (
                    fingguVar_total / 1000 * fingguVar_info.get("per_1k_input", 0) +
                    fingguVar_total / 1000 * fingguVar_info.get("per_1k_output", 0)
                )
                fingguVar_paid_estimates[fingguVar_prov] = fingguVar_cost

        fingguVar_can_free = len(fingguVar_free_providers) > 0

        if fingguVar_can_free:
            fingguVar_rec = (
                f"Use {fingguVar_free_providers[0].split('(')[0].strip()} — "
                f"this loop will cost $0.00 on the free tier."
            )
        elif fingguVar_paid_estimates:
            fingguVar_cheapest = min(fingguVar_paid_estimates, key=fingguVar_paid_estimates.get)
            fingguVar_rec = (
                f"Cheapest paid option: {fingguVar_cheapest} "
                f"(~${fingguVar_paid_estimates[fingguVar_cheapest]:.4f}). "
                f"Or set FINGGU_GEMINI_KEY or FINGGU_GROQ_KEY for free."
            )
        else:
            fingguVar_rec = (
                "No providers configured. Set FINGGU_GEMINI_KEY (free) in your .env file."
            )

        return FingguCostEstimate(
            loop_type=loop_type.value,
            goal_length_chars=len(goal),
            estimated_iterations=fingguVar_avg_iter,
            tokens_per_iteration=fingguVar_tokens_per_iter,
            total_tokens_estimated=fingguVar_total,
            free_providers=fingguVar_free_providers,
            paid_estimates=fingguVar_paid_estimates,
            recommendation=fingguVar_rec,
            can_run_free=fingguVar_can_free,
        )

    def finggu_compare_all(self, total_tokens: int) -> list[dict]:
        """Compare cost across all providers for a given token count."""
        fingguVar_results = []
        for fingguVar_prov, fingguVar_info in FINGGU_PROVIDER_PRICING.items():
            fingguVar_cost = (
                total_tokens / 1000 * fingguVar_info.get("per_1k_input", 0) +
                total_tokens / 1000 * fingguVar_info.get("per_1k_output", 0)
            )
            fingguVar_results.append({
                "provider": fingguVar_prov,
                "estimated_cost_usd": round(fingguVar_cost, 6),
                "free_tier": fingguVar_info.get("free_tier", False),
                "free_limit": fingguVar_info.get("free_limit", ""),
            })
        return sorted(fingguVar_results, key=lambda x: x["estimated_cost_usd"])
