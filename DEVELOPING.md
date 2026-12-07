# Development guide

## Clone and run

Use Windows PowerShell with Git and Python 3.12. Run the commands from the repository root after cloning.

```powershell
git clone https://github.com/awathif/price-change-explainer.git
Set-Location price-change-explainer
Copy-Item .env.example .env
python -m venv .venv
$Python = ".\.venv\Scripts\python.exe"
& $Python -m pip install -r src/requirements.txt
& $Python -m unittest discover -s tests -v
& $Python src/app.py
```

Open `http://127.0.0.1:8091` and select **Rice Cooker 1.8L**. The default input is `sample_data/`. Tests use the sample and a stand-in provider.

For the course data, start SAP and point to the existing folders. Replace the example paths with your local paths.

```powershell
& $Python src/app.py --exports "C:/Capstone/legacy system/exports" --company "C:/Capstone/legacy system/company_files"
```

Restart the app after regenerating the SAP reports to load the latest snapshot. Use `--port 8093` to choose a different port. The importer can also run separately as `python src/legacy.py EXPORTS_FOLDER COMPANY_FOLDER` and writes the snapshot to stdout. Keep full-dataset output private.

For live AI, edit the repository-root `.env`, set `LLM_API_KEY` and set `LLM_MODEL` to an available Chat Completions model, for example `gpt-6-luna`. Restart the app and click **Generate AI summary**. Existing process settings override `.env`. An explicit empty `LLM_MODEL` must be replaced before making a live call. Use `AI_LOG_PATH=.data/ai-runs.jsonl` to keep new logs in a private local folder.

## Build and verify the installer

Install Inno Setup 6 on a Windows build machine. With the project dependencies installed, activate the virtual environment or select its Python on PATH, then run:

```powershell
. .\.venv\Scripts\Activate.ps1
python -m pip install pyinstaller
powershell -ExecutionPolicy Bypass -File installer/build.ps1 -Version 0.1.0
```

The executable is built under `dist/`. The tag-triggered [release workflow](.github/workflows/release.yml) builds and attaches the installer to a GitHub Release. Verify that exact download on a Windows 10 or 11 machine without Python, Node.js or Docker. Check the launcher, wrong and valid keys, sample data, browser startup, settings persistence and uninstall prompt.

| To change | Files |
| --- | --- |
| SAP and workbook parsing | `src/legacy.py` |
| Matching and component deltas | `src/analysis_engine.py` |
| Evidence selection, rendering and logs | `src/ai.py`, `prompts/procurement-summary-v1.txt` |
| Browser and route | `src/app.py`, `src/templates/index.html`, `src/static/site.css` |
| Installer | `installer/launcher.py`, `installer/build.ps1`, `installer/setup.iss` |

## Change and publish

Work on a branch and review changes in a pull request. Before pushing, run `git ls-files | Select-String '(^|/)\.env$'` and `git grep -nI -E 'sk-[A-Za-z0-9_-]{20,}'`. Both should return no matches. Review screenshots and logs, and keep credentials, the full course exports, SQLite files and build artefacts outside Git.

Run `python submission/evidence.py init .data/evidence` from the repository root to create local cost and evaluation worksheets. [Cost workflow](submission/cost_estimate.md) · [Evaluation workflow](submission/evaluation.md)
