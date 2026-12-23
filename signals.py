import json

from config import SIGNAL_TYPES
from llm import LLMError, ask_big_pickle


def _extract_json(text: str) -> dict:
    """Extract the first JSON object from a model response."""
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in the model response.")

    return json.loads(text[start : end + 1])


def _empty_result(company: str, reason: str) -> dict:
    return {
        "company": company,
        "signal_type": "noise",
        "strength": 1,
        "reason": reason,
        "headline": "",
    }


def classify_company_signals(company: str, articles: list[dict]) -> dict:
    """
    Classify the strongest buying signal in a company's recent headlines.

    Returns a dictionary with signal_type, strength, reason, and headline.
    """
    usable_articles = [
        article
        for article in articles
        if article.get("title")
    ]

    if not usable_articles:
        return _empty_result(company, "No usable headlines were found.")

    headlines_text = "\n".join(
        f"- {article['title']} ({article.get('published', 'date unknown')})"
        for article in usable_articles
    )

    prompt = f"""
You are a B2B buying-signal classifier for an AI and software company.

Company: {company}

Recent public headlines:
{headlines_text}

Choose the single strongest buying signal from these categories:

- funding: new investment, fundraising, or capital raise
- hiring: rapid hiring, new team, or expansion of a function
- product: new product launch, AI initiative, or major platform change
- expansion: new market, office, acquisition, or geographic growth
- leadership: new CTO, CIO, CRO, VP, or other senior appointment
- noise: awards, unrelated news, minor updates, or no clear buying signal

Return only a JSON object in exactly this format:

{{
  "signal_type": "one of {', '.join(SIGNAL_TYPES)}",
  "strength": 1,
  "reason": "one sentence explaining why this signal matters for a BD team",
  "headline": "the exact headline that supports the signal"
}}

Rules:
- Pick only one signal type.
- Strength must be an integer from 1 to 10.
- Use 8 to 10 only for a clear, recent, high-value trigger.
- Use 1 to 3 for weak, old, or irrelevant news.
- If the headlines are unrelated to a buying trigger, use "noise".
- Do not invent facts that are not in the headlines.
- Return JSON only. Do not include markdown or explanation outside the JSON.
"""

    try:
        raw_response = ask_big_pickle(prompt)
        result = _extract_json(raw_response)
    except (LLMError, ValueError, json.JSONDecodeError) as exc:
        return _empty_result(company, f"Classification failed: {exc}")

    signal_type = str(result.get("signal_type", "noise")).lower().strip()
    if signal_type not in SIGNAL_TYPES:
        signal_type = "noise"

    try:
        strength = int(result.get("strength", 1))
    except (TypeError, ValueError):
        strength = 1

    strength = max(1, min(strength, 10))

    return {
        "company": company,
        "signal_type": signal_type,
        "strength": strength,
        "reason": str(result.get("reason", "No reason provided.")).strip(),
        "headline": str(result.get("headline", "")).strip(),
    }


if __name__ == "__main__":
    sample_articles = [
        {
            "title": "Stripe expands its AI fraud detection team with 40 new hires",
            "published": "Fri, 18 Dec 2026 10:00:00 GMT",
        },
        {
            "title": "Stripe wins a workplace culture award",
            "published": "Thu, 17 Dec 2026 09:00:00 GMT",
        },
    ]

    result = classify_company_signals("Stripe", sample_articles)
    print(json.dumps(result, indent=2))
