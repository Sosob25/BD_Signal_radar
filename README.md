# BD Signal Radar

An AI agent that helps a Business Development leader decide which accounts to pursue this week. It watches a list of target companies, reads recent news, scores each account on fit and on live buying signals, ranks them, and drafts a weekly brief with outreach emails. **Nothing is sent without human approval.**

## The Problem

BD teams pick accounts using static lists and gut feel. Real buying triggers, such as a funding round, a new executive, or a hiring push, are scattered across news and easy to miss. This agent turns that noise into a short, ranked, evidence-based list.

## How It Works

```text
Watchlist
   |
   v
news_fetcher.py   Pulls recent headlines for each company (Google News RSS)
   |
   v
signals.py        Big Pickle classifies each company's news into a signal
                  type (hiring, funding, leadership, product, expansion, noise)
                  and a strength from 1 to 10
   |
   v
scoring.py        Rule-based ICP fit score (0-100) and tier (A/B/C)
   |
   v
ranker.py         Priority = 40% ICP fit + 60% signal strength
                  Action = Act this week / Monitor / No action
   |
   v
brief.py          Big Pickle writes the weekly brief and email drafts
   |
   v
approval.py       A human reviews and approves or rejects before any outreach
   |
   v
run_log.py        Every run is logged with status, duration, and counts
```

### Design Decisions

- **Fit and timing are separate.** A great-fit company with no live signal should not be chased this week. A weak-fit company with a strong signal needs a second look. Weighting signal strength at 60% reflects that timing drives BD outcomes.
- **Rules where rules work, model where judgment is needed.** ICP scoring is deterministic and explainable. The model is used only to classify unstructured news and to write the brief.
- **The agent never sends anything.** Drafts are saved for review. Approval is recorded with a fingerprint of the brief, so an edited brief can't be approved by mistake.
- **Failures degrade safely.** If the model or the news source fails, the account is treated as "noise" instead of crashing the run or inventing a signal.
- **The model is swappable.** All model calls go through one function in `llm.py`.

## Results

Measured on a labeled set of 15 headlines covering five signal types and noise (`evals/golden_set.json`).

| Metric | Result |
|---|---|
| Exact-category accuracy | 12/12 scored (100%); 3 model errors not scored |
| Signal vs noise accuracy | 12/12 scored (100%) |
| Noise false-positive rate | 0/4 scored (0%) |
| Missed real signals | 0/8 scored (0%) |

*Note: results above are from the last successful evaluation run (`evals/results.json` logs a 15-example run with 3 model errors). When the `opencode` CLI is unavailable, classification calls fail safely and are counted as model errors (not scored).*

Operating metrics from `logs/runs.jsonl`:

| Metric | Result |
|---|---|
| Runs logged | 6 |
| Success rate | 83% (5/6 completed) |
| Average brief duration | 128 seconds (2 completed brief runs) |

Automated tests: 26 passing (`python -m pytest -v tests/test_core.py`).

## Limitations

- **Small evaluation set.** 15 examples show direction, not statistical confidence. The next step is 100 or more real headlines.
- **Headline-only signals.** The agent reads titles, not full articles, so context can be missed.
- **Keyword matching in ICP scoring.** The scoring rules check for keywords inside text, so short keywords like "ai" can match inside unrelated words (for example, "retail"). Whole-word matching would fix this.
- **Static company profiles.** Employee counts and company profiles are hand-entered in `config.py`, not pulled from a live data source.
- **One news source.** Google News RSS can miss coverage or return stale items.
- **Model/CLI variability.** In this environment, `opencode` was not on PATH, so live model calls failed with "The 'opencode' command was not found..." and were handled as safe `noise` fallbacks. A prior logged run also shows a model-unavailable error for `wrong/model`. Real classification quality depends on OpenCode CLI availability and the selected model.

## Setup

Requirements: Windows, Python 3.13, and the [OpenCode CLI](https://opencode.ai) with access to the Big Pickle model.

```powershell
git clone <your-repository-url>
cd BD_Signal_radar
pip install pytest
$env:OPENCODE_BIN = "C:\path\to\opencode.exe"
$env:PYTHONUTF8 = "1"
```

## Usage

```powershell
python llm.py              # test the model connection
python brief.py            # rank accounts and generate the weekly brief
python approval.py review  # review the brief
python approval.py status  # check approval state
python run_log.py summary  # operating metrics
python evals\run_eval.py   # measure classification accuracy
python -m pytest -v        # run the automated tests
```

The brief is saved to `outbox/latest_brief.md`. Outputs and logs are excluded from Git.

## Project Structure

| File | Purpose |
|---|---|
| `config.py` | Watchlist, company profiles, and settings |
| `llm.py` | Big Pickle connection through the OpenCode CLI |
| `news_fetcher.py` | Fetches and de-duplicates recent headlines |
| `signals.py` | Classifies news into buying signals |
| `scoring.py` | Rule-based ICP fit scoring |
| `ranker.py` | Combines fit and signal into priority and action |
| `brief.py` | Generates the weekly brief |
| `approval.py` | Human approval gate |
| `run_log.py` | Run logging and metrics |
| `evals/` | Labeled test set and evaluation script |
| `tests/` | Automated tests with the model and network mocked |

## Next Steps

- Expand the evaluation set to 100 or more real headlines.
- Replace substring keyword matching with whole-word matching.
- Add a live company-data source for firmographics.
- Add a second news source and de-duplicate across sources.
- Schedule the weekly run.
