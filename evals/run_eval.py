import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import MODEL, SIGNAL_TYPES
from run_log import log_run
from signals import classify_company_signals

GOLDEN_SET = Path(__file__).parent / "golden_set.json"
RESULTS_PATH = Path(__file__).parent / "results.json"


def main() -> None:
    examples = json.loads(GOLDEN_SET.read_text(encoding="utf-8"))

    if len(sys.argv) > 1:
        examples = examples[: int(sys.argv[1])]

    start = time.time()
    results = []

    print(f"Evaluating {len(examples)} headlines with {MODEL}...\n")

    for example in examples:
        articles = [
            {"title": example["headline"], "published": "Fri, 18 Dec 2026"}
        ]

        output = classify_company_signals(example["company"], articles)
        predicted = output["signal_type"]
        errored = output["reason"].startswith("Classification failed")

        if errored:
            label = "ERROR"
        elif predicted == example["expected"]:
            label = "PASS "
        else:
            label = "FAIL "

        print(
            f"{label} | expected={example['expected']:<10} "
            f"predicted={predicted:<10} strength={output['strength']}"
        )

        results.append(
            {
                "company": example["company"],
                "headline": example["headline"],
                "expected": example["expected"],
                "predicted": predicted,
                "strength": output["strength"],
                "errored": errored,
                "correct": (not errored) and predicted == example["expected"],
            }
        )

    scored = [r for r in results if not r["errored"]]
    errors = len(results) - len(scored)
    correct = sum(1 for r in scored if r["correct"])

    noise = [r for r in scored if r["expected"] == "noise"]
    actionable = [r for r in scored if r["expected"] != "noise"]

    false_positives = [r for r in noise if r["predicted"] != "noise"]
    missed_signals = [r for r in actionable if r["predicted"] == "noise"]
    binary_correct = len(scored) - len(false_positives) - len(missed_signals)

    print("\n" + "=" * 56)
    print("EVALUATION RESULTS")
    print("=" * 56)
    print(f"Examples run:                 {len(results)}")
    print(f"Model errors (not scored):    {errors}")

    if scored:
        print(f"Exact-category accuracy:      {correct}/{len(scored)} "
              f"({correct / len(scored):.0%})")
        print(f"Signal vs noise accuracy:     {binary_correct}/{len(scored)} "
              f"({binary_correct / len(scored):.0%})")

    if noise:
        print(f"Noise false-positive rate:    {len(false_positives)}/{len(noise)} "
              f"({len(false_positives) / len(noise):.0%})")

    if actionable:
        print(f"Missed real signals:          {len(missed_signals)}/{len(actionable)} "
              f"({len(missed_signals) / len(actionable):.0%})")

    print("\nBy category:")
    for category in SIGNAL_TYPES:
        group = [r for r in scored if r["expected"] == category]
        if group:
            hits = sum(1 for r in group if r["correct"])
            print(f"  {category:<11} {hits}/{len(group)}")

    duration = round(time.time() - start, 1)
    print(f"\nDuration: {duration} seconds")

    summary = {
        "model": MODEL,
        "examples_run": len(results),
        "model_errors": errors,
        "exact_accuracy": round(correct / len(scored), 3) if scored else None,
        "binary_accuracy": round(binary_correct / len(scored), 3) if scored else None,
        "noise_false_positive_rate": (
            round(len(false_positives) / len(noise), 3) if noise else None
        ),
        "missed_signal_rate": (
            round(len(missed_signals) / len(actionable), 3) if actionable else None
        ),
        "duration_seconds": duration,
    }

    RESULTS_PATH.write_text(
        json.dumps({"summary": summary, "results": results}, indent=2),
        encoding="utf-8",
    )

    log_run({"event": "evaluation", "status": "completed", **summary})
    print(f"Saved to: {RESULTS_PATH}")


if __name__ == "__main__":
    main()
