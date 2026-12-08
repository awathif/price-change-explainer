# Price Change Explainer

Procurement staff at Randicor Epic Sdn Bhd can compare this year’s SAP bill of materials (BOM) cost with last year’s workbook and trace what suppliers said about the changes.

**Author** awathif

## Which scenario fits you?

This is Scenario 1: the company does not change how it works. Suppliers keep emailing prices and the item manager keeps the Excel price lists, and this tool finds the reasons behind a price change. If your company is ready to adopt a new supplier price submission system, go to [Price change explainer extended](https://github.com/awathif/price-change-explainer-extended) (Scenario 2).

## Problem

Randicor Epic Sdn Bhd builds finished products from 15 to 20 purchased items each. A few items come from one fixed supplier. Most come from several suppliers, both local (quoting in MYR) and overseas (quoting in different currencies).

Suppliers email their new price lists near the end of the year for the next year, and sometimes mid-year when something big happens. The item manager keeps one master price list in Excel for each item, with every supplier's price history, and jots down the reason each supplier gives for a price going up or down.

When a product's price increases, distributors and customers ask why. Whenever a supplier updates a price, the item manager has to update the item's latest price in the master price list, with the reason the supplier gave. Last year's BOM cost survives only in the Old Product Bom sheets. Today, to answer the question, procurement has to:

    1. download a copy of the new BOM from SAP
    2. compare it with last year's BOM in the Old Product Bom folder
    3. find which items changed price, up or down
    4. open the price list of each of those items and read this year's (2026) supplier remarks to justify the new price
It is slow.

## What it does

- Reads the legacy SAP exports, the prior-year **Old Product Bom** workbooks, and the suppliers’ Excel price lists.
- Shows the signed MYR contribution of each component and its unit-cost movement. Lists 2027 supplier quotes as a preview.
- Links 2026 remarks to the active SAP supplier quotes and shows the original workbook, sheet and row. Flags gaps and conflicting records.
- Generates a short answer from calculated figures and verified remarks. The optional AI call selects evidence IDs, and the server assembles the answer. The comparison and source-based summary work without a key when run from source.

## Install and use on Windows

1. Download the Windows setup executable from [Releases](https://github.com/awathif/price-change-explainer/releases). Run it and follow the wizard. For your own verified unsigned build, Windows SmartScreen may require **More info → Run anyway**.
2. Open the new shortcut. In **First-run setup**, enter your own OpenAI API key. Browse to the SAP exports and company workbook folders, or click **Use sample data**.
3. Click **Test key**. After verification, click **Save and start**. Keep the launcher open while using the browser.

    ![First run popup](docs/popup.png)

| If this happens | Try this |
| --- | --- |
| The page does not open | Keep the launcher open. Open the address it displays. |
| The key is rejected | Check the key, model, network and provider account billing in **Settings**. |
| The usual port is busy | Use the alternate loopback address shown by the launcher. |
| A folder is rejected | Select the directory with the SAP reports and the company directory containing the workbook subfolders, or try the sample. |

## Demo video

https://github.com/user-attachments/assets/55f2bbbd-3b47-4799-a4e2-c7bf95924977

## Architecture

![Scenario 1 data flow from SAP exports and Excel to verified procurement evidence](docs/architecture.png)

[Architecture and data flow](ARCHITECTURE.md)

## Run from source and verify

Use Python 3.12 on Windows. Follow [DEVELOPING.md](DEVELOPING.md) to install the dependencies, run the tests and open the app at `http://127.0.0.1:8091`. Use the bundled sample or point the app at the course’s two data folders.

The earlier local prototype tests used course workbooks with reconstructed export fixtures and a stand-in AI provider. Record results from live exports and the two-model evaluation separately. [Evaluation instructions](submission/evaluation.md)

## Example

The fictional sample contains **Rice Cooker 1.8L (200001)**, **Electric Kettle 1.7L (200003)** and **Blender 1.5L (200005)**. Ask **Why did the 1.8L rice cooker’s BOM cost rise?** The example rises from **MYR 58.0214** to **MYR 61.6005**, an increase of **MYR 3.5791**. Open the supplier evidence under a changed component, then click **Generate AI summary** to see the condensed explanation.

## Time saved

| Step | Manual estimate | Measured with application |
| --- | ---: | --- |
| Locate and open the current and previous BOMs | 3 min | 1.5 min |
| Compare and rank component changes | 7 min | 2 min |
| Locate and verify supplier reasons | 12 min | 2 min |
| Write the explanation | 3 min | 1.5 min |
| **Total** | **25 min** | **7 min** |

Time saved: 18 minutes (72 %)

## Cost estimate

The current log records five validated `gpt-6-luna` procurement-summary calls averaging **4,336.8 input tokens** and **154.4 output tokens** per call. See the [measured usage and cost calculation plan](submission/cost_estimate.md).

## Evaluation

Automated software tests pass, but a human-reviewed paired evaluation of `gpt-6-luna` and `gpt-5.6-luna` has not been run. The current log does not identify product questions or reviewed answers. See the [five-case paired evaluation plan and current results status](submission/evaluation.md).

## Security

- **API key:** The launcher masks the key while you type and saves settings, including the key, in `%APPDATA%\Price Change Explainer\settings.json`. The file is stored locally but is not encrypted; protect access to your Windows account and do not commit `.env` or settings files. The key is sent to OpenAI over HTTPS for key testing and AI requests.
- **Data handling:** The app reads only the SAP exports and company workbooks you select; it does not connect to the legacy database or write to those source files. When you request an AI summary, the product totals, component changes, and eligible supplier remarks are sent to OpenAI. Email addresses and phone numbers in remarks are redacted, but supplier names and source references may still be included. AI-call logs record metadata and token usage, not the key or supplier remarks.
- **Prompt injection and unsupported claims:** Supplier remarks are treated as untrusted text. The application filters some suspicious remarks, instructs the model not to follow remark instructions, and accepts only evidence IDs provided to the model. It validates those IDs, then builds the displayed summary from the imported figures and source records rather than model-written explanations. These checks reduce risk but cannot guarantee that external AI services or all input data are safe.
- **Local access:** The web app listens on `127.0.0.1` and is intended for local use. Scenario 1 does not provide user authentication, so anyone with access to the computer may be able to access local files or settings.

## Assumptions and limits

The comparison uses the costing date in the SAP export and the prior-year workbook for that product. Supplier remarks explain quoted prices. Quantities, sourcing and exchange rates can also affect a BOM. A workbook/SAP mismatch, missing prior BOM or vague remark needs manual review before the explanation is shared. Spreadsheet data is read without executing formulas. The source comparison remains available if the provider is unavailable.

## Improvement plan

First, I would agree on a required reason field and a small set of reason categories with the item managers. I would try it with one product family for one pricing cycle, with an item manager checking incomplete quotes. A shared template is a small process change and should improve the evidence before investing in broader matching rules. I would then measure the remaining mismatches and decide whether a maintained supplier-alias list is worth the upkeep.

## AI assistance

Codex and Copilot assisted with implementation, tests and documentation. 

# License

[MIT license](LICENSE)
