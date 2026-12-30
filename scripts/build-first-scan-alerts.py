import csv
import hashlib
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

# Explicit, separately reviewed source supersessions with cross-app routing.
# Preserve the historical input row and all existing visa reviewed overrides.
supersession_file = root / "research" / "first-scan" / "cross-app-source-supersessions.json"
if not supersession_file.is_file():
    raise ValueError("Missing required cross-app source supersession manifest")
if supersession_file.exists():
    payload = json.loads(supersession_file.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1 or not isinstance(payload.get("supersessions"), list) or not payload["supersessions"]:
        raise ValueError("Unsupported cross-app source supersession schema")
    rows = {(r["destination_id"], r["finding_id"]): r for r in findings}
    seen = set()
    authorized_scopes = {
        ("AW", "aruba-air-ed-card-fee-AW"): "Aruba; pre-travel authorization for non-residents arriving by any mode, subject to registration exemptions; sustainability fee for covered non-resident air arrivals only",
    }
    def source_url_ok(value):
        if not isinstance(value, str) or any(c.isspace() for c in value):
            return False
        u = urlparse(value)
        return (u.scheme == "https" and u.username is None and u.password is None
                and bool(u.hostname) and bool(re.fullmatch(r"[a-zA-Z0-9.-]+[.][a-zA-Z]{2,}", u.hostname)))
    def source_record_ok(item):
        return (isinstance(item, dict) and source_url_ok(item.get("url"))
                and isinstance(item.get("authority"), str) and bool(item["authority"].strip())
                and isinstance(item.get("supports"), list) and bool(item["supports"])
                and all(isinstance(claim, str) and claim.strip() for claim in item["supports"]))
    for review in payload["supersessions"]:
        key = (review["code"], review["id"])
        if key in seen or key not in rows or key not in authorized_scopes:
            raise ValueError(f"Duplicate or unknown source supersession: {key}")
        seen.add(key)
        did, fid = key
        # Only explicitly reviewed TP-only arrival-form supersessions are supported.
        row = rows[key]
        if (row != review["historical_row"] or row["category_code"] != "ARRIVAL_FORMS"
                or review["routing"] != ["TP", "VB"]):
            raise ValueError(f"Stale historical row or unsupported routing: {key}")
        old = review["before"]["TP"]
        prior_visa = review["before"]["VB"]
        tp_notes = travel["notes"].get(did, [])
        matches = [i for i, n in enumerate(tp_notes) if n["id"] == fid]
        vb_matches = [n for notes in visa["notes"].values() for n in notes if n["id"] == fid]
        if (len(matches) != 1 or tp_notes[matches[0]] != old or prior_visa is not None
                or vb_matches or any(n["category"] == old["category"] and n["phase"] == old["phase"]
                                     for n in visa["notes"].get(did, []))):
            raise ValueError(f"Stale before record or existing visa route: {key}")
        after = review["after"]
        allowed = {"text", "scope", "url", "authority", "checked"}
        if (set(after) != set(old) or any(after[k] != old[k] for k in old if k not in allowed)
                or old["status"] != "official_primary_scoped"
                or after["url"] == old["url"] or after["scope"] != authorized_scopes[key]
                or any(not isinstance(after[k], str) or not after[k].strip() for k in allowed)
                or not review["scope_review"].strip()
                or not source_url_ok(after["url"])):
            raise ValueError(f"Invalid source supersession replacement: {key}")
        sources = review["sources"]
        published = date.fromisoformat(review["source_published"])
        checked = date.fromisoformat(after["checked"])
        if (not date.fromisoformat(old["checked"]) < published <= checked <= date.today()
                or not isinstance(sources, list) or not all(source_record_ok(s) for s in sources)
                or not any(s.get("url") == after["url"] and s.get("access") == "direct" for s in sources)
                or not any(s.get("published") == review["source_published"] and s.get("access") == "direct"
                           and s.get("url") != after["url"] and urlparse(s["url"]).scheme == "https"
                           and urlparse(s["url"]).netloc and s.get("supports") for s in sources)):
            raise ValueError(f"Invalid dated corroboration: {key}")
        tp_notes[matches[0]] = after.copy()
        visa["notes"].setdefault(did, []).append(after.copy())
    if seen != set(authorized_scopes):
        raise ValueError("Missing expected reviewed cross-app supersession")

# Same-source rechecks: reviewed entry notes can be routed to both apps without
# changing the historical evidence row, scope, status, or any visa eligibility.
recheck_path = root / "research/first-scan/urgent-entry-source-rechecks.json"
raw = recheck_path.read_bytes()
if hashlib.sha256(raw).hexdigest() != "1bb1fece69ed5d5cd168dd3f1c4616a5fe468fbb4a14ff0ccb4f5edd5a067732":
    raise ValueError("Unrecognized urgent entry source recheck manifest")
rechecks = json.loads(raw)
expected = {("MN", "mn-tourist-exemption-MN"), ("LS", "ls-visa-portal-LS")}
if rechecks["schema_version"] != 1 or {(r["code"], r["id"]) for r in rechecks["rechecks"]} != expected or len(rechecks["rechecks"]) != len(expected):
    raise ValueError("Unexpected urgent entry source recheck keys")
rows = {(r["destination_id"], r["finding_id"]): r for r in findings}
for review in rechecks["rechecks"]:
    did, fid = key = review["code"], review["id"]
    old, after = review["before"]["VB"], review["after"]
    vb_notes = visa["notes"].get(did, [])
    matches = [i for i, n in enumerate(vb_notes) if n["id"] == fid]
    if (rows[key] != review["historical_row"] or rows[key]["category_code"] != "ENTRY_DOCUMENTS"
            or key in reviewed or key in seen or review["routing"] != ["TP", "VB"]
            or review["before"]["TP"] is not None or len(matches) != 1 or vb_notes[matches[0]] != old
            or any(n["id"] == fid for notes in travel["notes"].values() for n in notes)):
        raise ValueError(f"Stale urgent entry source recheck: {key}")
    if (set(old) != set(after) or {k for k in old if old[k] != after[k]} != {"text", "checked"}
            or not date.fromisoformat(old["checked"]) < date.fromisoformat(after["checked"]) <= date.today()
            or not source_url_ok(after["url"]) or not after["text"].strip()
            or not all(source_record_ok(s) and s.get("access") == "direct" for s in review["sources"])
            or not any(s["url"] == after["url"] for s in review["sources"])):
        raise ValueError(f"Invalid urgent entry source recheck: {key}")
    vb_notes[matches[0]] = after.copy()
    travel["notes"].setdefault(did, []).append(after.copy())

if classified != set(ids):
    raise ValueError(f"Unrouted findings: {set(ids) - classified}")

from apply_ecowas_overlay import apply_ecowas_overlay
travel, visa = apply_ecowas_overlay(travel, visa, root / "research" / "first-scan" / "ecowas-reviewed-regional-overlay.json")

from apply_maintenance_overlay import apply_maintenance_overlay
travel, visa = apply_maintenance_overlay(travel, visa, root / "research/first-scan/maintenance-reviewed-overlay.json")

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
