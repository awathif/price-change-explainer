"""Compare recorded MYR contributions and match supplier remarks to SAP conditions."""
from collections import defaultdict
from decimal import Decimal
import re


def offers_at(data, item, when):
    return [row for row in data["conditions"].get(item, []) if row["date"] <= when <= row["until"]]


def matches_quote(remark, condition):
    return (remark["price"] is not None and remark["currency"] == condition["currency"] and
            (remark["per"] in {None, condition["per"]}) and
            abs(Decimal(remark["price"]) - Decimal(condition["price"])) <= Decimal(".005"))


def remarks_for(data, item, when, old_offers):
    rows = []
    year = when[:4]
    offers = offers_at(data, item, when)
    for offer in offers:
        supplier = offer["supplier"]
        candidates = [row for row in data["remarks"].get(item, [])
                      if row["supplier"] == supplier and row["date"] == offer["date"]]
        matched = [row for row in candidates if matches_quote(row, offer)]
        key = {"supplier": data["vendors"][supplier], "date": offer["date"], "currency": offer["currency"],
               "per": offer["per"], "sapPrice": offer["price"]}
        previous = [row for row in old_offers if row["supplier"] == supplier]
        if len(previous) == 1 and previous[0]["currency"] == offer["currency"]:
            old = previous[0]
            current = Decimal(matched[0]["price"]) if matched else Decimal(offer["price"])
            key["priorPrice"] = old["price"]
            key["priorPer"] = old["per"]
            delta = current / offer["per"] - Decimal(old["price"]) / old["per"]
            # The report rounds quotes to two decimals. Small differences within this interval are uncertain.
            tolerance = Decimal(0) if matched else Decimal(".005") / offer["per"]
            key["movement"] = "Up" if delta > tolerance else "Down" if delta < -tolerance else "No confirmed change"
        if not offer["date"].startswith(year):
            rows.append({**key, "flag": f"No {year} reason recorded for the active SAP quote."})
        elif not matched:
            rows.append({**key, "flag": "Conflicting quote details" if candidates else "No reason recorded",
                         "candidates": [row["source"] for row in candidates]})
        else:
            quotes = {(Decimal(row["price"]), row["reason"]) for row in matched}
            conflict = len(quotes) > 1 or len(matched) != len(candidates)
            for row in matched:
                rows.append({**key, **row, "per": offer["per"], "supplier": data["vendors"][supplier],
                             "flag": "Conflicting workbook entries" if conflict else ""})
    if not offers:
        rows.append({"supplier": "", "flag": "No active SAP supplier quote; change unexplained."})
    return rows


def group(lines):
    groups = defaultdict(list)
    for line in lines:
        groups[line["item"]].append(line)
    return groups


def unit_cost(lines, total, quantity):
    if not quantity:
        return None
    if all("unit" in line for line in lines):
        return sum((Decimal(line["unit"]) * Decimal(line["qty"]) for line in lines), Decimal(0)) / quantity
    return total / quantity


def report(data, product):
    current = data["products"][product]
    previous = data["old"].get(product)
    now_by_item = group(current["lines"])
    old_by_item = group(previous["lines"]) if previous else {}
    rows = []
    for item in sorted(now_by_item.keys() | old_by_item.keys()):
        now, old = now_by_item.get(item, []), old_by_item.get(item, [])
        new_value = sum((Decimal(row["value"]) for row in now), Decimal(0))
        old_value = sum((Decimal(row["value"]) for row in old), Decimal(0))
        delta = new_value - old_value if previous else None
        new_qty = sum((Decimal(row["qty"]) for row in now), Decimal(0))
        old_qty = sum((Decimal(row["qty"]) for row in old), Decimal(0))
        new_unit, old_unit = unit_cost(now, new_value, new_qty), unit_cost(old, old_value, old_qty)
        unit_delta = new_unit - old_unit if new_unit is not None and old_unit is not None else None
        old_offers = old[0]["offers"] if old else []
        flags = []
        if previous:
            if not old:
                flags.append("Added to the BOM")
            elif not now:
                flags.append("Removed from the BOM")
            elif old_qty != new_qty:
                flags.append("BOM quantity also changed")
        if (delta or unit_delta) and now:
            # Supplier explanations apply to quote movement, while the BOM delta also includes FX and usage.
            reasons = remarks_for(data, item, data["date"], old_offers)
            if any(reason.get("movement") == "No confirmed change" for reason in reasons):
                flags.append("Some supplier prices held steady or moved less than the report precision")
        else:
            reasons = []
        future = [row for row in data["remarks"].get(item, []) if row["date"].startswith(str(int(data["date"][:4]) + 1))]
        rows.append({"item": item, "name": data["items"].get(item, item), "old": str(old_value) if previous else None,
                     "current": str(new_value), "delta": str(delta) if delta is not None else None, "flags": flags,
                     "unitDelta": format(unit_delta, "+.5f") if unit_delta is not None and unit_delta else None,
                     "oldSources": [row["source"] for row in old], "currentSources": [row["source"] for row in now],
                     "reasons": reasons, "future": future})
    rows.sort(key=lambda row: abs(Decimal(row["delta"] or 0)), reverse=True)
    delta = Decimal(current["total"]) - Decimal(previous["total"]) if previous else None
    return {"product": product, "name": current["name"], "date": data["date"], "sap": current["total"],
            "old": previous["total"] if previous else None, "delta": str(delta) if delta is not None else None,
            "rows": rows, "warnings": data["warnings"], "blocked": current.get("blocked", False)}
