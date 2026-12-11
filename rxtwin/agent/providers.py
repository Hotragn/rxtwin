"""Model providers for the agent loop: Anthropic, OpenAI-compatible (Groq and others) and Gemini.

Each provider opens a Session that keeps the conversation in the provider's own native format,
so nothing is lost between turns (Gemini thought signatures, Anthropic thinking blocks).
A Session has three calls:
    step()                 -> Turn: the model's text, its tool calls and token usage
    add_tool_results(...)  -> send the results of the last turn's tool calls back
    add_user(text)         -> add a plain user message (used for the budget reminder)

Keys come from the environment only: ANTHROPIC_API_KEY, GEMINI_API_KEY, GROQ_API_KEY,
or OPENAI_API_KEY with OPENAI_BASE_URL. Nothing here writes a key anywhere.
"""
from __future__ import annotations

import json
import os
import random
import time
from dataclasses import dataclass, field

import requests


@dataclass
class ToolCall:
    id: str
    name: str
    args: dict


@dataclass
class Turn:
    text: str
    tool_calls: list[ToolCall]
    usage: dict = field(default_factory=dict)   # input_tokens, output_tokens, thinking_tokens
    stop: str = ""
    latency_s: float = 0.0


class ProviderError(RuntimeError):
    def __init__(self, msg, body=None):
        super().__init__(msg)
        self.body = body


# Prices in USD per 1M tokens, copied from the vendor pricing pages on Thu Dec 10 2026.
# Used only to estimate spend in eval/spend.csv. Thinking tokens are billed as output.
PRICES = {
    "gemini-3.8-flash": (0.75, 3.75),
    "gemini-3.6-flash": (0.75, 3.75),
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.1-flash-lite": (0.25, 1.50),
    "gemini-4-hydrogen": (1.50, 7.50),
    "gemini-4-neon": (3.00, 15.00),
    "openai/gpt-oss-120b": (0.33, 0.71),
    "openai/gpt-oss-20b": (0.17, 0.36),
    "qwen/qwen3.8-27b": (0.80, 4.00),
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}


def cost_usd(model: str, usage: dict) -> float | None:
    p = PRICES.get(model)
    if p is None and model.startswith(("groq/", "litellm/")):   # LiteLLM names carry the provider in front
        p = PRICES.get(model.split("/", 1)[1])
    if not p:
        return None
    out = usage.get("output_tokens", 0) + usage.get("thinking_tokens", 0)
    return (usage.get("input_tokens", 0) * p[0] + out * p[1]) / 1e6


RETRY_LOG: list = []   # (time, url host, status or error), for the run log; never holds keys

import threading as _threading

_WAIT = _threading.local()


def backoff_wait_s() -> float:
    """Seconds this thread has slept in provider backoff (rate limits, 5xx). The agent loop leaves this
    out of its wall-time limit, so a provider's throttling does not count against the agent."""
    return getattr(_WAIT, "s", 0.0)


def _backoff(seconds: float):
    _WAIT.s = backoff_wait_s() + seconds
    time.sleep(seconds)


def _post(url, headers, body, timeout=180, tries=10):
    """POST JSON with retries on 429 and 5xx. A 400 'tool_use_failed' (the model wrote a tool call the API
    could not parse) is raised at once with the body, so the session can recover the call from
    failed_generation. Raises ProviderError with the API's message otherwise. Returns (json, retries)."""
    last = None
    for i in range(tries):
        r = None
        try:
            r = requests.post(url, headers=headers, json=body, timeout=timeout)
        except requests.RequestException as e:
            last = f"{type(e).__name__}: {e}"
        else:
            if r.status_code == 200:
                return r.json(), i
            last = f"HTTP {r.status_code}: {r.text[:500]}"
            retry = r.status_code in (408, 429, 500, 502, 503, 504)
            if r.status_code == 400 and "tool_use_failed" in r.text:
                try:
                    body = r.json()
                except ValueError:
                    body = None
                raise ProviderError(last, body=body)
            if not retry:
                raise ProviderError(last)
        RETRY_LOG.append((time.time(), url.split("/")[2], last[:120]))
        ra = None
        try:
            ra = float(r.headers.get("retry-after", "")) if r is not None else None
        except ValueError:
            ra = None
        _backoff(ra if ra and ra < 120 else min(90, 3 * 2 ** i) * (0.5 + random.random()))
    raise ProviderError(last or "request failed")


# ---------------------------------------------------------------- Gemini (REST, generateContent)

class GeminiSession:
    URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def __init__(self, model, system, user, tools, thinking_level=None, max_output_tokens=8192):
        self.model = model
        self.key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if not self.key:
            raise ProviderError("GEMINI_API_KEY is not set")
        self.system = system
        self.contents = [{"role": "user", "parts": [{"text": user}]}]
        self.tools = [{"functionDeclarations": [
            {"name": t["name"], "description": t["description"], "parameters": t["parameters"]} for t in tools]}] if tools else None
        self.gen = {"maxOutputTokens": max_output_tokens}
        if thinking_level:
            self.gen["thinkingConfig"] = {"thinkingLevel": thinking_level}
        self._pending = []

    def step(self) -> Turn:
        body = {"systemInstruction": {"parts": [{"text": self.system}]}, "contents": self.contents,
                "generationConfig": self.gen}
        if self.tools:
            body["tools"] = self.tools
            body["toolConfig"] = {"functionCallingConfig": {"mode": "AUTO"}}
        t0 = time.monotonic()
        d, retries = _post(self.URL.format(model=self.model), {"x-goog-api-key": self.key, "Content-Type": "application/json"}, body)
        dt = time.monotonic() - t0
        cands = d.get("candidates") or []
        if not cands:
            raise ProviderError("no candidates: " + json.dumps(d.get("promptFeedback", d))[:300])
        content = cands[0].get("content") or {"role": "model", "parts": []}
        content.setdefault("role", "model")
        content.setdefault("parts", [])
        self.contents.append(content)       # keep the parts as returned, thought signatures included
        text, calls = [], []
        for i, part in enumerate(content["parts"]):
            if "functionCall" in part:
                fc = part["functionCall"]
                calls.append(ToolCall(fc.get("id") or f"call_{len(self.contents)}_{i}", fc["name"], fc.get("args") or {}))
            elif "text" in part and not part.get("thought"):
                text.append(part["text"])
        self._pending = calls
        u = d.get("usageMetadata", {})
        usage = {"input_tokens": u.get("promptTokenCount", 0), "output_tokens": u.get("candidatesTokenCount", 0),
                 "thinking_tokens": u.get("thoughtsTokenCount", 0), "retries": retries}
        return Turn("".join(text), calls, usage, cands[0].get("finishReason", ""), dt)

    def add_tool_results(self, results):
        parts = []
        for call, content in results:
            resp = {"name": call.name, "response": {"result": content}}
            if not call.id.startswith("call_"):
                resp["id"] = call.id
            parts.append({"functionResponse": resp})
        self.contents.append({"role": "user", "parts": parts})

    def add_user(self, text):
        self.contents.append({"role": "user", "parts": [{"text": text}]})


# ---------------------------------------------------------------- OpenAI-compatible chat completions

class OpenAICompatSession:
    def __init__(self, model, system, user, tools, base_url, key_env, reasoning_effort=None,
                 max_output_tokens=8192, temperature=None):
        self.model = model
        self.key = os.environ.get(key_env)
        if not self.key:
            raise ProviderError(f"{key_env} is not set")
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        self.tools = [{"type": "function", "function": t} for t in tools] if tools else None
        self.extra = {"max_completion_tokens": max_output_tokens}
        if reasoning_effort:
            self.extra["reasoning_effort"] = reasoning_effort
        if temperature is not None:
            self.extra["temperature"] = temperature

    def step(self) -> Turn:
        body = {"model": self.model, "messages": self.messages, **self.extra}
        if self.tools:
            body["tools"] = self.tools
            body["tool_choice"] = "auto"
        t0 = time.monotonic()
        for attempt in range(3):
            try:
                d, retries = _post(self.url, {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}, body)
                break
            except ProviderError as e:
                rec = _recover_tool_call(e.body)
                if rec is not None:
                    return self._recovered(rec, time.monotonic() - t0)
                if e.body is None or attempt == 2:
                    raise
        dt = time.monotonic() - t0
        ch = d["choices"][0]
        m = ch["message"]
        keep = {"role": "assistant", "content": m.get("content") or ""}
        if m.get("tool_calls"):
            keep["tool_calls"] = m["tool_calls"]
        self.messages.append(keep)
        calls = []
        for tc in m.get("tool_calls") or []:
            raw = tc["function"].get("arguments") or "{}"
            try:
                args = json.loads(raw) if isinstance(raw, str) else raw
            except json.JSONDecodeError:
                args = {"_unparsed": raw}
            calls.append(ToolCall(tc["id"], tc["function"]["name"], args if isinstance(args, dict) else {"_value": args}))
        u = d.get("usage", {})
        det = u.get("completion_tokens_details") or {}
        usage = {"input_tokens": u.get("prompt_tokens", 0), "output_tokens": u.get("completion_tokens", 0),
                 "reasoning_tokens_in_output": det.get("reasoning_tokens", 0), "retries": retries}
        return Turn(m.get("content") or "", calls, usage, ch.get("finish_reason", ""), dt)

    def _recovered(self, call, dt):
        """The API refused the model's tool call as unparseable JSON, but failed_generation holds it.
        Keep it as a normal tool call; the tape marks it recovered. Token counts are not returned for it."""
        self._n_recovered = getattr(self, "_n_recovered", 0) + 1
        call.id = f"recovered_{len(self.messages)}_{self._n_recovered}"
        self.messages.append({"role": "assistant", "content": "", "tool_calls": [
            {"id": call.id, "type": "function", "function": {"name": call.name, "arguments": json.dumps(call.args)}}]})
        return Turn("", [call], {"input_tokens": 0, "output_tokens": 0, "recovered_tool_call": 1}, "tool_calls_recovered", dt)

    def add_tool_results(self, results):
        for call, content in results:
            self.messages.append({"role": "tool", "tool_call_id": call.id, "content": content})

    def add_user(self, text):
        self.messages.append({"role": "user", "content": text})


def _recover_tool_call(body):
    """Parse failed_generation from an OpenAI-compatible 400 tool_use_failed. gpt-oss sometimes writes raw
    Python as `arguments` (its built-in python tool's habit) instead of {"code": ...}. Returns a ToolCall or None."""
    import re
    try:
        fg = body["error"]["failed_generation"]
    except (TypeError, KeyError):
        return None
    if not isinstance(fg, str):
        return None
    try:
        obj = json.loads(fg)
        if isinstance(obj, dict) and obj.get("name"):
            args = obj.get("arguments") or obj.get("parameters") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {"code": args}
            return ToolCall("", obj["name"], args if isinstance(args, dict) else {"code": str(args)})
    except json.JSONDecodeError:
        pass
    m = re.match(r'^\s*\{\s*"name"\s*:\s*"([A-Za-z_][\w]*)"\s*,\s*"arguments"\s*:\s*(.*?)\s*\}?\s*$', fg, re.S)
    if not m:
        return None
    name, raw = m.group(1), m.group(2)
    if raw.startswith("{"):
        try:
            return ToolCall("", name, json.loads(raw))
        except json.JSONDecodeError:
            pass
    if raw.endswith('"'):
        raw = raw[:-1]
    if raw.startswith('"'):
        raw = raw[1:]
    if name != "run_python":
        return None          # only code can be recovered from raw text; other tools need real arguments
    return ToolCall("", name, {"code": raw})


# ---------------------------------------------------------------- LiteLLM (every OpenAI-shaped provider)

LITELLM_TRANSIENT = ("RateLimitError", "ServiceUnavailableError", "InternalServerError", "APIConnectionError",
                     "Timeout", "BadGatewayError")


def _litellm_error_body(e):
    """LiteLLM puts the provider's JSON error inside the exception text. Pull it out so a Groq
    tool_use_failed can still be recovered from failed_generation."""
    body = getattr(e, "body", None)
    if isinstance(body, dict) and body:
        return body if "error" in body else {"error": body}
    msg = str(getattr(e, "message", "") or e)
    i = msg.find("{")
    while i != -1:
        try:
            obj, _ = json.JSONDecoder().raw_decode(msg[i:])
            if isinstance(obj, dict):
                return obj if "error" in obj else {"error": obj}
        except ValueError:
            pass
        i = msg.find("{", i + 1)
    return None


def _daily_cap_wait_s(text: str):
    """Seconds to wait if the error says a per-day quota is used up (Groq: 'tokens per day (TPD) ...
    Please try again in 7m12.5s'). None if it is not a daily cap. Capped at 3 hours a wait."""
    import re
    low = text.lower()
    if not ("per day" in low or "(tpd)" in low or "(rpd)" in low):
        return None
    m = re.search(r"try again in\s*(?:(\d+)h)?\s*(?:(\d+)m)?\s*(?:([\d.]+)s)?", text)
    if not m or not any(m.groups()):
        return 600.0
    h, mi, se = (float(x) if x else 0.0 for x in m.groups())
    return min(3 * 3600.0, h * 3600 + mi * 60 + se + 5)


class LiteLLMSession:
    """One session for Groq, Cerebras, OpenRouter, NVIDIA NIM, a local llama.cpp server or a vLLM endpoint,
    all through litellm.completion. The model string is LiteLLM's own, for example
    groq/openai/gpt-oss-120b, cerebras/gpt-oss-120b, openrouter/google/gemma-4-31b-it:free,
    nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b, or hosted_vllm/<served name> with api_base."""

    def __init__(self, model, system, user, tools, api_base=None, api_key=None, reasoning_effort=None,
                 max_output_tokens=8192, temperature=None, tries=10):
        os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")   # no network fetch at import
        import litellm
        litellm.drop_params = False
        self.litellm = litellm
        self.model = model
        self.messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        self.tools = [{"type": "function", "function": t} for t in tools] if tools else None
        self.kw = {"max_tokens": max_output_tokens, "num_retries": 0}
        if api_base:
            self.kw["api_base"] = api_base
        if api_key:
            self.kw["api_key"] = os.environ.get(api_key, api_key) if api_key.isupper() else api_key
        if reasoning_effort:
            self.kw["reasoning_effort"] = reasoning_effort
        if temperature is not None:
            self.kw["temperature"] = temperature
        self.tries = tries

    def _call(self):
        kw = dict(self.kw)
        if self.tools:
            kw["tools"] = self.tools
            kw["tool_choice"] = "auto"
        last = None
        i = 0
        daily_waits = 0
        while i < self.tries:
            try:
                return self.litellm.completion(model=self.model, messages=self.messages, **kw), i
            except Exception as e:                      # noqa: BLE001 - sorted by class name below
                name = type(e).__name__
                text = str(e)
                last = f"{name}: {text[:500]}"
                if name == "BadRequestError" and "tool_use_failed" in text:
                    raise ProviderError(last, body=_litellm_error_body(e)) from e
                if "Request too large" in text or "request_too_large" in text:
                    # one request above the provider's per-request cap (Groq free: 8,000 tokens a minute)
                    raise ProviderError("provider_limit: " + last) from e
                wait = _daily_cap_wait_s(text)
                if wait is not None and daily_waits < 6:
                    # a daily quota is used up: wait for it to refill instead of failing every remaining run
                    daily_waits += 1
                    RETRY_LOG.append((time.time(), self.model.split("/")[0], f"daily cap, waiting {wait:.0f} s"))
                    print(f"[provider] daily cap on {self.model}, waiting {wait:.0f} s", flush=True)
                    _backoff(wait)
                    continue
                if name not in LITELLM_TRANSIENT:
                    raise ProviderError(last) from e
                i += 1
                RETRY_LOG.append((time.time(), self.model.split("/")[0], last[:120]))
                ra = None
                resp = getattr(e, "response", None)
                try:
                    ra = float(resp.headers.get("retry-after", "")) if resp is not None else None
                except (ValueError, AttributeError):
                    ra = None
                _backoff(ra if ra and ra < 120 else min(90, 3 * 2 ** i) * (0.5 + random.random()))
        raise ProviderError(last or "request failed")

    def step(self) -> Turn:
        t0 = time.monotonic()
        for attempt in range(3):
            try:
                r, retries = self._call()
                break
            except ProviderError as e:
                rec = _recover_tool_call(e.body)
                if rec is not None:
                    return self._recovered(rec, time.monotonic() - t0)
                if e.body is None or attempt == 2:
                    raise
        dt = time.monotonic() - t0
        ch = r.choices[0]
        m = ch.message
        tcs = [{"id": tc.id, "type": "function",
                "function": {"name": tc.function.name, "arguments": tc.function.arguments or "{}"}}
               for tc in (m.tool_calls or [])]
        keep = {"role": "assistant", "content": m.content or ""}
        if tcs:
            keep["tool_calls"] = tcs
        self.messages.append(keep)
        calls = []
        for tc in tcs:
            raw = tc["function"]["arguments"]
            try:
                args = json.loads(raw) if isinstance(raw, str) else raw
            except json.JSONDecodeError:
                args = {"_unparsed": raw}
            calls.append(ToolCall(tc["id"], tc["function"]["name"], args if isinstance(args, dict) else {"_value": args}))
        u = r.usage
        det = getattr(u, "completion_tokens_details", None)
        usage = {"input_tokens": getattr(u, "prompt_tokens", 0) or 0, "output_tokens": getattr(u, "completion_tokens", 0) or 0,
                 "reasoning_tokens_in_output": (getattr(det, "reasoning_tokens", 0) or 0) if det else 0, "retries": retries}
        return Turn(m.content or "", calls, usage, ch.finish_reason or "", dt)

    _recovered = OpenAICompatSession._recovered
    add_tool_results = OpenAICompatSession.add_tool_results
    add_user = OpenAICompatSession.add_user


# ---------------------------------------------------------------- Anthropic (official SDK)

class AnthropicSession:
    def __init__(self, model, system, user, tools, effort="medium", max_output_tokens=16000):
        try:
            import anthropic
        except ImportError as e:   # the SDK is in requirements.txt
            raise ProviderError("pip install anthropic") from e
        self.client = anthropic.Anthropic()   # reads ANTHROPIC_API_KEY or an `ant auth login` profile
        self.model = model
        self.system = system
        self.messages = [{"role": "user", "content": user}]
        self.tools = [{"name": t["name"], "description": t["description"], "input_schema": t["parameters"]} for t in tools]
        self.kw = {"max_tokens": max_output_tokens, "thinking": {"type": "adaptive"},
                   "output_config": {"effort": effort}}

    def step(self) -> Turn:
        t0 = time.monotonic()
        kw = dict(self.kw)
        if self.tools:
            kw["tools"] = self.tools
        r = self.client.messages.create(model=self.model, system=self.system, messages=self.messages, **kw)
        dt = time.monotonic() - t0
        self.messages.append({"role": "assistant", "content": r.content})   # thinking blocks passed back unchanged
        text, calls = [], []
        for b in r.content:
            if b.type == "text":
                text.append(b.text)
            elif b.type == "tool_use":
                calls.append(ToolCall(b.id, b.name, dict(b.input)))
        usage = {"input_tokens": r.usage.input_tokens, "output_tokens": r.usage.output_tokens}
        if r.stop_reason == "refusal":
            text.append("[refusal]")
        return Turn("".join(text), calls, usage, r.stop_reason or "", dt)

    def add_tool_results(self, results):
        self.messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": c.id, "content": content} for c, content in results]})

    def add_user(self, text):
        self.messages.append({"role": "user", "content": text})


# ---------------------------------------------------------------- factory

@dataclass
class ModelSpec:
    provider: str            # litellm | gemini | anthropic | groq | openai (groq and openai go through LiteLLM)
    model: str
    options: dict = field(default_factory=dict)

    @property
    def label(self):
        return f"{self.provider}:{self.model}"


DEFAULTS = {
    "anthropic": "claude-opus-5-5",
    "gemini": "gemini-3.8-flash",
    "groq": "qwen/qwen3.8-27b",
    "litellm": "groq/qwen/qwen3.8-27b",
}

# With no --model, the first provider whose key is set, and its default model. The pre-registered primary
# model (qwen3.8-27b) comes first, on Cerebras or Groq. Model ids are from each provider's own model list
# (Dec 10 2026); OpenRouter's and NVIDIA's lists have no free qwen3.8-27b, so they get another model.
AUTO = [
    ("CEREBRAS_API_KEY", "litellm", "cerebras/qwen-3.8-27b"),
    ("GROQ_API_KEY", "groq", "qwen/qwen3.8-27b"),
    ("GEMINI_API_KEY", "gemini", "gemini-3.8-flash"),
    ("OPENROUTER_API_KEY", "litellm", "openrouter/google/gemma-4-31b-it:free"),
    ("NVIDIA_NIM_API_KEY", "litellm", "nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b"),
    ("OPENAI_BASE_URL", "openai", None),            # vLLM, Ollama or llama.cpp: set OPENAI_MODEL too
    ("ANTHROPIC_API_KEY", "anthropic", "claude-opus-5-5"),
]


def parse_model(s: str | None) -> ModelSpec:
    """'groq:qwen/qwen3.8-27b', 'litellm:cerebras/qwen-3.8-27b', 'gemini:gemini-3.8-flash',
    'openai:<served name>' (with OPENAI_BASE_URL), 'anthropic:claude-opus-5-5', or a bare provider name.
    With nothing given, picks the first provider in AUTO whose key is set."""
    if not s:
        for env, prov, model in AUTO:
            if os.environ.get(env):
                model = model or os.environ.get("OPENAI_MODEL", "")
                if not model:
                    raise ProviderError("OPENAI_BASE_URL is set but OPENAI_MODEL is not (see .env.example).")
                return ModelSpec(prov, model)
        raise ProviderError("No model key found. Set one of " + ", ".join(e for e, _, _ in AUTO) +
                            " (see .env.example), or run with no key: make demo and make replay need none.")
    prov, _, model = s.partition(":")
    if prov not in ("gemini", "groq", "openai", "anthropic", "litellm"):
        raise ProviderError(f"unknown provider {prov!r}")
    return ModelSpec(prov, model or DEFAULTS.get(prov, ""))


def open_session(spec: ModelSpec, system: str, user: str, tools: list[dict]):
    o = spec.options
    if spec.provider == "gemini":
        return GeminiSession(spec.model, system, user, tools, thinking_level=o.get("thinking_level"),
                             max_output_tokens=o.get("max_output_tokens", 8192))
    if spec.provider in ("groq", "litellm", "openai"):
        # 'groq:openai/gpt-oss-120b' is kept as a short form of 'litellm:groq/openai/gpt-oss-120b'.
        # 'openai:<model>' with OPENAI_BASE_URL is any OpenAI-compatible server (vLLM, llama.cpp).
        model = spec.model
        base = o.get("api_base")
        if spec.provider == "groq":
            model = "groq/" + model
        elif spec.provider == "openai":
            model = "openai/" + model
            base = base or os.environ.get("OPENAI_BASE_URL")
            if not os.environ.get("OPENAI_API_KEY") and not o.get("api_key"):
                o = {**o, "api_key": "none"}          # local servers take any key
        return LiteLLMSession(model, system, user, tools, api_base=base, api_key=o.get("api_key"),
                              reasoning_effort=o.get("reasoning_effort"), temperature=o.get("temperature"),
                              max_output_tokens=o.get("max_output_tokens", 8192))
    if spec.provider == "anthropic":
        return AnthropicSession(spec.model, system, user, tools, effort=o.get("effort", "medium"))
    raise ProviderError(spec.provider)
