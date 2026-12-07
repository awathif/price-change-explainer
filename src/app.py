"""Local procurement interface for Scenario 1."""
import argparse
from datetime import datetime
import os
from pathlib import Path
import re

from flask import Flask, abort, render_template, request
from waitress import serve

from ai import classify, summarize
from analysis_engine import report
from legacy import import_snapshot

ROOT = Path(__file__).resolve().parent.parent


def load_env(path):
    if path.is_file():
        for setting in path.read_text(encoding="utf-8-sig").splitlines():
            name, separator, value = setting.partition("=")
            if separator and re.fullmatch(r"[A-Z_][A-Z_0-9]*", name.strip()):
                os.environ.setdefault(name.strip(), value.strip().strip('"').strip("'"))


def create_app(exports, company):
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=4096, TRUSTED_HOSTS=["127.0.0.1", "localhost", "[::1]"])
    data = import_snapshot(exports, company)

    @app.after_request
    def headers(response):
        response.headers.update({
            "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer", "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
        })
        return response

    @app.route("/", methods=["GET", "POST"])
    def home():
        selected = request.form.get("product", "") if request.method == "POST" else request.args.get("product", "")
        if selected and selected not in data["products"]:
            abort(404, "The product was not found.")
        result = report(data, selected) if selected else None
        mode = "Workbook evidence"
        themes = {}
        ai_summary = None
        summary_status = None
        if result:
            if request.method == "POST" and request.headers.get("Sec-Fetch-Site") == "cross-site":
                abort(403)
            evidence = [reason for row in result["rows"] for reason in row["reasons"]]
            classify(evidence, None, os.getenv("LLM_MODEL", "gpt-4o-mini"))
            if request.method == "POST":
                summary_status, ai_summary = summarize(
                    result, os.environ.get("LLM_API_KEY"), os.getenv("LLM_MODEL", "gpt-4o-mini"),
                    Path(os.getenv("AI_LOG_PATH", ROOT / "logs" / "ai-runs.jsonl")),
                )
            for row in result["rows"]:
                for entry in row["reasons"]:
                    if entry.get("theme") and entry["theme"] != "No reason recorded" and entry.get("movement") != "No confirmed change":
                        themes.setdefault(entry["theme"], set()).add(row["name"])
        return render_template("index.html", products=data["products"], selected=selected, result=result,
                               mode=mode, themes=themes, imported=data["date"],
                               ai_summary=ai_summary, summary_status=summary_status)

    return app


if __name__ == "__main__":
    load_env(ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exports", default=os.getenv("LEGACY_EXPORTS", ROOT / "sample_data" / "exports"))
    parser.add_argument("--company", default=os.getenv("LEGACY_COMPANY", ROOT / "sample_data" / "company_files"))
    parser.add_argument("--port", type=int, default=int(os.getenv("PORT", "8091")))
    args = parser.parse_args()
    print(f"Procurement price explainer at http://127.0.0.1:{args.port}", flush=True)
    serve(create_app(args.exports, args.company), host="127.0.0.1", port=args.port)
