from news_fetcher import fetch_news
from scoring import score_account
from signals import classify_company_signals
from config import WATCHLIST


def calculate_priority(icp_score: int, signal_strength: int) -> int:
    """
    Combine account fit and signal strength into one priority score.

    ICP fit contributes 40%. Buying-signal strength contributes 60%.
    """
    signal_score = signal_strength * 10
    priority = (icp_score * 0.4) + (signal_score * 0.6)
    return round(priority)


def decide_action(priority: int, signal_type: str, strength: int) -> str:
    """Convert the priority score into a simple BD action."""
    if signal_type == "noise" or strength <= 3:
        return "No action"

    if priority >= 75 and strength >= 7:
        return "Act this week"

    if priority >= 55:
        return "Monitor"

    return "No action"


def rank_accounts() -> list[dict]:
    """Score, classify, and rank every account in the watchlist."""
    ranked = []

    for company in WATCHLIST:
        print(f"Researching {company}...")

        icp = score_account(company)

        if "error" in icp:
            print(f"  Skipped: {icp['error']}")
            continue

        articles = fetch_news(company)
        signal = classify_company_signals(company, articles)

        priority = calculate_priority(
            icp_score=icp["score"],
            signal_strength=signal["strength"],
        )

        action = decide_action(
            priority=priority,
            signal_type=signal["signal_type"],
            strength=signal["strength"],
        )

        ranked.append(
            {
                "company": company,
                "icp_score": icp["score"],
                "tier": icp["tier"],
                "signal_type": signal["signal_type"],
                "signal_strength": signal["strength"],
                "signal_reason": signal["reason"],
                "headline": signal["headline"],
                "priority_score": priority,
                "action": action,
            }
        )

    return sorted(
        ranked,
        key=lambda item: item["priority_score"],
        reverse=True,
    )


def print_ranked_accounts(ranked: list[dict]) -> None:
    """Print a readable weekly action list."""
    if not ranked:
        print("No accounts could be ranked.")
        return

    print("\n" + "=" * 78)
    print("WEEKLY BD ACTION LIST")
    print("=" * 78)

    for position, account in enumerate(ranked, start=1):
        print(
            f"\n{position}. {account['company']} "
            f"| Priority: {account['priority_score']}/100 "
            f"| Action: {account['action']}"
        )
        print(
            f"   ICP: {account['icp_score']}/100 "
            f"(Tier {account['tier']}) "
            f"| Signal: {account['signal_type']} "
            f"({account['signal_strength']}/10)"
        )

        if account["headline"]:
            print(f"   Headline: {account['headline']}")

        print(f"   Why it matters: {account['signal_reason']}")


if __name__ == "__main__":
    results = rank_accounts()
    print_ranked_accounts(results)
