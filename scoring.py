from config import HIGH_FIT_INDUSTRY_KEYWORDS, WATCHLIST

PRIORITY_REGIONS = ["global", "us", "india"]

AI_MATURITY_KEYWORDS = [
    "ai",
    "data",
    "engineering",
    "developer",
    "automation",
]

BUYING_READINESS_KEYWORDS = [
    "enterprise",
    "expanding",
    "growing",
    "modern",
    "upmarket",
]


def score_account(company: str, account: dict | None = None) -> dict:
    """
    Score an account against the ICP using deterministic rules.

    Returns the company, score, tier, and the reasons behind the score.
    """
    if account is None:
        account = WATCHLIST.get(company)

    if account is None:
        return {
            "error": f"Company '{company}' was not found in the watchlist.",
            "available_companies": list(WATCHLIST.keys()),
        }

    score = 0
    reasons = []

    industry = account.get("industry", "").lower()
    if any(word in industry for word in HIGH_FIT_INDUSTRY_KEYWORDS):
        score += 30
        reasons.append("Industry is a strong ICP fit.")
    else:
        reasons.append("Industry is outside the core ICP.")

    employees = int(account.get("employees", 0))
    if 200 <= employees <= 5000:
        score += 25
        reasons.append("Headcount is in the ideal range.")
    elif employees > 5000:
        score += 15
        reasons.append("Large enterprise with budget and complexity.")
    elif employees > 0:
        score += 5
        reasons.append("Company may be too small for the enterprise motion.")
    else:
        reasons.append("Headcount is unknown.")

    region = account.get("region", "").lower()
    if any(priority in region for priority in PRIORITY_REGIONS):
        score += 10
        reasons.append("Region is a priority market.")
    else:
        reasons.append("Region is outside the priority markets.")

    profile = account.get("profile", "").lower()
    if any(word in profile for word in AI_MATURITY_KEYWORDS):
        score += 20
        reasons.append("Profile shows evidence of AI, data, or engineering maturity.")
    else:
        reasons.append("No clear AI or data maturity signal in the profile.")

    readiness_hits = sum(
        1 for word in BUYING_READINESS_KEYWORDS if word in profile
    )

    if readiness_hits >= 2:
        score += 15
        reasons.append("Multiple buying-readiness signals in the profile.")
    elif readiness_hits == 1:
        score += 10
        reasons.append("One buying-readiness signal in the profile.")
    else:
        reasons.append("No clear buying-readiness signal in the profile.")

    score = max(0, min(score, 100))

    if score >= 80:
        tier = "A"
    elif score >= 55:
        tier = "B"
    else:
        tier = "C"

    return {
        "company": company,
        "industry": account.get("industry", "Unknown"),
        "employees": employees,
        "region": account.get("region", "Unknown"),
        "score": score,
        "tier": tier,
        "reasons": reasons,
    }


def score_all_accounts() -> list[dict]:
    """Score every company in the watchlist and sort by score."""
    results = [score_account(company) for company in WATCHLIST]
    return sorted(results, key=lambda item: item["score"], reverse=True)


if __name__ == "__main__":
    results = score_all_accounts()

    print("ICP scores for the watchlist:\n")

    for result in results:
        print(f"{result['company']}: {result['score']}/100 - Tier {result['tier']}")
        for reason in result["reasons"]:
            print(f"  - {reason}")
        print()
