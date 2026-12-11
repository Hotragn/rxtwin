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
    assert (spec.provider, spec.model) == ("groq", "qwen/qwen3.8-27b")


def test_replay_with_no_tapes_exits_cleanly(capsys):
    from rxtwin.agent.replay import main
    assert main(["/nonexistent/tapes"]) == 0
    assert "No tapes to replay" in capsys.readouterr().out
