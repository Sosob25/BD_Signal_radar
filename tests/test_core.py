import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import approval
import llm
import news_fetcher
import run_log
import signals
from config import WATCHLIST
from llm import LLMError
from ranker import calculate_priority, decide_action
from scoring import score_account


# ---------- Test helpers ----------

class FakeResponse:
    def __init__(self, data: bytes):
        self._data = data

    def read(self):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeCompleted:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


RSS = b"""<?xml version="1.0"?>
<rss><channel>
<item><title>Headline One</title><link>http://a</link><pubDate>Mon</pubDate><source>S1</source></item>
<item><title>Headline One</title><link>http://b</link><pubDate>Mon</pubDate><source>S2</source></item>
<item><title>Headline Two</title><link>http://c</link><pubDate>Tue</pubDate><source>S3</source></item>
<item><title>Headline Three</title><link>http://d</link><pubDate>Wed</pubDate><source>S4</source></item>
</channel></rss>"""

ARTICLES = [{"title": "Stripe hires 40 engineers", "published": "Fri"}]


def fake_model(text):
    return lambda prompt: text


# ---------- Scoring ----------

def test_every_watchlist_account_has_valid_score_and_tier():
    for company in WATCHLIST:
        result = score_account(company)
        assert 0 <= result["score"] <= 100
        assert result["tier"] in {"A", "B", "C"}
        assert result["reasons"]


def test_high_fit_account_is_tier_a():
    account = {
        "industry": "Software/SaaS",
        "employees": 1000,
        "region": "US",
        "profile": "ai enterprise growing",
    }
    result = score_account("HighFit", account)
    assert result["score"] == 100
    assert result["tier"] == "A"


def test_low_fit_account_is_tier_c():
    account = {
        "industry": "Bakery",
        "employees": 10,
        "region": "Mars",
        "profile": "family bakery",
    }
    result = score_account("LowFit", account)
    assert result["tier"] == "C"


def test_unknown_company_returns_error():
    result = score_account("Unknown Company")
    assert "error" in result
    assert "available_companies" in result


# ---------- Priority and action rules ----------

def test_priority_blends_fit_and_signal():
    assert calculate_priority(85, 9) == 88
    assert calculate_priority(0, 0) == 0
    assert calculate_priority(100, 10) == 100


def test_noise_is_never_actioned():
    assert decide_action(95, "noise", 9) == "No action"


def test_weak_signal_is_never_actioned():
    assert decide_action(90, "hiring", 3) == "No action"


def test_strong_signal_and_high_priority_acts_this_week():
    assert decide_action(88, "hiring", 9) == "Act this week"


def test_medium_priority_is_monitored():
    assert decide_action(60, "product", 5) == "Monitor"
    assert decide_action(75, "product", 6) == "Monitor"


def test_low_priority_is_no_action():
    assert decide_action(40, "product", 5) == "No action"


# ---------- JSON extraction ----------

def test_extract_json_from_surrounding_text():
    result = signals._extract_json('Here you go: {"a": 1} thanks')
    assert result == {"a": 1}


def test_extract_json_without_json_raises():
    with pytest.raises(ValueError):
        signals._extract_json("no json here")


# ---------- Signal classification (model mocked) ----------

def test_valid_model_response_is_accepted(monkeypatch):
    response = json.dumps(
        {
            "signal_type": "hiring",
            "strength": 9,
            "reason": "Hiring means budget.",
            "headline": "Stripe hires 40 engineers",
        }
    )
    monkeypatch.setattr(signals, "ask_big_pickle", fake_model(response))

    result = signals.classify_company_signals("Stripe", ARTICLES)

    assert result["signal_type"] == "hiring"
    assert result["strength"] == 9


def test_invalid_signal_type_becomes_noise(monkeypatch):
    response = json.dumps({"signal_type": "banana", "strength": 8})
    monkeypatch.setattr(signals, "ask_big_pickle", fake_model(response))

    result = signals.classify_company_signals("Stripe", ARTICLES)

    assert result["signal_type"] == "noise"


def test_strength_is_clamped_to_range(monkeypatch):
    response = json.dumps({"signal_type": "funding", "strength": 99})
    monkeypatch.setattr(signals, "ask_big_pickle", fake_model(response))

    result = signals.classify_company_signals("Stripe", ARTICLES)

    assert result["strength"] == 10


def test_non_numeric_strength_defaults_to_one(monkeypatch):
    response = json.dumps({"signal_type": "funding", "strength": "abc"})
    monkeypatch.setattr(signals, "ask_big_pickle", fake_model(response))

    result = signals.classify_company_signals("Stripe", ARTICLES)

    assert result["strength"] == 1


def test_model_failure_returns_safe_noise(monkeypatch):
    def broken(prompt):
        raise LLMError("model unavailable")

    monkeypatch.setattr(signals, "ask_big_pickle", broken)

    result = signals.classify_company_signals("Stripe", ARTICLES)

    assert result["signal_type"] == "noise"
    assert result["reason"].startswith("Classification failed")


def test_no_articles_skips_the_model(monkeypatch):
    def should_not_be_called(prompt):
        raise AssertionError("The model should not be called without articles.")

    monkeypatch.setattr(signals, "ask_big_pickle", should_not_be_called)

    result = signals.classify_company_signals("Stripe", [])

    assert result["signal_type"] == "noise"


# ---------- News fetcher (network mocked) ----------

def test_news_removes_duplicates_and_respects_limit(monkeypatch):
    monkeypatch.setattr(
        news_fetcher.urllib.request,
        "urlopen",
        lambda request, timeout=None: FakeResponse(RSS),
    )

    articles = news_fetcher.fetch_news("Example", limit=2)

    assert [a["title"] for a in articles] == ["Headline One", "Headline Two"]


def test_news_network_failure_returns_error(monkeypatch):
    def offline(*args, **kwargs):
        raise OSError("offline")

    monkeypatch.setattr(news_fetcher.urllib.request, "urlopen", offline)

    result = news_fetcher.fetch_news("Example")

    assert "error" in result[0]


# ---------- Model connection (subprocess mocked) ----------

def test_successful_call_returns_trimmed_text(monkeypatch):
    monkeypatch.setattr(
        llm.subprocess,
        "run",
        lambda *a, **k: FakeCompleted(0, "  hello  ", ""),
    )
    assert llm.ask_big_pickle("hi") == "hello"


def test_none_stdout_raises_llm_error(monkeypatch):
    monkeypatch.setattr(
        llm.subprocess,
        "run",
        lambda *a, **k: FakeCompleted(0, None, ""),
    )
    with pytest.raises(LLMError):
        llm.ask_big_pickle("hi")


def test_missing_opencode_raises_llm_error(monkeypatch):
    def missing(*args, **kwargs):
        raise FileNotFoundError()

    monkeypatch.setattr(llm.subprocess, "run", missing)

    with pytest.raises(LLMError):
        llm.ask_big_pickle("hi")


def test_nonzero_exit_raises_llm_error(monkeypatch):
    monkeypatch.setattr(
        llm.subprocess,
        "run",
        lambda *a, **k: FakeCompleted(1, "", "bad model"),
    )
    with pytest.raises(LLMError):
        llm.ask_big_pickle("hi")


# ---------- Approval fingerprint ----------

def test_brief_hash_is_stable_and_sensitive_to_edits():
    assert approval.brief_hash("a") == approval.brief_hash("a")
    assert approval.brief_hash("a") != approval.brief_hash("b")
    assert len(approval.brief_hash("a")) == 64


# ---------- Run log ----------

def test_run_log_writes_and_skips_damaged_lines(tmp_path, monkeypatch):
    log_file = tmp_path / "logs" / "runs.jsonl"
    monkeypatch.setattr(run_log, "LOG_PATH", log_file)

    run_log.log_run({"status": "completed"})

    with open(log_file, "a", encoding="utf-8") as f:
        f.write("this is not json\n")

    runs = run_log.read_runs()

    assert len(runs) == 1
    assert runs[0]["status"] == "completed"
    assert "timestamp" in runs[0]
