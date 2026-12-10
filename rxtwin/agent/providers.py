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
    if not p:
        return None
    out = usage.get("output_tokens", 0) + usage.get("thinking_tokens", 0)
    return (usage.get("input_tokens", 0) * p[0] + out * p[1]) / 1e6


RETRY_LOG: list = []   # (time, url host, status or error), for the run log; never holds keys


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
        time.sleep(ra if ra and ra < 120 else min(90, 3 * 2 ** i) * (0.5 + random.random()))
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
    provider: str            # gemini | groq | openai | anthropic
    model: str
    options: dict = field(default_factory=dict)

    @property
    def label(self):
        return f"{self.provider}:{self.model}"


DEFAULTS = {
    "anthropic": "claude-opus-5-5",
    "gemini": "gemini-3.8-flash",
    "groq": "openai/gpt-oss-120b",
}


def parse_model(s: str | None) -> ModelSpec:
    """'gemini:gemini-3.8-flash', 'groq:openai/gpt-oss-120b', 'anthropic:claude-opus-5-5', or a bare provider name.
    With nothing given, picks the first provider whose key is set."""
    if not s:
        for prov, env in (("anthropic", "ANTHROPIC_API_KEY"), ("gemini", "GEMINI_API_KEY"), ("groq", "GROQ_API_KEY")):
            if os.environ.get(env):
                return ModelSpec(prov, DEFAULTS[prov])
        raise ProviderError("No model key found. Set ANTHROPIC_API_KEY, GEMINI_API_KEY or GROQ_API_KEY (see .env.example).")
    prov, _, model = s.partition(":")
    if prov not in ("gemini", "groq", "openai", "anthropic"):
        raise ProviderError(f"unknown provider {prov!r}")
    return ModelSpec(prov, model or DEFAULTS.get(prov, ""))


def open_session(spec: ModelSpec, system: str, user: str, tools: list[dict]):
    o = spec.options
    if spec.provider == "gemini":
        return GeminiSession(spec.model, system, user, tools, thinking_level=o.get("thinking_level"),
                             max_output_tokens=o.get("max_output_tokens", 8192))
    if spec.provider == "groq":
        return OpenAICompatSession(spec.model, system, user, tools, "https://api.groq.com/openai/v1", "GROQ_API_KEY",
                                   reasoning_effort=o.get("reasoning_effort"), temperature=o.get("temperature"))
    if spec.provider == "openai":
        return OpenAICompatSession(spec.model, system, user, tools, os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
                                   "OPENAI_API_KEY", reasoning_effort=o.get("reasoning_effort"))
    if spec.provider == "anthropic":
        return AnthropicSession(spec.model, system, user, tools, effort=o.get("effort", "medium"))
    raise ProviderError(spec.provider)
