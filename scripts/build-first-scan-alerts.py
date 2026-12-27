import csv
from datetime import date
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

root = Path(__file__).resolve().parents[1]
visa_output = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if visa_output is None:
    raise SystemExit("Usage: python scripts/build-first-scan-alerts.py <VisaBrowser site directory>")


def read(name):
    with (root / "research" / "first-scan" / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


findings = read("findings.csv")
coverage = read("coverage.csv")
destinations = {row["destination_id"]: {
    "name": row["destination"],
    "scanStatus": row["scan_status"],
    "openChecks": int(row["unverified_rows_without_findings"]),
} for row in coverage}
if len(destinations) != len(coverage):
    raise ValueError("Duplicate destination in scan coverage")
ids = [row["finding_id"] for row in findings]
if len(set(ids)) != len(ids):
    raise ValueError("Duplicate finding ID")

travel = {"destinations": destinations, "notes": {}}
visa = {"destinations": destinations, "notes": {}}
visa_terms = re.compile(r"\b(?:visa|visas|evisa|e-visa|etias|k-eta|entry authori[sz]ation)\b", re.I)
# Explicit source-reviewed overrides for existing VisaBrowser preliminary checks.
# Keep Travel-Prep's underlying evidence and routing intact. A stale override
# must fail closed instead of silently attaching old evidence to changed data.
override_file = root / "research" / "first-scan" / "visa-reviewed-overrides.json"
reviewed = {}
if override_file.exists():
    payload = json.loads(override_file.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1:
        raise ValueError("Unsupported reviewed override schema")
    for review in payload["candidates"]:
        key = (review["code"], review["id"])
        if key in reviewed:
            raise ValueError(f"Duplicate reviewed override: {key}")
        reviewed[key] = review
used_overrides = set()
generic_visa_text = ("Check passport, visa or entry-permission documentation and conditions "
                     "with the cited authority; other travel requirements may also apply.")
classified = set()
for row in findings:
    did = row["destination_id"]
    if did not in destinations and did != "GLOBAL-AVIATION":
        raise ValueError(f"Unknown destination: {did}")
    url = row["official_or_government_url"]
    if urlparse(url).scheme not in ("http", "https"):
        raise ValueError(f"Invalid source URL for {row['finding_id']}")
    entry = row["category_code"] == "ENTRY_DOCUMENTS"
    local_permission = did in ("TK", "X-TDC") and not visa_terms.search(row["finding"]) and "passport" not in row["finding"].lower()
    visa_related = entry and not local_permission
    visa_related |= (not entry and row["category_code"] in ("ARRIVAL_FORMS", "HEALTH", "DEPARTURE")
                     and bool(visa_terms.search(row["finding"])))
    travel_related = not entry or local_permission or row["proposed_app"] == "both_review"
    conflict = row["evidence_status"] == "conflicting_authority_guidance"
    note = {
        "id": row["finding_id"],
        "phase": row["phase"],
        "category": row["category"],
        "text": "Sources conflict on this issue. Check current guidance with the responsible authority." if conflict else row["finding"],
        "scope": row["jurisdiction_scope"],
        "status": row["evidence_status"],
        "format": row["research_format"],
        "authority": row["authority"],
        "url": url,
        "checked": row["source_date_checked"],
    }
    if travel_related:
        travel["notes"].setdefault(did, []).append(note)
        classified.add(row["finding_id"])
    if visa_related:
        visa_note = note.copy()
        if not entry or row["proposed_app"] == "both_review":
            visa_note["text"] = generic_visa_text
        key = (did, row["finding_id"])
        if key in reviewed:
            review = reviewed[key]
            if visa_note != review["before"]:
                raise ValueError(f"Stale reviewed override: {key}")
            review_type = review.get("review_type", "generic_wording")
            if review_type == "generic_wording":
                if visa_note["text"] != generic_visa_text:
                    raise ValueError(f"Stale reviewed override: {key}")
            elif review_type == "source_supersession":
                # An already-specific historical note needs a distinct, dated
                # source supersession, never the generic-wording exception.
                if (visa_note["text"] == generic_visa_text
                        or visa_note["status"] != "official_primary_scoped"
                        or review.get("supersedes_url") != visa_note["url"]
                        or review["after"]["url"] == visa_note["url"]
                        or not review.get("matched_base_id")
                        or not review.get("source_review")):
                    raise ValueError(f"Invalid source supersession: {key}")
                try:
                    published = date.fromisoformat(review["source_published"])
                    old_checked = date.fromisoformat(visa_note["checked"])
                    checked = date.fromisoformat(review["after"]["checked"])
                except (KeyError, TypeError, ValueError) as exc:
                    raise ValueError(f"Invalid source supersession date: {key}") from exc
                if not old_checked < published <= checked:
                    raise ValueError(f"Invalid source supersession date: {key}")
            else:
                raise ValueError(f"Unsupported reviewed override type: {key}")
            replacement = review["after"]
            allowed_changes = {"text", "url", "authority", "checked"}
            if set(replacement) != set(visa_note) or any(
                replacement[k] != visa_note[k] for k in visa_note if k not in allowed_changes
            ):
                raise ValueError(f"Reviewed override changes status/scope/routing: {key}")
            if (not replacement["text"].strip() or replacement["text"] == generic_visa_text
                    or not replacement["authority"].strip() or not replacement["checked"]
                    or urlparse(replacement["url"]).scheme not in ("http", "https")
                    or not (review.get("source_review") or review.get("scope"))):
                raise ValueError(f"Incomplete reviewed override: {key}")
            visa_note = replacement
            used_overrides.add(key)
        visa["notes"].setdefault(did, []).append(visa_note)
        classified.add(row["finding_id"])

if used_overrides != set(reviewed):
    raise ValueError(f"Unrouted reviewed overrides: {set(reviewed) - used_overrides}")

if classified != set(ids):
    raise ValueError(f"Unrouted findings: {set(ids) - classified}")

(root / "first-scan-alerts.js").write_text(
    "globalThis.firstScanTravelAlerts = " + json.dumps(travel, ensure_ascii=False, separators=(",", ":")) + ";\n",
    encoding="utf-8",
)
(visa_output / "first-scan-alerts.js").write_text(
    "export const firstScanEntryAlerts = " + json.dumps(visa, ensure_ascii=False, separators=(",", ":")) + ";\n",
    encoding="utf-8",
)
print(f"Routed {len(ids)} findings from {len(destinations)} destinations")
print(f"Travel-Prep: {sum(map(len, travel['notes'].values()))}; VisaBrowser: {sum(map(len, visa['notes'].values()))}")
