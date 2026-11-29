"""Validate and import chat-approved HW4 reviews without replacing open codes.

Dry run is the default. The source is an append-only human approval record;
the latest complete review per trace wins, including later audit corrections.
No model is called and no classifications are generated here.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from uuid import NAMESPACE_URL, uuid5

from analysis.helpers import _state
from .server import Review, mode_version, load_env


def fingerprint(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def prepare_import(review: Review, approval_reason: str, limited_modes=()) -> dict:
    """Fail before writes if coverage, provenance, or an existing edit conflicts."""
    if not approval_reason.strip():
        raise ValueError("Record the student's approval for finalization and import")
    latest = {}
    for row in _state.read_jsonl(_state.state_path("provisional_label_reviews.jsonl")):
        if row.get("status") != "human_approved_pending_taxonomy_finalization":
            raise ValueError("Import accepts only explicitly human-approved reviews")
        latest[row["trace_id"]] = row
    formal = {p["trace_id"] for p in review.manifest()["picks"]}
    if not formal or set(latest) != formal:
        raise ValueError("Approved reviews must cover exactly the formal trace set")
    modes = deepcopy(review.patterns()["modes"])
    names = {m["name"] for m in modes}
    if len(names) != len(modes) or not names:
        raise ValueError("Expected distinct taxonomy modes")
    limited_modes = set(limited_modes)
    if limited_modes - names:
        raise ValueError("Unknown limited-evidence mode")
    notes = {n["id"] for n in review.annotations()}
    for m in modes:
        m["status"] = "final"
        m.setdefault("positive_limitation", "")
        m.setdefault("limited_evidence_approved", False)
        positives, negatives = set(m["positive_trace_ids"]), set(m["negative_trace_ids"])
        if not positives or positives & negatives or (positives | negatives) - set(review.traces):
            raise ValueError("Invalid taxonomy example IDs")
        if not m["annotation_ids"] or set(m["annotation_ids"]) - notes:
            raise ValueError("Taxonomy origins must reference retained human observations")
        if len(positives) < 3:
            if m["name"] not in limited_modes:
                raise ValueError("Explicit limited-evidence approval required: " + m["name"])
            m["positive_limitation"] = (
                f"{len(positives)} confirmed positive example(s), below the handout minimum of three. "
                "The student chose to retain this observed failure with limited evidence; "
                "no synthetic or unreviewed examples are counted. " + approval_reason)
            m["limited_evidence_approved"] = True
        if len(negatives) < 3 and not m.get("negative_limitation", "").strip():
            raise ValueError("Document close-negative limitations: " + m["name"])
    final_by_name = {m["name"]: m for m in modes}
    existing = {(r["trace_id"], r["mode"]): r for r in review.labels()}
    pending, skipped = [], 0
    for tid in sorted(formal):
        review.check_trace(tid)
        source = latest[tid]
        if source.get("reviewer") != "human" or not source.get("approval_source", "").strip():
            raise ValueError("Missing human approval provenance")
        judgments = source["judgments"]
        if len(judgments) != len(names) or {j["mode"] for j in judgments} != names:
            raise ValueError("Each approved trace needs exactly one judgment per mode")
        for judgment in judgments:
            name, value = judgment["mode"], judgment["label"]
            if type(value) is not int or value not in (0, 1) or not judgment.get("comment", "").strip():
                raise ValueError("Each approved judgment needs a binary value and rationale")
            mode = final_by_name[name]
            if ((tid in mode["positive_trace_ids"] and value != 1) or
                    (tid in mode["negative_trace_ids"] and value != 0)):
                raise ValueError("Example contradicts current approved judgment")
            source_hash = fingerprint(source)
            version = mode_version(mode)
            label_id = str(uuid5(NAMESPACE_URL, f"hw4-approved:{tid}:{name}:{source_hash}:{version}"))
            row = {"id": label_id, "trace_id": tid, "mode": name, "label": value,
                   "comment": judgment["comment"], "mode_version": version,
                   "ts": datetime.now(timezone.utc).isoformat(), "author": "human",
                   "source": "approved_chat_review", "source_review_ts": source["ts"],
                   "source_review_hash": source_hash, "approval_source": source["approval_source"],
                   "source_taxonomy_hash": fingerprint(source["taxonomy_snapshot"])}
            previous = existing.get((tid, name))
            if previous:
                if (previous.get("source") == row["source"] and
                        all(previous.get(k) == row[k] for k in
                            ("id", "label", "comment", "mode_version", "source_review_hash"))):
                    skipped += 1
                    continue
                # Never overwrite labels edited in the UI after import, or
                # silently carry old reviews across a changed definition.
                raise ValueError(f"Existing label differs; reconcile explicitly: {tid}/{name}")
            pending.append(row)
    return {"modes": modes, "labels": pending, "skipped": skipped,
            "trace_count": len(formal), "judgment_count": len(formal) * len(names),
            "approval_reason": approval_reason}


def apply_import(review: Review, plan: dict) -> dict:
    """Append versioned labels, leaving every observation and review intact."""
    observations = _state.state_path("annotations.json")
    before = observations.read_bytes() if observations.exists() else None
    current = {m["name"]: m for m in review.patterns()["modes"]}
    for mode in plan["modes"]:
        if current[mode["name"]] != mode:
            saved = review.save_mode({**mode, "revision_reason": plan["approval_reason"]})
            if saved != mode:
                raise ValueError("Final definition differs from the validated import plan")
    sync = _state.read_json(_state.state_path("review_sync.json"), {})
    for row in plan["labels"]:
        _state.append_jsonl(_state.state_path("labels", row["mode"] + ".jsonl"), row)
        sync[f"{row['mode']}:{row['trace_id']}"] = {
            "label_id": row["id"], "status": "pending", "updated_at": row["ts"]}
    _state.write_json(_state.state_path("review_sync.json"), sync)
    after = observations.read_bytes() if observations.exists() else None
    if before != after:
        raise RuntimeError("Observation data changed during import; inspect before continuing")
    result = {"completed_at": datetime.now(timezone.utc).isoformat(),
              "trace_count": plan["trace_count"], "mode_count": len(plan["modes"]),
              "judgment_count": plan["judgment_count"], "imported": len(plan["labels"]),
              "already_imported": plan["skipped"], "status": "imported",
              "approval_reason": plan["approval_reason"],
              "observations_sha256": hashlib.sha256(after or b"").hexdigest(),
              "limited_evidence_modes": [m["name"] for m in plan["modes"]
                                         if m["limited_evidence_approved"]]}
    _state.append_jsonl(_state.state_path("approved_label_import_history.jsonl"), result)
    _state.write_json(_state.state_path("approved_label_import.json"), result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--sync", action="store_true")
    parser.add_argument("--approval-reason", required=True)
    parser.add_argument("--allow-limited-evidence", action="append", default=[])
    args = parser.parse_args()
    if args.sync and not args.apply:
        parser.error("--sync requires --apply")
    load_env()
    review = Review("langfuse")
    plan = prepare_import(review, args.approval_reason, args.allow_limited_evidence)
    print(json.dumps({"dry_run": not args.apply, "traces": plan["trace_count"],
                      "judgments": plan["judgment_count"], "to_import": len(plan["labels"]),
                      "already_imported": plan["skipped"]}), flush=True)
    if args.apply:
        print(json.dumps(apply_import(review, plan)), flush=True)
        if args.sync:
            result = review.sync_labels(lambda done, total: print(
                f"Processed synchronization through trace {done}/{total}", flush=True))
            print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
