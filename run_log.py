import datetime
import json
import statistics
import sys
from pathlib import Path

LOG_PATH = Path(__file__).parent / "logs" / "runs.jsonl"


def log_run(event: dict) -> None:
    """Append one run record to the log file."""
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    record = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        **event,
    }

    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def read_runs() -> list[dict]:
    """Read all saved run records, skipping damaged lines."""
    if not LOG_PATH.exists():
        return []

    runs = []

    for line in LOG_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            runs.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    return runs


def summarize() -> None:
    """Print simple operating metrics from the log."""
    runs = read_runs()

    if not runs:
        print("No runs logged yet. Run 'python brief.py' first.")
        return

    completed = [r for r in runs if r.get("status") == "completed"]
    failed = [r for r in runs if r.get("status") == "failed"]
    durations = [r["duration_seconds"] for r in completed if "duration_seconds" in r]

    print("=" * 50)
    print("BD SIGNAL RADAR - OPERATING METRICS")
    print("=" * 50)
    print(f"Total runs:            {len(runs)}")
    print(f"Completed:             {len(completed)}")
    print(f"Failed:                {len(failed)}")
    print(f"Success rate:          {len(completed) / len(runs):.0%}")

    if durations:
        print(f"Average duration:      {statistics.mean(durations):.0f} seconds")
        print(f"Slowest run:           {max(durations):.0f} seconds")

    if completed:
        avg_accounts = statistics.mean(r.get("accounts_ranked", 0) for r in completed)
        total_act = sum(r.get("act_this_week", 0) for r in completed)
        print(f"Avg accounts ranked:   {avg_accounts:.1f}")
        print(f"'Act this week' total: {total_act}")

    last = runs[-1]
    print(f"\nLast run:              {last.get('timestamp', 'unknown')}")
    print(f"Last status:           {last.get('status', 'unknown')}")

    if last.get("error"):
        print(f"Last error:            {last['error'][:200]}")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "summary"

    if command == "summary":
        summarize()
    else:
        print("Usage: python run_log.py summary")
