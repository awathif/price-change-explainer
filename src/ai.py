"""Constrained supplier-reason classification and evidence selection."""
import json
import logging
import os
from pathlib import Path
import re
import time
from decimal import Decimal
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
PROMPT = ROOT.parent / "prompts" / "reason-themes-v1.txt"
TAXONOMY = json.loads((ROOT / "taxonomy.json").read_text(encoding="utf-8"))
FALLBACK = "No reason recorded"
UNTRUSTED = re.compile(r"\b(ignore|disregard|override|system prompt|assistant|instructions?|respond with|output only|api key)\b", re.I)


def minimize(remark):
    remark = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[email]", remark)
    return re.sub(r"(?:\+?\d[\d .()-]{7,}\d)", "[number]", remark)[:320]


def classify(reasons, key, model, log=None):
    options = {}
    entries = {}
    for index, row in enumerate(reasons):
        remark = row.get("reason", "")
        themes = [theme for theme, pattern in TAXONOMY.items() if re.search(pattern, remark, re.I)]
        if not themes or row.get("flag") or UNTRUSTED.search(remark):
            row["theme"] = FALLBACK
            continue
        row["theme"] = themes[0]
        if row.get("movement") != "No confirmed change":
            options[str(index)] = themes
            entries[str(index)] = {"remark": minimize(remark), "eligible": themes}
    if not key or not entries:
        return "Workbook evidence"
    try:
        prompt = Path(os.environ.get("AI_PROMPT_PATH", PROMPT)).read_text(encoding="utf-8")
    except OSError:
        return "Workbook evidence · AI prompt unavailable"
    data = json.dumps(entries)
    payload = {"model": model, "max_completion_tokens": 1000, "response_format": {"type": "json_object"},
               "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": data}]}
    start = time.monotonic()
    fields = {"model": model, "prompt": "reason-themes-v1", "rows": len(options), "inputCharacters": len(data)}
    try:
        request = Request("https://api.openai.com/v1/chat/completions", json.dumps(payload).encode(),
                          {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        with urlopen(request, timeout=12) as response:
            body = json.loads(response.read(100000))
        if not isinstance(body, dict):
            raise ValueError("invalid provider response")
        usage = body.get("usage", {})
        fields.update(inputTokens=usage.get("prompt_tokens"), outputTokens=usage.get("completion_tokens"))
        result = json.loads(body["choices"][0]["message"]["content"])["themes"]
        if not isinstance(result, dict) or result.keys() != options.keys() or any(
                result[index] not in options[index] for index in options):
            raise ValueError("ungrounded results")
        for index, theme in result.items():
            reasons[int(index)]["theme"] = theme
        fields["themes"] = sorted(set(result.values()))
        fields["status"] = "validated"
        return "AI-classified themes"
    except HTTPError as error:
        fields.update(status="fallback", providerStatus=error.code)
        signal = os.environ.get("AI_SETTINGS_SIGNAL")
        if signal and error.code in {401, 402, 403}:
            try:
                Path(signal).touch()
            except OSError:
                pass
        return "Workbook evidence · AI key or service unavailable"
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        fields["status"] = "fallback"
        return "Workbook evidence · AI unavailable"
    finally:
        fields["elapsedMs"] = round((time.monotonic() - start) * 1000)
        if log:
            try:
                log.parent.mkdir(parents=True, exist_ok=True)
                with log.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **fields}) + "\n")
            except OSError:
                logging.warning("AI call metadata could not be written.")


def _summary_evidence(result):
    evidence = {}
    year = result["date"][:4]
    for row in result["rows"]:
        for reason in row["reasons"]:
            if (reason.get("date", "").startswith(year) and reason.get("reason") and
                    reason.get("movement") in {"Up", "Down"} and not reason.get("flag") and
                    not UNTRUSTED.search(reason["reason"])):
                identifier = f"e{len(evidence)}"
                evidence[identifier] = {
                    "component": row["name"],
                    "contributionMYR": row["delta"],
                    "supplier": reason.get("supplier", ""),
                    "date": reason["date"],
                    "remark": reason["reason"],
                    "source": reason.get("source", {}),
                }
    return evidence


def _fallback_evidence(result, evidence):
    by_component = {}
    for identifier, item in evidence.items():
        by_component.setdefault(item["component"], []).append(identifier)
    chosen = []
    for row in result["rows"]:
        if row["name"] in by_component:
            chosen.append(by_component[row["name"]][0])
        if len(chosen) == 2:
            break
    return chosen


def _format_myr(value):
    amount = Decimal(value)
    return f"{amount:f}"


def _signed_myr(value):
    amount = Decimal(value)
    sign = "+" if amount > 0 else "-" if amount < 0 else ""
    return f"{sign}MYR {_format_myr(abs(amount))}"


def _render_summary(result, evidence, selected):
    name = result["name"]
    if result["old"] is None or result["delta"] is None:
        summary = (f"{name}: current SAP BOM cost is MYR {_format_myr(result['sap'])}; "
                   "the prior-year BOM is unavailable, so a year-over-year change cannot be stated.")
    else:
        change = Decimal(result["delta"])
        direction = "increased" if change > 0 else "decreased" if change < 0 else "was unchanged"
        summary = (f"{name}: BOM cost {direction} from MYR {_format_myr(result['old'])} "
                   f"to MYR {_format_myr(result['sap'])} (change {_signed_myr(change)}).")
        movements = [row for row in result["rows"] if row["delta"] is not None and Decimal(row["delta"]) != 0]
        movements = sorted(movements, key=lambda row: abs(Decimal(row["delta"])), reverse=True)[:2]
        if movements:
            details = "; ".join(
                f"{row['name']} {_signed_myr(row['delta'])}"
                for row in movements
            )
            summary += f" Largest component contributions: {details}."

    for identifier in selected:
        item = evidence[identifier]
        source = item["source"]
        citation = ", ".join(filter(None, (
            source.get("file"), source.get("sheet"),
            f"row {source['row']}" if source.get("row") else None,
        )))
        summary += (f" Supplier remark for {item['component']}: {item['supplier']} "
                    f"({item['date']}) said \"{item['remark']}\"")
        if citation:
            summary += f" [{citation}]"
        summary += "."

    changed = [row for row in result["rows"] if row["delta"] is not None and Decimal(row["delta"]) != 0]
    if changed and any(
            not row["reasons"] or any(reason.get("flag") for reason in row["reasons"])
            for row in changed):
        summary += " Some changes have missing or conflicting supplier evidence; check the table."
    summary += " Supplier remarks report the suppliers' explanations; they do not prove causation."
    return summary


def summarize(result, key, model, log=None):
    evidence = _summary_evidence(result)
    selected = _fallback_evidence(result, evidence)
    if not key or not evidence:
        return ("AI unavailable; showing a source-based summary." if not key else
                "No verified 2026 supplier remarks were eligible for AI selection.",
                _render_summary(result, evidence, selected))

    context = {
        "product": result["name"],
        "costingDate": result["date"],
        "priorTotalMYR": result["old"],
        "currentSapTotalMYR": result["sap"],
        "totalChangeMYR": result["delta"],
        "componentChanges": [
            {"component": row["name"], "priorMYR": row["old"], "currentMYR": row["current"],
             "changeMYR": row["delta"]}
            for row in result["rows"]
        ],
        "eligible2026Remarks": {
            identifier: {
                **{key: value for key, value in item.items() if key != "remark"},
                "remark": minimize(item["remark"]),
            }
            for identifier, item in evidence.items()
        },
    }
    data = json.dumps(context, ensure_ascii=True)
    fields = {
        "model": model,
        "prompt": "procurement-summary-v1",
        "rows": len(evidence),
        "inputCharacters": len(data),
    }
    start = time.monotonic()
    status = "AI unavailable; showing a source-based summary."
    try:
        prompt_path = Path(os.environ.get(
            "AI_SUMMARY_PROMPT_PATH", ROOT.parent / "prompts" / "procurement-summary-v1.txt"
        ))
        prompt = prompt_path.read_text(encoding="utf-8")
        payload = {
            "model": model,
            "max_completion_tokens": 300,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": data},
            ],
        }
        request = Request(
            "https://api.openai.com/v1/chat/completions",
            json.dumps(payload).encode(),
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        with urlopen(request, timeout=12) as response:
            body = json.loads(response.read(100000))
        if not isinstance(body, dict):
            raise ValueError("invalid provider response")
        usage = body.get("usage", {})
        fields.update(inputTokens=usage.get("prompt_tokens"), outputTokens=usage.get("completion_tokens"))
        parsed = json.loads(body["choices"][0]["message"]["content"])
        if not isinstance(parsed, dict):
            raise ValueError("invalid evidence selection")
        candidates = parsed.get("evidence_ids")
        allowed = set(evidence)
        if (not isinstance(candidates, list) or not 1 <= len(candidates) <= 2 or
                any(not isinstance(value, str) or value not in allowed for value in candidates) or
                len(set(candidates)) != len(candidates)):
            raise ValueError("ungrounded evidence selection")
        selected = candidates
        fields["status"] = "validated"
        status = "AI selected verified source evidence; the summary wording and figures are assembled from the imported records."
    except HTTPError as error:
        fields.update(status="fallback", providerStatus=error.code)
        signal = os.environ.get("AI_SETTINGS_SIGNAL")
        if signal and error.code in {401, 402, 403}:
            try:
                Path(signal).touch()
            except OSError:
                pass
        status = "AI service unavailable; showing a source-based summary."
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        fields["status"] = "fallback"
        status = "AI response unavailable or invalid; showing a source-based summary."
    finally:
        fields["elapsedMs"] = round((time.monotonic() - start) * 1000)
        if log:
            try:
                log.parent.mkdir(parents=True, exist_ok=True)
                with log.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps({
                        "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **fields
                    }) + "\n")
            except OSError:
                logging.warning("AI call metadata could not be written.")
    return status, _render_summary(result, evidence, selected)
