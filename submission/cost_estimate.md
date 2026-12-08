# AI cost estimate

## What the call log shows

The committed [AI call log](../logs/ai-runs.jsonl) contains five `procurement-summary-v1` calls using `gpt-6-luna`, all with `status: validated`. These are measured API token usages, not five independently identified test questions: the log has no case IDs or product names. The five entries were recorded on 2026-12-07 UTC.

| Model | Prompt | Calls | Total input tokens | Mean input tokens/call | Total output tokens | Mean output tokens/call |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `gpt-6-luna` | `procurement-summary-v1` | 5 | 21,684 | 4,336.8 | 772 | 154.4 |

The averages above are arithmetic means from the five logged summary calls only. The log also contains five earlier `reason-themes-v1` classification calls; those are not included in the summary averages because they are a different prompt/workflow. All ten log entries name `gpt-6-luna`.

## Monetary estimate

The following estimate uses the supplied rates, interpreted as USD per million tokens. 

| Model | Measured mean input/output tokens | Input rate (USD/M tokens) | Output rate (USD/M tokens) | Rate source/date | Mean USD/call | Calls/month | Estimated USD/month |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| `gpt-6-luna` | 4,336.8 / 154.4 | 0.10 | 0.50 | User-provided / 2026-12-08 | 0.00051088 | Pending | Pending |

At these rates, the five logged summary calls cost an estimated **USD 0.00255440 total** (USD 0.00051088 per call on average). This estimate excludes the five `reason-themes-v1` classification calls.

## Reproducible measurement

1. Record each summary call in `calls.csv` with the raw-log filename and one-based inclusive line range. Use distinct `case` values after defining the question set; the existing log cannot identify which product/question produced each call.
2. Record the input/output rates and expected monthly call count in `rates.csv`.
3. From the repository root, initialize the worksheet if needed and run:

   ```powershell
   python submission/evidence.py init .data/evidence
   python submission/evidence.py cost .data/evidence --sanitized-log logs/evaluation-usage.jsonl
   ```

The cost command prints per-case measured tokens and, once the monthly volume is entered, the monthly estimate. Keep private raw worksheets outside Git; review any sanitized log before submission.
