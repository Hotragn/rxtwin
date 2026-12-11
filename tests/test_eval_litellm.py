"""LiteLLM session: error-body parsing and tool-call recovery offline; one real call when a Groq key is set."""
import os

import pytest

from rxtwin.agent.providers import LiteLLMSession, ModelSpec, _litellm_error_body, _recover_tool_call, cost_usd, open_session


def test_groq_tool_use_failed_is_recovered_from_litellm_text():
    e = Exception('litellm.BadRequestError: GroqException - {"error":{"message":"Failed to parse tool call arguments as JSON",'
                  '"type":"invalid_request_error","code":"tool_use_failed",'
                  '"failed_generation":"{\\"name\\": \\"run_python\\", \\"arguments\\": \\"print(1)\\"}"}}')
    body = _litellm_error_body(e)
    assert body["error"]["code"] == "tool_use_failed"
    call = _recover_tool_call(body)
    assert call.name == "run_python" and call.args == {"code": "print(1)"}


def test_no_json_in_error_gives_none():
    assert _litellm_error_body(Exception("plain failure")) is None


def test_groq_short_form_routes_through_litellm_and_prices():
    s = open_session(ModelSpec("groq", "openai/gpt-oss-20b"), "sys", "hi", [])
    assert isinstance(s, LiteLLMSession) and s.model == "groq/openai/gpt-oss-20b"
    assert cost_usd("groq/openai/gpt-oss-20b", {"input_tokens": 1_000_000, "output_tokens": 0}) == pytest.approx(0.17)


@pytest.mark.network
@pytest.mark.slow
@pytest.mark.skipif(not os.environ.get("GROQ_API_KEY"), reason="needs GROQ_API_KEY")
def test_one_real_tool_call_through_litellm():
    tool = {"name": "add", "description": "Add two integers.",
            "parameters": {"type": "object", "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
                           "required": ["a", "b"]}}
    s = LiteLLMSession("groq/openai/gpt-oss-20b", "Use the add tool to answer.", "What is 2 + 3?", [tool],
                       max_output_tokens=512)
    t = s.step()
    assert t.tool_calls and t.tool_calls[0].name == "add"
    assert t.tool_calls[0].args == {"a": 2, "b": 3}
    s.add_tool_results([(t.tool_calls[0], "5")])
    t2 = s.step()
    assert "5" in t2.text
    assert t.usage["input_tokens"] > 0


def test_daily_cap_wait_parsed_and_minute_cap_ignored():
    from rxtwin.agent.providers import _daily_cap_wait_s
    msg = ("Rate limit reached for model `qwen/qwen3.8-27b` on tokens per day (TPD): Limit 200000, Used 199000, "
           "Requested 3000. Please try again in 7m12.5s.")
    assert _daily_cap_wait_s(msg) == pytest.approx(7 * 60 + 12.5 + 5)
    assert _daily_cap_wait_s("tokens per minute (TPM): Limit 8000. Please try again in 2s") is None
    assert _daily_cap_wait_s("requests per day (RPD): Limit 1000. Please try again in 9h") == 3 * 3600


def test_order_seed_is_independent_of_file_order():
    import hashlib
    ids = [f"test-B{i:02d}" for i in range(20)]
    key = lambda i: hashlib.sha256(f"seed|{i}".encode()).hexdigest()
    assert sorted(ids, key=key) == sorted(reversed(ids), key=key)


def test_auto_pick_with_only_groq_gives_primary_model(monkeypatch):
    from rxtwin.agent.providers import AUTO, parse_model
    for env, _, _ in AUTO:
        monkeypatch.delenv(env, raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "x")
    spec = parse_model(None)
    assert (spec.provider, spec.model) == ("groq", "openai/gpt-oss-120b")


def test_replay_with_no_tapes_exits_cleanly(capsys):
    from rxtwin.agent.replay import main
    assert main(["/nonexistent/tapes"]) == 0
    assert "No tapes to replay" in capsys.readouterr().out


class _Fake:
    """A stand-in for litellm.completion's response object."""
    def __init__(self):
        from types import SimpleNamespace as NS
        fn = NS(name="add", arguments='{"a": 2, "b": 3}')
        msg = NS(content="", tool_calls=[NS(id="call_1", function=fn)])
        self.choices = [NS(message=msg, finish_reason="tool_calls")]
        self.usage = NS(prompt_tokens=100, completion_tokens=10, completion_tokens_details=None, prompt_tokens_details=None)
        self.model = "fake"
        self._hidden_params = {"additional_headers": {"llm_provider-x-ratelimit-limit-tokens-minute": "150000",
                                                      "llm_provider-x-ratelimit-limit-requests-minute": "450"}}


def test_response_cache_means_one_call_per_request(tmp_path, monkeypatch):
    import csv
    monkeypatch.setenv("RXTWIN_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("RXTWIN_CALL_LOG", str(tmp_path / "calls.csv"))
    tool = {"name": "add", "description": "Add.", "parameters": {"type": "object", "properties": {}}}
    calls = []

    def fake_completion(**kw):
        calls.append(kw)
        return _Fake()

    turns = []
    for _ in range(2):
        s = LiteLLMSession("cerebras/qwen-3.8-27b", "sys", "What is 2 + 3?", [tool])
        monkeypatch.setattr(s.litellm, "completion", fake_completion)
        turns.append(s.step())
    assert len(calls) == 1
    assert turns[1].tool_calls[0].args == {"a": 2, "b": 3}
    assert turns[1].usage.get("cache_hit") == 1 and not turns[0].usage.get("cache_hit")
    rows = list(csv.DictReader(open(tmp_path / "calls.csv")))
    assert [r["cache_hit"] for r in rows] == ["0", "1"]
    assert rows[0]["limit_tokens_minute"] == "150000"


def test_run_number_makes_a_new_sample_but_run_one_key_is_unchanged():
    from rxtwin.agent.providers import cache_key
    msgs = [{"role": "user", "content": "hi"}]
    assert cache_key("m", msgs, {}) == cache_key("m", msgs, {}, sample=1)
    assert cache_key("m", msgs, {}, sample=2) != cache_key("m", msgs, {}, sample=1)


def test_cost_cap_stops_before_a_new_call(tmp_path, monkeypatch):
    import csv
    from rxtwin.agent import providers as P
    log = tmp_path / "calls.csv"
    with open(log, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(P.CALL_LOG_FIELDS)
        w.writerow(["t", "r", "C", "q", "cerebras/qwen-3.8-27b", 0, 4_000_000, 1_000_000] + [""] * 9)
        w.writerow(["t", "r", "C", "q", "cerebras/qwen-3.8-27b", 1, 9_000_000, 0] + [""] * 9)   # cached: free
    monkeypatch.setenv("RXTWIN_CALL_LOG", str(log))
    monkeypatch.setenv("RXTWIN_CACHE", "0")
    assert P.list_cost_usd() == pytest.approx(4 * 0.99 + 1.49)
    monkeypatch.setenv("RXTWIN_COST_CAP_USD", "5.00")
    P.STOP.clear(); P.STOP_REASON.clear()
    s = LiteLLMSession("cerebras/qwen-3.8-27b", "sys", "hi", [])
    monkeypatch.setattr(s.litellm, "completion", lambda **kw: (_ for _ in ()).throw(AssertionError("called")))
    with pytest.raises(P.ProviderError, match="cost cap"):
        s.step()
    assert P.STOP.is_set()
    P.STOP.clear(); P.STOP_REASON.clear()


def test_cost_counts_only_calls_since_the_baseline(tmp_path):
    import csv
    from rxtwin.agent import providers as P
    log = tmp_path / "calls.csv"
    with open(log, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(P.CALL_LOG_FIELDS)
        w.writerow(["2026-12-11T12:58:59+00:00", "r", "C", "q", "cerebras/qwen-3.8-27b", 0, 1_000_000, 0] + [""] * 9)
        w.writerow(["2026-12-11T12:59:00+00:00", "r", "C", "q", "cerebras/qwen-3.8-27b", 0, 0, 1_000_000] + [""] * 9)
    assert P.list_cost_usd(path=str(log), since="2026-12-11T12:59:00+00:00") == pytest.approx(1.49)
    assert P.list_cost_usd(path=str(log), since="") == pytest.approx(0.99 + 1.49)
