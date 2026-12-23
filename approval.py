import datetime
import hashlib
import json
from pathlib import Path

OUTBOX = Path(__file__).parent / "outbox"
BRIEF_PATH = OUTBOX / "latest_brief.md"
APPROVAL_PATH = OUTBOX / "approval.json"


def brief_hash(text: str) -> str:
    """Create a fingerprint of the exact brief content."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_brief() -> str | None:
    """Load the latest generated brief."""
    if not BRIEF_PATH.exists():
        return None
    return BRIEF_PATH.read_text(encoding="utf-8")


def save_approval(record: dict) -> None:
    """Save the approval or rejection record."""
    OUTBOX.mkdir(parents=True, exist_ok=True)
    APPROVAL_PATH.write_text(
        json.dumps(record, indent=2),
        encoding="utf-8",
    )


def show_status() -> None:
    """Show the current approval status."""
    if not APPROVAL_PATH.exists():
        print("Status: No approval record found.")
        return

    record = json.loads(APPROVAL_PATH.read_text(encoding="utf-8"))

    print(f"Status: {record.get('status', 'unknown')}")
    print(f"Reviewer: {record.get('reviewer', 'unknown')}")
    print(f"Reviewed at: {record.get('reviewed_at', 'unknown')}")
    print(f"Brief fingerprint: {record.get('brief_sha256', 'unknown')}")

    if record.get("reason"):
        print(f"Reason: {record['reason']}")


def review_brief() -> None:
    """Display the brief and record a human decision."""
    brief = load_brief()

    if brief is None:
        print("No brief found. Run 'python brief.py' first.")
        return

    print("=" * 78)
    print("HUMAN REVIEW REQUIRED")
    print("=" * 78)
    print(brief)
    print("=" * 78)

    decision = input(
        "\nType APPROVE to approve this brief, or REJECT to reject it: "
    ).strip().lower()

    if decision not in {"approve", "reject"}:
        print("Invalid choice. Nothing was recorded.")
        return

    reviewer = input("Enter your name: ").strip()

    if not reviewer:
        print("A reviewer name is required. Nothing was recorded.")
        return

    record = {
        "status": "approved" if decision == "approve" else "rejected",
        "reviewer": reviewer,
        "reviewed_at": datetime.datetime.now(
            datetime.timezone.utc
        ).isoformat(),
        "brief_sha256": brief_hash(brief),
    }

    if decision == "reject":
        reason = input("Why are you rejecting this brief? ").strip()
        record["reason"] = reason or "No reason provided."

    save_approval(record)

    print(f"\nBrief {record['status']} by {reviewer}.")
    print("No email has been sent. This record only confirms the review decision.")


if __name__ == "__main__":
    import sys

    command = sys.argv[1] if len(sys.argv) > 1 else "review"

    if command == "review":
        review_brief()
    elif command == "status":
        show_status()
    else:
        print("Usage:")
        print("  python approval.py review")
        print("  python approval.py status")
