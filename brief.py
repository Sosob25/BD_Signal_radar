import json
import time
from pathlib import Path

from config import MODEL
from llm import LLMError, ask_big_pickle
from ranker import print_ranked_accounts, rank_accounts
from run_log import log_run

OUTBOX = Path(__file__).parent / "outbox"
BRIEF_PATH = OUTBOX / "latest_brief.md"


def build_brief_prompt(ranked: list[dict]) -> str:
    """Build the prompt that asks Big Pickle for the weekly BD brief."""
    return f"""
You are the chief of staff to the VP of Business Development at an AI/software company.

Below is the output of a live account-signal agent. Each account has an ICP score,
a buying signal, a signal strength, a priority score, and a recommended action.

RANKED ACCOUNTS:

{json.dumps(ranked, indent=2)}

Write a weekly BD action brief with these sections:

1. Executive summary
Write three short sentences explaining where the BD team should focus this week.

2. Top three accounts
For each of the top three accounts include:
- Account name
- Why now, using the actual headline and signal
- Recommended BD play
- Three discovery questions
- A personalized outreach email under 100 words

3. Accounts with no action
List the accounts marked "No action" and explain in one line why they should wait.

4. Weekly focus
One sentence telling the team what to prioritize.

Rules:
- Use only the data provided above.
- Do not invent revenue, headcount, news, or buying intent.
- If a headline is missing, say that the signal is based on the account profile only.
- The emails must reference the actual signal or headline.
- Do not claim any email has been sent. These are drafts for human review.
- Keep the whole response under 900 words.
- Use clear markdown headings and bullet points.
"""


def generate_brief(ranked: list[dict]) -> str:
    """Ask Big Pickle to generate the final brief."""
    return ask_big_pickle(build_brief_prompt(ranked))


def save_brief(brief_text: str) -> Path:
    """Save the brief so it can be reviewed later."""
    OUTBOX.mkdir(parents=True, exist_ok=True)
    BRIEF_PATH.write_text(brief_text, encoding="utf-8")
    return BRIEF_PATH


def main() -> None:
    start = time.time()
    status = "completed"
    error = ""
    ranked: list[dict] = []

    try:
        print("Ranking accounts...\n")
        ranked = rank_accounts()

        if not ranked:
            raise LLMError("No accounts could be ranked.")

        print_ranked_accounts(ranked)
        print("\nGenerating the weekly brief with Big Pickle...\n")

        brief = generate_brief(ranked)
        path = save_brief(brief)

        print("=" * 78)
        print("WEEKLY BD BRIEF")
        print("=" * 78)
        print(brief)
        print(f"\nSaved to: {path}")

    except LLMError as exc:
        status = "failed"
        error = str(exc)
        print(f"Could not generate the brief:\n{error}")

    finally:
        log_run(
            {
                "event": "weekly_brief",
                "status": status,
                "model": MODEL,
                "accounts_ranked": len(ranked),
                "act_this_week": sum(
                    1 for item in ranked if item["action"] == "Act this week"
                ),
                "monitor": sum(1 for item in ranked if item["action"] == "Monitor"),
                "no_action": sum(1 for item in ranked if item["action"] == "No action"),
                "duration_seconds": round(time.time() - start, 1),
                "error": error,
            }
        )


if __name__ == "__main__":
    main()
