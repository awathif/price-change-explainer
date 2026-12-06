"""Optional, constrained supplier-reason classification."""
import json
import logging
import os
from pathlib import Path
import re
import time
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
