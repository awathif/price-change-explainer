# Scenario 1 architecture

![SAP and Excel inputs flow into a local Python comparison and a cited procurement summary](docs/architecture.png)

## Read-only inputs

| File | Used for |
| --- | --- |
| `SAP_EXPORT_BOM.csv` and `SAP_EXPORT_COSTED_BOM.csv` | BOM structure, quantities, costing date, unit costs, line values and the SAP subtotal |
| `SAP_EXPORT_PRICE_CONDITIONS.csv` | Supplier/item links, conditions, quote currency, units and validity dates |
| `SE16_MARA.txt`, `SE16_LFA1.txt`, `SE16_TCURR.txt` | Material and supplier identities and dates for MYR exchange rates |
| `Old Product Bom/OldBOM_*.xlsx` | Prior-year BOM lines, prices, quantities and supplier evidence |
| `price_lists/PriceList_*.xlsx` | Supplier quote history and original remarks with their workbook, sheet and row |

The integration reads folders alongside SAP. It never connects to the legacy database.

## From files to an answer

| Step | Code | Data and checks |
| --- | --- | --- |
| 1. Import | `src/legacy.py` | Reads exports and Excel at startup. Normalizes identifiers, dates, amounts and supplier aliases. Reads cached spreadsheet values, applies file limits and flags conflicting data. |
| 2. Compare | `src/analysis_engine.py` | Uses Decimal arithmetic on the recorded BOM values. Groups repeated component lines, computes signed MYR contributions, and notes quantity changes or missing prior-year data. |
| 3. Match supplier evidence | `src/analysis_engine.py` | Checks supplier, item, date, currency, unit basis and displayed quote precision. Keeps future quotes separate and cites original source rows. |
| 4. Select and render | `src/ai.py`, `prompts/procurement-summary-v1.txt` | Sends selected product totals, component changes and eligible 2026 supplier evidence with email and long-number masking. The model selects one or two existing evidence IDs. Python validates those IDs and renders the selected original remarks and figures. If the provider fails, Python selects and renders evidence locally. |
| 5. Display | `src/app.py`, `src/templates/index.html` | GET displays the comparison and source themes. POST requests the summary. The escaped HTML includes the reason and traceable citation. |

Supplier remarks are untrusted input. The AI receives no execution tools. Known instruction-like remarks are excluded from the summary candidate set, and the model response is validated against that set. Cost arithmetic and summary wording come from application code. A quoted reason represents the supplier’s explanation, while sourcing, usage and FX may also affect the BOM.

## Deployment layouts

| Layout | Runtime | Settings and outputs |
| --- | --- | --- |
| Source | Python, Flask and Waitress on `127.0.0.1:8091` by default | Repository-root `.env` with process environment taking precedence. The active snapshot is in memory. The default local run log is `logs/ai-runs.jsonl`. |
| Windows installer | Bundled Python and a desktop launcher that starts Waitress and opens a loopback address | Settings in `%APPDATA%\Price Change Explainer\settings.json`, AI log in the profile’s `logs/`, read-only input folders chosen in the setup dialog. |

The key stays in process configuration. The browser receives the assembled answer and source evidence. Logs contain call metadata, including available tokens and elapsed time. [Developer instructions](DEVELOPING.md)
