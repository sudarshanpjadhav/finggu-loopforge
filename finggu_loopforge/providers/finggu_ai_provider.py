"""
FingguLoopForge — AI Provider Chain
Multi-provider fallback: Gemini → Groq → OpenRouter → Mistral → Anthropic

All free tiers first. Paid providers only if explicitly configured.
The loop engine calls this — it never talks to one provider directly.

Finggu Naming: Classes=Finggu*, Functions=finggu_*, Constants=FINGGU_*
"""

import os
import json
import urllib.request
import urllib.error
from typing import Optional

FINGGU_PROVIDER_TIMEOUT = 60
FINGGU_PROVIDER_MAX_TOKENS = 4096

FINGGU_PROVIDERS_ORDER = [
    "gemini",
    "groq",
    "openrouter",
    "mistral",
    "anthropic",
]


class FingguProviderResult:
    def __init__(self, text: str, provider: str, tokens: int = 0, error: str = ""):
        self.text = text
        self.provider = provider
        self.tokens = tokens
        self.error = error
        self.success = bool(text and not error)


class FingguAIProvider:
    """
    Multi-provider AI fallback chain for the loop engine.
    Tries providers in order until one succeeds.

    Usage:
        provider = FingguAIProvider()
        result = provider.finggu_call(system="...", prompt="...")
        print(result.text, "via", result.provider)
    """

    def __init__(self, providers: list = None):
        self._fingguVar_providers = providers or FINGGU_PROVIDERS_ORDER

    def finggu_call(self, system: str, prompt: str) -> FingguProviderResult:
        """Try each provider in order. Returns first successful result."""
        for fingguVar_name in self._fingguVar_providers:
            fingguVar_fn = getattr(self, f"_finggu_call_{fingguVar_name}", None)
            if fingguVar_fn is None:
                continue
            try:
                fingguVar_result = fingguVar_fn(system, prompt)
                if fingguVar_result and fingguVar_result.success:
                    return fingguVar_result
            except Exception as fingguVar_err:
                continue

        return FingguProviderResult(
            text="", provider="none",
            error="All AI providers failed. Set at least one API key in .env"
        )

    def finggu_available_providers(self) -> list[str]:
        """Return list of providers that have API keys configured."""
        fingguVar_available = []
        fingguVar_key_map = {
            "gemini": ["FINGGU_GEMINI_KEY", "GEMINI_API_KEY"],
            "groq": ["FINGGU_GROQ_KEY", "GROQ_API_KEY"],
            "openrouter": ["FINGGU_OPENROUTER_KEY", "OPENROUTER_API_KEY"],
            "mistral": ["FINGGU_MISTRAL_KEY", "MISTRAL_API_KEY"],
            "anthropic": ["FINGGU_ANTHROPIC_KEY", "ANTHROPIC_API_KEY"],
        }
        for fingguVar_prov, fingguVar_keys in fingguVar_key_map.items():
            if any(os.environ.get(k) for k in fingguVar_keys):
                fingguVar_available.append(fingguVar_prov)
        return fingguVar_available

    # ── Gemini Flash (Free) ───────────────────────────────────────────────────

    def _finggu_call_gemini(self, system: str, prompt: str) -> Optional[FingguProviderResult]:
        fingguVar_key = os.environ.get("FINGGU_GEMINI_KEY") or os.environ.get("GEMINI_API_KEY")
        if not fingguVar_key:
            return None
        fingguVar_url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-1.5-flash:generateContent?key={fingguVar_key}"
        )
        fingguVar_body = json.dumps({
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": FINGGU_PROVIDER_MAX_TOKENS},
        }).encode()
        req = urllib.request.Request(
            fingguVar_url, data=fingguVar_body,
            headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=FINGGU_PROVIDER_TIMEOUT) as resp:
            fingguVar_data = json.loads(resp.read())
        fingguVar_text = fingguVar_data["candidates"][0]["content"]["parts"][0]["text"]
        fingguVar_tokens = fingguVar_data.get("usageMetadata", {}).get("totalTokenCount", 0)
        return FingguProviderResult(text=fingguVar_text, provider="gemini", tokens=fingguVar_tokens)

    # ── Groq LLaMA (Free) ────────────────────────────────────────────────────

    def _finggu_call_groq(self, system: str, prompt: str) -> Optional[FingguProviderResult]:
        fingguVar_key = os.environ.get("FINGGU_GROQ_KEY") or os.environ.get("GROQ_API_KEY")
        if not fingguVar_key:
            return None
        fingguVar_body = json.dumps({
            "model": "llama3-70b-8192",
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": FINGGU_PROVIDER_MAX_TOKENS,
            "temperature": 0.3,
        }).encode()
        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=fingguVar_body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {fingguVar_key}",
            },
        )
        with urllib.request.urlopen(req, timeout=FINGGU_PROVIDER_TIMEOUT) as resp:
            fingguVar_data = json.loads(resp.read())
        fingguVar_text = fingguVar_data["choices"][0]["message"]["content"]
        fingguVar_tokens = fingguVar_data.get("usage", {}).get("total_tokens", 0)
        return FingguProviderResult(text=fingguVar_text, provider="groq", tokens=fingguVar_tokens)

    # ── OpenRouter Free Tier ─────────────────────────────────────────────────

    def _finggu_call_openrouter(self, system: str, prompt: str) -> Optional[FingguProviderResult]:
        fingguVar_key = os.environ.get("FINGGU_OPENROUTER_KEY") or os.environ.get("OPENROUTER_API_KEY")
        if not fingguVar_key:
            return None
        fingguVar_body = json.dumps({
            "model": "meta-llama/llama-3.1-8b-instruct:free",
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": FINGGU_PROVIDER_MAX_TOKENS,
        }).encode()
        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=fingguVar_body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {fingguVar_key}",
                "HTTP-Referer": "https://finggu.com",
                "X-Title": "FingguLoopForge",
            },
        )
        with urllib.request.urlopen(req, timeout=FINGGU_PROVIDER_TIMEOUT) as resp:
            fingguVar_data = json.loads(resp.read())
        fingguVar_text = fingguVar_data["choices"][0]["message"]["content"]
        fingguVar_tokens = fingguVar_data.get("usage", {}).get("total_tokens", 0)
        return FingguProviderResult(text=fingguVar_text, provider="openrouter", tokens=fingguVar_tokens)

    # ── Mistral ───────────────────────────────────────────────────────────────

    def _finggu_call_mistral(self, system: str, prompt: str) -> Optional[FingguProviderResult]:
        fingguVar_key = os.environ.get("FINGGU_MISTRAL_KEY") or os.environ.get("MISTRAL_API_KEY")
        if not fingguVar_key:
            return None
        fingguVar_body = json.dumps({
            "model": "mistral-small-latest",
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": FINGGU_PROVIDER_MAX_TOKENS,
            "temperature": 0.3,
        }).encode()
        req = urllib.request.Request(
            "https://api.mistral.ai/v1/chat/completions",
            data=fingguVar_body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {fingguVar_key}",
            },
        )
        with urllib.request.urlopen(req, timeout=FINGGU_PROVIDER_TIMEOUT) as resp:
            fingguVar_data = json.loads(resp.read())
        fingguVar_text = fingguVar_data["choices"][0]["message"]["content"]
        fingguVar_tokens = fingguVar_data.get("usage", {}).get("total_tokens", 0)
        return FingguProviderResult(text=fingguVar_text, provider="mistral", tokens=fingguVar_tokens)

    # ── Anthropic Claude ─────────────────────────────────────────────────────

    def _finggu_call_anthropic(self, system: str, prompt: str) -> Optional[FingguProviderResult]:
        fingguVar_key = os.environ.get("FINGGU_ANTHROPIC_KEY") or os.environ.get("ANTHROPIC_API_KEY")
        if not fingguVar_key:
            return None
        fingguVar_body = json.dumps({
            "model": "claude-haiku-4-5-20251001",
            "max_tokens": FINGGU_PROVIDER_MAX_TOKENS,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }).encode()
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=fingguVar_body,
            headers={
                "Content-Type": "application/json",
                "x-api-key": fingguVar_key,
                "anthropic-version": "2023-06-01",
            },
        )
        with urllib.request.urlopen(req, timeout=FINGGU_PROVIDER_TIMEOUT) as resp:
            fingguVar_data = json.loads(resp.read())
        fingguVar_text = fingguVar_data["content"][0]["text"]
        fingguVar_tokens = fingguVar_data.get("usage", {}).get("input_tokens", 0) + \
                          fingguVar_data.get("usage", {}).get("output_tokens", 0)
        return FingguProviderResult(text=fingguVar_text, provider="anthropic", tokens=fingguVar_tokens)
