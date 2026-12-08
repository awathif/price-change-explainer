# Two-model evaluation plan and current evidence

- `logs/ai-runs.jsonl` contains five `procurement-summary-v1` calls for `gpt-6-luna`, all marked `validated`. These entries confirm that the response passed the application's evidence-ID validation; they do not contain case IDs, selected evidence IDs, rendered summaries, or human correctness reviews.
- There are no recorded `gpt-5.6-luna` calls, so no comparative model-performance result can be claimed.
- The source test suite has ten automated tests: six in `tests/test_analysis.py` and four in `tests/test_launcher.py`. The tests cover the bundled sample's cost reconciliation/citations, missing or injection-like remarks, grounded summary evidence selection and fallback UI, settings precedence, and setup-folder validation. These are software tests with a mocked provider, not a procurement question benchmark and not a live two-model comparison.

Because the application uses the model to select one or two eligible source-evidence IDs and assembles the displayed summary itself from imported values and remarks, the model comparison should score evidence selection separately from deterministic rendering. A passing API response alone is not proof that the selected evidence is the best evidence for the question.

## Paired test plan

### Prepare a reviewed answer key

Use the course exports and workbooks. Choose at least five real product questions before running either model; mark at least one product that was not used for implementation or prompt calibration as `holdout=yes`. Record the export/costing date. Do not use any evaluation holdout to tune prompts before scoring it.

From the repository root, create the worksheet templates:

```powershell
python submission/evidence.py init .data/evidence
```

For each case, fill `gold.csv` with a concise question and the expected reason IDs. In `source_notes`, record supplier, effective date, the expected signed component contribution, exact source file/sheet/row, and any uncertainty. Verify the SAP/current and previous BOM totals and the source remark manually before any model run.

| Case | Example question/focus | Expected manual checks |
| --- | --- | --- |
| Clear rise | Why did the selected product's BOM cost increase? | Reconcile both totals; verify an increasing component and its source remark. |
| Decrease/offset | Which component reduced cost despite the overall product movement? | Confirm a negative signed contribution and its source. |
| Multiple suppliers | Which suppliers' 2026 remarks match this component's active quotes? | Check each supplier, date and price condition independently. |
| Missing/vague/conflicting evidence | What can we verify for this component? | Record missing/disputed evidence as such; do not make a reason up. |
| Holdout product | Same question on a product not used in development. | Independently reconcile the BOM and sources; mark `holdout=yes`. |

Assign IDs such as `C01-R1` only to verified source reasons. The summary can include at most two selected remarks, so define up to two target reason IDs per case if scoring summary selection. Do not count unsubstantiated causal claims as supported.

### Run both models with identical conditions

1. Set `LLM_MODEL=gpt-6-luna`, restart the app, and run every case once. Save a separate copy of the raw call log.
2. Set `LLM_MODEL=gpt-5.6-luna`, restart, and repeat the same cases against the same exports, prompts, and expected answer key. Confirm the portal reports an AI response rather than a fallback. If the provider rejects either model, record the fallback/error; do not substitute a different model under the requested name.
3. Log one `observations.csv` row for each case/model pair. In `shown_ids`, enter the expected reason IDs actually selected and any unsupported selection using a new `U` ID; explain each `U` ID in `notes`. Mark source and total checks `pass`, `fail`, or `na`, and record mode as `ai` or `fallback`.
4. Verify the source citation and amounts independently. The worksheet scorer does not automatically understand prose or determine whether a supplier's stated reason caused a cost movement.

Score the completed worksheet:

```powershell
python submission/evidence.py evaluate .data/evidence
```

The script requires at least five cases, a holdout, and a complete set of observations for both models. It reports reasons found/missed/unsupported, citation and total failures, and fallbacks. For this application, also report evidence-selection precision/recall per case and have a reviewer read each rendered summary for unsupported causal wording.

See [the cost estimate and token measurements](cost_estimate.md).
