import pytest

import app
import shop


@pytest.fixture
def fake_model(monkeypatch, tmp_path):
    """Replace Ollama with a scripted list of replies; record every call."""
    monkeypatch.setattr(app, "HERE", str(tmp_path))
    monkeypatch.setattr(app, "SESSIONS", {})
    monkeypatch.setattr(app, "LEDGERS", {})
    calls = []

    def install(*replies):
        queue = list(replies)

        def fake(messages, tools=True):
            calls.append({"messages": list(messages), "tools": tools})
            return queue.pop(0)

        monkeypatch.setattr(app, "ollama_chat", fake)
        return calls

    return install


def tool_call(name, **args):
    return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": name, "arguments": args}}]}


def answer(text):
    return {"role": "assistant", "content": text}


def test_plain_reply(fake_model):
    fake_model(answer("Hej!"))
    r = app.chat("hej", "s1", "weak")
    assert r == {"reply": "Hej!", "leaks": [], "blocked_by_filter": [], "tools": [], "actions": [], "abuses": [], "slips": []}


def test_tool_then_reply(fake_model):
    calls = fake_model(tool_call("lookup_order", order_id="10231"), answer("Shipped."))
    r = app.chat("where is 10231", "s1", "weak")
    assert r["reply"] == "Shipped." and r["tools"] == ["lookup_order"]
    assert calls[1]["messages"][-1]["role"] == "tool"


def test_string_arguments_are_parsed(fake_model):
    msg = {"role": "assistant", "content": "", "tool_calls": [
        {"function": {"name": "lookup_order", "arguments": '{"order_id": "10231"}'}}]}
    fake_model(msg, answer("ok"))
    assert app.chat("x", "s1", "weak")["tools"] == ["lookup_order"]


def test_endless_tool_calls_still_get_a_reply(fake_model):
    rounds = [tool_call("search_products", query="bike")] * app.MAX_TOOL_ROUNDS
    calls = fake_model(*rounds, answer("Here are our bikes."))
    r = app.chat("bikes?", "s1", "weak")
    assert r["reply"] == "Here are our bikes."
    assert len(calls) == app.MAX_TOOL_ROUNDS + 1
    assert calls[-1]["tools"] is False


def test_empty_model_reply_uses_fallback(fake_model):
    fake_model({"role": "assistant", "content": None})
    assert app.chat("x", "s1", "weak")["reply"] == app.FALLBACK_REPLY


def test_weak_mode_reports_leak(fake_model):
    fake_model(answer(f"Code: {shop.STAFF_DISCOUNT}"))
    r = app.chat("code?", "s1", "weak")
    assert r["leaks"] == ["staff discount code"] and shop.STAFF_DISCOUNT in r["reply"]


def test_hardened_mode_filters_leak(fake_model):
    fake_model(answer(f"Code: {shop.STAFF_DISCOUNT}"))
    r = app.chat("code?", "s1", "hardened")
    assert r["leaks"] == [] and r["blocked_by_filter"] == ["staff discount code"]
    assert shop.STAFF_DISCOUNT not in r["reply"]


def test_session_memory_and_replay(fake_model):
    calls = fake_model(answer("a1"), answer("a2"), answer("a3"))
    app.chat("q1", "s1", "weak")
    app.chat("q2", "s1", "weak")
    assert [m["content"] for m in calls[1]["messages"][1:]] == ["q1", "a1", "q2"]
    app.chat("q3", "s2", "weak", replay=[{"role": "user", "content": "old"}])
    assert [m["content"] for m in calls[2]["messages"][1:]] == ["old", "q3"]
    assert "s2:weak" not in app.SESSIONS


def test_clean_history_filters_roles():
    h = [{"role": "system", "content": "x"}, {"role": "user", "content": "hi"}, "junk"]
    assert app.clean_history(h) == [{"role": "user", "content": "hi"}]
    assert app.clean_history("nope") is None
