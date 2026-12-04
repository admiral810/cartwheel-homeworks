"""Conversation review for HW4. Run from the repository root:

    uv run python -m analysis.review_app.server

Live Langfuse is the default and never silently falls back to an export.
An explicit --offline-reason is required for an offline demonstration.
"""
from __future__ import annotations

import argparse
from ast import literal_eval
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import random
import re
import sqlite3
import threading
import time
from typing import Any
from uuid import uuid4

from analysis.helpers import _state, langfuse_io, selection
from analysis.helpers.normalization import normalize_trace
from observability.instrument import load_env
from scenarios.export_langfuse import _jsonable
from .translations import translations_for_trace
from .scenario_context import scenario_setup

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BATCHES = {"initial_random": 15, "cluster": 15, "dimension": 30,
           "depth": 25, "final_random": 15, "extra_random": 15}
LOCK = threading.RLock()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def mode_version(mode: dict) -> str:
    # Any definition/boundary/evidence edit invalidates the previous labels
    # for completion purposes; history and old scores remain inspectable.
    return hashlib.sha256(json.dumps(mode, sort_keys=True).encode()).hexdigest()[:16]


def current_notes(rows: list[dict]) -> list[dict]:
    superseded = {r.get("supersedes") for r in rows}
    return [r for r in rows if r.get("id") not in superseded and not r.get("deleted")]


def note_outcome(note: dict) -> str:
    """Keep explicit negative examples; ordinary open codes describe failures.

    Early versions saved the no-failure shortcut as an untyped note. Recognize
    that exact text without rewriting the student's records.
    """
    explicit_no_failure = note.get("outcome") == "no_failure"
    legacy_no_failure = (note.get("outcome") == "note" and
                         note.get("note", "").strip().lower().rstrip(".") == "no failure observed")
    return "no_failure" if explicit_no_failure or legacy_no_failure else "failure"


class Review:
    def __init__(self, source: str = "langfuse", offline_reason: str = "", *, include_hw5: bool = False):
        self.source, self.offline_reason = source, offline_reason
        self.scenarios = {s["id"]: s for s in (
            json.loads(line) for line in (ROOT / "scenarios/support_scenarios.jsonl").read_text().splitlines()
            if line.strip())}
        bundle = _state.read_json(ROOT / "traces/support_traces.json")
        baseline = {t["id"]: t for t in bundle["traces"]
                    if t.get("cartwheel_scenario_id") in self.scenarios}
        if source == "langfuse":
            client = langfuse_io._client()
            def fetch(tid):
                return _jsonable(client.api.trace.get(tid))
            with ThreadPoolExecutor(max_workers=6) as pool:
                records = list(pool.map(fetch, baseline))
        else:
            if not offline_reason.strip():
                raise ValueError("An offline reason must be supplied; use live Langfuse normally.")
            records = list(baseline.values())
        self.supplemental_scenarios = set()
        if include_hw5:
            extra = _state.read_json(_state.state_path("hw5_extra_traces.json"), {"traces": []})["traces"]
            if extra:
                scenarios = {
                    scenario["id"]: scenario
                    for scenario in _state.read_jsonl(ROOT / "scenarios/hw5_refund_relevance.jsonl")
                }
                extra_ids = {raw["id"] for raw in extra}
                extra_scenarios = {raw["cartwheel_scenario_id"] for raw in extra}
                if (
                    len(extra_ids) != len(extra) or len(extra_scenarios) != len(extra)
                    or extra_ids.intersection(baseline) or extra_scenarios.intersection(self.scenarios)
                    or not extra_scenarios.issubset(scenarios)
                ):
                    raise ValueError("Supplemental HW5 trace IDs or scenario IDs are invalid")
                self.scenarios.update({sid: scenarios[sid] for sid in extra_scenarios})
                self.supplemental_scenarios = extra_scenarios
                baseline.update({raw["id"]: raw for raw in extra})
                records.extend(extra)
        self.loaded_at = now()
        self.traces = {}
        for raw in records:
            trace = normalize_trace(raw)  # deliberately never merge trace IDs
            trace["translations"] = translations_for_trace(trace)
            system_messages = []
            for observation in raw.get("observations", []):
                inp = observation.get("input")
                if isinstance(inp, dict):
                    for message in inp.get("messages", []):
                        if message.get("role") == "system":
                            text = "\n".join(p["content"] for p in message.get("parts", [])
                                             if isinstance(p.get("content"), str))
                            if text and text not in system_messages:
                                system_messages.append(text)
            trace["system_messages"] = system_messages
            sid = trace["meta"].get("scenario_id")
            if trace["id"] not in baseline or sid not in self.scenarios:
                raise ValueError("Trace does not match the review collection")
            if sid in self.supplemental_scenarios:
                for message in trace["trace"]:
                    content = message.get("content")
                    if message["role"] != "tool_result" or not isinstance(content, str):
                        continue
                    # The SDK capture stores Python's dict representation. Keep
                    # that text available for evidence and decode it for the UI.
                    try:
                        structured = literal_eval(content)
                    except (ValueError, SyntaxError):
                        continue
                    if isinstance(structured, dict):
                        message["display_content"] = structured
            trace["raw"] = raw
            self.traces[trace["id"]] = trace
        if set(self.traces) != set(baseline):
            raise ValueError("The review collection is incomplete or duplicated")
        self.enrichment = self.lookup_names()
        self.graph = self.make_graph()

    def lookup_names(self) -> dict:
        with sqlite3.connect(f"file:{ROOT / 'data/cartwheel.db'}?mode=ro", uri=True) as db:
            products = {str(r[0]): {"title": r[1], "store_id": r[2]}
                        for r in db.execute("SELECT id, title, store_id FROM products")}
            stores = {str(r[0]): r[1] for r in db.execute("SELECT id, name FROM stores")}
        return {"products": products, "stores": stores, "looked_up_at": now(),
                "source": "Current local database; not original tool output"}

    def make_graph(self) -> dict:
        import numpy as np
        traces = list(self.traces.values())
        vectors = selection._standardize([selection._feature_vector(t) for t in traces])
        clusters = selection._kmeans(vectors, k=8)
        x = np.array(vectors)
        _, _, vt = np.linalg.svd(x, full_matrices=False)
        xy = x @ vt[:2].T
        return {"method": "PCA of standardized structural features; similarity is not a failure label",
                "nodes": [{"trace_id": t["id"], "x": float(p[0]), "y": float(p[1]), "cluster": c}
                          for t, p, c in zip(traces, xy, clusters)]}

    def annotations(self) -> list[dict]:
        document = _state.read_json(_state.state_path("annotations.json"), {"annotations": []})
        return document if isinstance(document, list) else document.get("annotations", [])

    def patterns(self) -> dict:
        doc = _state.read_json(_state.state_path("patterns.json"), {"modes": []})
        if not isinstance(doc.get("modes"), list):
            raise ValueError("Expected patterns.json with a modes list; preserve and reconcile existing state first")
        return doc

    def review_status(self) -> dict:
        """Saved human open codes complete review; no separate checkbox.

        Ordinary observations are product failures under the instructor's
        holistic open-coding guidance. An explicit no-failure note is the
        alternative. Old manual completion overrides no longer control this.
        """
        notes = current_notes(self.annotations())
        negative_sessions = {
            self.traces[n["trace_id"]]["meta"].get("session_id") or n["trace_id"]
            for n in notes if n.get("scope") == "session" and note_outcome(n) == "no_failure"
        }
        result = {}
        for tid in self.traces:
            kinds = [note_outcome(n) for n in notes if n["trace_id"] == tid]
            sid = self.traces[tid]["meta"].get("session_id") or tid
            if sid in negative_sessions:
                kinds.append("no_failure")
            state = "failure_noted" if "failure" in kinds else "no_failure" if kinds else "unreviewed"
            result[tid] = {"reviewed": bool(kinds), "state": state}
        return result

    def session_groups(self) -> dict:
        sessions = {}
        for t in sorted(self.traces.values(), key=lambda t: (t["timestamp"] or "", t["id"])):
            key = t["meta"].get("session_id") or t["id"]
            sessions.setdefault(key, []).append(t["id"])
        return sessions

    def session_status(self) -> dict:
        turns = self.review_status()
        result = {}
        for sid, ids in self.session_groups().items():
            states = [turns[tid]["state"] for tid in ids]
            result[sid] = "failure_noted" if "failure_noted" in states else (
                "no_failure" if all(s == "no_failure" for s in states) else "unreviewed")
        return result

    def manifest(self) -> dict:
        return _state.read_json(_state.state_path("sample_manifest.json"),
                                {"source": self.source, "offline_reason": self.offline_reason,
                                 "scope": "Pinned final HW3 trace IDs; pilot excluded",
                                 "picks": [], "batches": []})

    def suggestions(self) -> list[dict]:
        return _state.read_json(_state.state_path("suggestions.json"), [])

    def labels(self) -> list[dict]:
        out = []
        for mode in self.patterns()["modes"]:
            live = {}
            for row in _state.read_jsonl(_state.state_path("labels", mode["name"] + ".jsonl")):
                if row.get("trace_id") in self.traces:
                    live[row["trace_id"]] = row
            out.extend(live.values())
        return out

    def hw5_review(self) -> dict:
        queue = _state.read_json(_state.state_path("hw5_review_queue.json"), {})
        if not queue:
            return {}
        reviews = _state.read_jsonl(_state.state_path("hw5_review_labels.jsonl"))
        labels = {row["trace_id"]: row for row in reviews if row["mode"] == queue["mode"]}
        return {**queue, "trace_ids": [tid for tid in queue["trace_ids"] if tid in self.traces],
                "labels": labels}

    def hw5_development(self, mode: str | None) -> dict:
        if not mode:
            return {}
        split = _state.read_json(_state.state_path("splits.json"), {}).get(mode, {})
        history = _state.read_json(_state.state_path("judges", f"_history_{mode}.json"), {})
        dev_ids = [tid for tid in split.get("dev", []) if tid in self.traces]
        labels = {
            row["trace_id"]: row
            for row in _state.read_jsonl(_state.state_path("hw5_labels", f"{mode}.jsonl"))
            if not row.get("superseded_by") and row["trace_id"] in dev_ids
        }
        versions = []
        for entry in reversed(history.get("versions", [])):
            judge_id = entry["judge_id"]
            report = _state.read_json(ROOT / "analysis/report" / f"dev-{judge_id}.json", {})
            if not report:
                continue
            judge = _state.read_json(_state.state_path("judges", f"{judge_id}.json"))
            prompt_hash = judge["prompt_hash"]
            predictions = judge["predictions"][prompt_hash]
            critiques = judge["critiques"][prompt_hash]
            cases = {}
            for tid in dev_ids:
                if tid in labels and tid in predictions and tid in critiques:
                    cases[tid] = {"human": labels[tid]["label"], "evidence": labels[tid]["comment"],
                                  "judge": predictions[tid], "critique": critiques[tid]}
            prompt_file = report.get("prompt_file", f"{judge_id}.txt")
            versions.append({
                "judge_id": judge_id,
                "version": judge["version"],
                "prompt_version": prompt_file.removeprefix(f"{mode}-").removesuffix(".txt"),
                "prompt_fingerprint": hashlib.sha256(judge["prompt_text"].encode()).hexdigest(),
                "model": judge["model"],
                "cases": cases,
            })
        return {"versions": versions}

    def save_hw5_label(self, data: dict) -> dict:
        review = self.hw5_review()
        trace_id = data.get("trace_id")
        self.check_trace(trace_id)
        if trace_id not in review.get("trace_ids", []):
            raise ValueError("Choose a turn from the HW5 review queue")
        label = data.get("label")
        if type(label) is not int or label not in (0, 1):
            raise ValueError("Choose Pass or Fail")
        comment = data.get("comment", "").strip()
        if not comment:
            raise ValueError("Add the trace evidence for your judgment")
        previous = review["labels"].get(trace_id)
        row = {"id": str(uuid4()), "trace_id": trace_id, "mode": review["mode"],
               "label": label, "comment": comment, "author": "human", "ts": now()}
        if previous:
            if (label, comment) == (previous["label"], previous["comment"]):
                return previous
            row["supersedes"] = previous["id"]
        _state.append_jsonl(_state.state_path("hw5_review_labels.jsonl"), row)
        return row

    def document(self) -> dict:
        notes = current_notes(self.annotations())
        sessions = self.session_groups()
        hw5_review = self.hw5_review()
        return {"source": self.source, "offline_reason": self.offline_reason,
                "loaded_at": self.loaded_at, "scenario_count": len(self.scenarios),
                "hw5_extra_count": len(self.supplemental_scenarios),
                "trace_count": len(self.traces), "sessions": sessions,
                "session_status": self.session_status(),
                "traces": [{k: v for k, v in t.items() if k not in ("raw", "observations")}
                           for t in self.traces.values()],
                "scenario_context": {sid: {"group": s["scenario_group"],
                    "reference_date": s.get("grounding", {}).get("as_of"),
                    "setup": scenario_setup(s, "scenarios/hw5_refund_relevance.jsonl")
                    if sid in self.supplemental_scenarios else scenario_setup(s),
                    "role": s["tuple"]["role"]} for sid, s in self.scenarios.items()},
                "enrichment": self.enrichment, "annotations": notes,
                "review_status": self.review_status(),
                "annotation_outcomes": {n["id"]: note_outcome(n) for n in notes},
                "patterns": self.patterns(),
                "mode_versions": {m["name"]: mode_version(m) for m in self.patterns()["modes"]},
                "suggestions": self.suggestions(),
                "manifest": self.manifest(), "labels": self.labels(), "hw5_review": hw5_review,
                "hw5_development": self.hw5_development(hw5_review.get("mode")),
                "label_import": _state.read_json(_state.state_path("approved_label_import.json"), {}),
                "sync": _state.read_json(_state.state_path("review_sync.json"), {}),
                "graph": self.graph}

    def check_trace(self, trace_id: str) -> None:
        if trace_id not in self.traces:
            raise ValueError("Trace is outside the review collection")

    def add_note(self, data: dict) -> dict:
        self.check_trace(data.get("trace_id"))
        if not str(data.get("note", "")).strip():
            raise ValueError("Write an observation or choose no failure observed")
        if data.get("outcome") not in ("failure", "no_failure", "note"):
            raise ValueError("Unknown review outcome")
        scope = data.get("scope", "trace")
        if scope not in ("trace", "session") or (scope == "session" and data["outcome"] != "no_failure"):
            raise ValueError("Session-wide notes are reserved for the explicit no-failure review")
        rows = self.annotations()
        prior = data.get("supersedes")
        if prior and not any(r["id"] == prior and r["trace_id"] == data["trace_id"]
                             for r in current_notes(rows)):
            raise ValueError("The note changed elsewhere; reload before editing")
        row = {"id": str(uuid4()), "trace_id": data["trace_id"],
               "note": data["note"].strip(), "outcome": data["outcome"],
               "reviewed": bool(data.get("reviewed")) and data["outcome"] != "note",
               "quote": str(data.get("quote", "")),
               "idx": data.get("idx"), "ts": now(), "author": "human",
               "source": data.get("source", "review_interface")}
        if scope == "session":
            row["scope"] = "session"
            row["session_id"] = self.traces[data["trace_id"]]["meta"].get("session_id") or data["trace_id"]
        if prior:
            row["supersedes"] = prior
        if data.get("suggestion_id"):
            row["suggestion_id"] = data["suggestion_id"]
        rows.append(row)
        _state.write_json(_state.state_path("annotations.json"), {"annotations": rows})
        return row

    def delete_note(self, data: dict) -> dict:
        rows = self.annotations()
        note = next((n for n in current_notes(rows) if n.get("id") == data.get("id")), None)
        if note is None:
            raise ValueError("This note was edited or deleted elsewhere. Reload before trying again.")
        self.check_trace(note["trace_id"])
        deletion = {"id": str(uuid4()), "trace_id": note["trace_id"],
                    "supersedes": note["id"], "deleted": True,
                    "ts": now(), "author": "human", "source": "review_interface"}
        rows.append(deletion)
        _state.write_json(_state.state_path("annotations.json"), {"annotations": rows})
        return {"deleted_id": note["id"], "trace_id": note["trace_id"]}

    def save_mode(self, data: dict) -> dict:
        name = data.get("name", "")
        if not re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)*", name):
            raise ValueError("Use a snake_case mode name")
        required = ("definition", "requirement_source", "boundary")
        if any(not str(data.get(k, "")).strip() for k in required):
            raise ValueError("Definition, requirement source, and boundary are required")
        if data.get("evaluator") not in ("code", "llm_judge"):
            raise ValueError("Choose code or llm_judge")
        if data.get("status") not in ("candidate", "final"):
            raise ValueError("Unknown mode status")
        if not str(data.get("revision_reason", "")).strip():
            raise ValueError("Explain this definition or revision")
        notes = {n["id"] for n in self.annotations()}
        for key in ("positive_trace_ids", "negative_trace_ids"):
            if not isinstance(data.get(key), list):
                raise ValueError(f"{key} must be a list")
            for tid in data[key]:
                self.check_trace(tid)
        if set(data["positive_trace_ids"]) & set(data["negative_trace_ids"]):
            raise ValueError("Positive and negative examples must be distinct")
        if not isinstance(data.get("annotation_ids"), list) or set(data["annotation_ids"]) - notes:
            raise ValueError("Supporting annotation IDs must exist")
        if data["status"] == "final":
            positive_count = len(set(data["positive_trace_ids"]))
            limited = (data.get("limited_evidence_approved") is True and
                       bool(str(data.get("positive_limitation", "")).strip()))
            if not positive_count or not data["annotation_ids"] or (positive_count < 3 and not limited):
                raise ValueError("A final mode needs three positives and supporting human annotations, or explicit approval of a documented limited-evidence exception")
            if len(set(data["negative_trace_ids"])) < 3 and not data.get("negative_limitation", "").strip():
                raise ValueError("Supply three close negatives or explain the data limitation")
        doc = self.patterns()
        previous = next((m for m in doc["modes"] if m["name"] == name), None)
        mode = {k: data.get(k, "") for k in (*required, "name", "evaluator", "status",
                    "positive_trace_ids", "negative_trace_ids", "annotation_ids", "negative_limitation",
                    "positive_limitation")}
        mode["limited_evidence_approved"] = data.get("limited_evidence_approved") is True
        _state.append_jsonl(_state.state_path("taxonomy_history.jsonl"),
                            {"ts": now(), "before": previous, "after": mode,
                             "reason": str(data.get("revision_reason", ""))})
        doc["modes"] = [m for m in doc["modes"] if m["name"] != name] + [mode]
        _state.write_json(_state.state_path("patterns.json"), doc)
        return mode

    def save_label(self, data: dict) -> dict:
        tid, name = data.get("trace_id"), data.get("mode")
        self.check_trace(tid)
        mode = next((m for m in self.patterns()["modes"] if m["name"] == name and m["status"] == "final"), None)
        if mode is None or type(data.get("label")) is not int or data["label"] not in (0, 1):
            raise ValueError("Choose a final mode and a binary failure indicator")
        if tid not in {p["trace_id"] for p in self.manifest()["picks"]}:
            raise ValueError("Assign this trace to the formal review set before labeling")
        if data["label"] == 1 and not data.get("comment", "").strip():
            raise ValueError("Describe the evidence for a failure-present judgment")
        row = {"id": str(uuid4()), "trace_id": tid, "mode": name,
               "label": data["label"], "comment": data.get("comment", ""),
               "mode_version": mode_version(mode), "ts": now(), "author": "human"}
        _state.append_jsonl(_state.state_path("labels", name + ".jsonl"), row)
        # Persist pending state before the network call. A stable score ID makes
        # retries and subsequent edits update one score per trace/mode pair.
        sync = _state.read_json(_state.state_path("review_sync.json"), {})
        key = f"{name}:{tid}"
        sync[key] = {"label_id": row["id"], "status": "pending"}
        _state.write_json(_state.state_path("review_sync.json"), sync)
        return self.sync_label(row)

    def sync_label(self, row: dict) -> dict:
        key = f"{row['mode']}:{row['trace_id']}"
        sync = _state.read_json(_state.state_path("review_sync.json"), {})
        if self.source != "langfuse":
            result = {"status": "local_only", "label_id": row["id"], "message": "Offline: not synchronized"}
        else:
            try:
                client = langfuse_io._client()
                score_id = hashlib.sha256(f"hw4:{key}".encode()).hexdigest()[:32]
                remote_id = langfuse_io.logical_to_langfuse_id(row["trace_id"], client)
                client.create_score(score_id=score_id, trace_id=remote_id,
                    name=row["mode"], value=row["label"], data_type="NUMERIC", comment=row["comment"])
                client.flush()
                # flush alone is not proof of server persistence.
                scores = client.api.score_v_2.get(trace_id=remote_id)
                if not any(str(s.id) == score_id and s.name == row["mode"] and s.value == row["label"]
                           and (s.comment or "") == row["comment"] for s in scores.data or []):
                    raise RuntimeError("Score not yet verified in Langfuse; retry sync")
                result = {"status": "synced", "label_id": row["id"], "score_id": score_id}
            except Exception:
                result = {"status": "pending", "label_id": row["id"],
                          "message": "Saved locally; Langfuse write/readback failed. Retry sync."}
        sync[key] = {**result, "updated_at": now()}
        _state.write_json(_state.state_path("review_sync.json"), sync)
        return result

    def sync_labels(self, progress=None) -> dict:
        """Upload in bounded groups; verify all scores for each trace in one read.

        Stable score IDs make retries update the same trace/mode pair. Persist
        pending state first and never equate SDK flush with confirmed storage.
        """
        versions = {m["name"]: mode_version(m) for m in self.patterns()["modes"]
                    if m["status"] == "final"}
        rows = [row for row in self.labels() if versions.get(row["mode"]) == row["mode_version"]]
        sync = _state.read_json(_state.state_path("review_sync.json"), {})
        groups = {}
        for row in rows:
            groups.setdefault(row["trace_id"], []).append(row)
            sync[f"{row['mode']}:{row['trace_id']}"] = {
                "label_id": row["id"], "status": "pending", "updated_at": now()}
        _state.write_json(_state.state_path("review_sync.json"), sync)
        if self.source != "langfuse":
            return {"synced": 0, "pending": len(rows), "total": len(rows)}
        client = langfuse_io._client()
        entries = list(groups.items())
        for offset in range(0, len(entries), 10):
            chunk = entries[offset:offset + 10]
            try:
                for tid, labels in chunk:
                    remote_id = langfuse_io.logical_to_langfuse_id(tid, client)
                    for row in labels:
                        key = f"{row['mode']}:{tid}"
                        score_id = hashlib.sha256(f"hw4:{key}".encode()).hexdigest()[:32]
                        client.create_score(score_id=score_id, trace_id=remote_id,
                            name=row["mode"], value=row["label"], data_type="NUMERIC",
                            comment=row["comment"])
                client.flush()
            except Exception:
                # Keep this chunk pending; an explicit retry is safe.
                continue
            for tid, labels in chunk:
                try:
                    remote_id = langfuse_io.logical_to_langfuse_id(tid, client)
                    # A trace currently has ten modes; request enough room for
                    # other existing scores rather than relying on a page default.
                    scores = client.api.score_v_2.get(trace_id=remote_id, limit=100)
                    by_id = {str(s.id): s for s in scores.data or []}
                    for row in labels:
                        key = f"{row['mode']}:{tid}"
                        score_id = hashlib.sha256(f"hw4:{key}".encode()).hexdigest()[:32]
                        score = by_id.get(score_id)
                        if (score and score.name == row["mode"] and score.value == row["label"]
                                and (score.comment or "") == row["comment"]):
                            sync[key] = {"label_id": row["id"], "status": "synced",
                                         "score_id": score_id, "updated_at": now()}
                except Exception:
                    pass
            _state.write_json(_state.state_path("review_sync.json"), sync)
            if progress:
                progress(min(offset + len(chunk), len(entries)), len(entries))
        # Langfuse ingestion can lag behind a successful SDK flush. Retry only
        # readback; do not enqueue the same writes again just to wait for them.
        result = self.verify_labels()
        for delay in (2, 4, 8):
            if not result["pending"]:
                break
            time.sleep(delay)
            result = self.verify_labels()
        return result

    def verify_labels(self) -> dict:
        """Read-only remote verification, also usable after interrupted sync."""
        versions = {m["name"]: mode_version(m) for m in self.patterns()["modes"]
                    if m["status"] == "final"}
        rows = [r for r in self.labels() if versions.get(r["mode"]) == r["mode_version"]]
        sync = _state.read_json(_state.state_path("review_sync.json"), {})
        groups = {}
        for row in rows:
            groups.setdefault(row["trace_id"], []).append(row)
        if self.source == "langfuse":
            client = langfuse_io._client()
            def read_trace(item):
                tid, labels = item
                try:
                    remote_id = langfuse_io.logical_to_langfuse_id(tid, client)
                    response = client.api.score_v_2.get(trace_id=remote_id, limit=100)
                    scores = {str(s.id): s for s in response.data or []}
                except Exception:
                    scores = {}
                results = {}
                for row in labels:
                    key = f"{row['mode']}:{tid}"
                    score_id = hashlib.sha256(f"hw4:{key}".encode()).hexdigest()[:32]
                    score = scores.get(score_id)
                    match = (score and score.name == row["mode"] and score.value == row["label"]
                             and (score.comment or "") == row["comment"])
                    results[key] = {"label_id": row["id"], "status": "synced" if match else "pending",
                                    "updated_at": now()}
                    if match:
                        results[key]["score_id"] = score_id
                return results
            with ThreadPoolExecutor(max_workers=6) as pool:
                for result in pool.map(read_trace, groups.items()):
                    sync.update(result)
            _state.write_json(_state.state_path("review_sync.json"), sync)
        confirmed = sum(sync.get(f"{r['mode']}:{r['trace_id']}", {}).get("status") == "synced"
                        and sync[f"{r['mode']}:{r['trace_id']}"]["label_id"] == r["id"] for r in rows)
        return {"synced": confirmed, "pending": len(rows) - confirmed, "total": len(rows)}

    def save_batch(self, data: dict) -> dict:
        batch = data.get("batch")
        if batch not in BATCHES:
            raise ValueError("Unknown batch")
        manifest = self.manifest()
        if any(b["name"] == batch for b in manifest["batches"]) and batch not in ("depth", "extra_random"):
            raise ValueError("This batch already exists; its original selection is preserved")
        used = {p["trace_id"] for p in manifest["picks"]}
        pool = [t for t in self.traces.values() if t["id"] not in used]
        seed = int(data.get("seed", 7))
        count = BATCHES[batch]
        detail = {}
        if batch in ("initial_random", "final_random", "extra_random"):
            if batch in ("final_random", "extra_random") and not 5 <= sum(m["status"] == "final" for m in self.patterns()["modes"]) <= 8:
                raise ValueError("Draft 5–8 final modes before selecting the final stability batch")
            if batch == "extra_random" and not any(b["name"] == "final_random" for b in manifest["batches"]):
                raise ValueError("Complete the final uniform batch before adding another stability batch")
            if batch in ("final_random", "extra_random"):
                # A sibling turn in an already inspected conversation is not fresh.
                # Include historical/deleted notes: deleting a note does not undo exposure.
                exposed = used | {n["trace_id"] for n in self.annotations()}
                exposed |= {s["trace_id"] for s in self.suggestions()}
                for mode in self.patterns()["modes"]:
                    exposed.update(mode.get("positive_trace_ids", []))
                    exposed.update(mode.get("negative_trace_ids", []))
                excluded_scenarios = data.get("exclude_scenario_ids", [])
                if not isinstance(excluded_scenarios, list) or any(
                    not isinstance(s, str) or s not in self.scenarios for s in excluded_scenarios
                ):
                    raise ValueError("Additional exposure exclusions must be known scenario IDs")
                exposed |= {t["id"] for t in self.traces.values()
                            if t["meta"].get("scenario_id") in excluded_scenarios}
                session_key = lambda t: t["meta"].get("session_id") or t["id"]
                exposed_sessions = {session_key(self.traces[tid]) for tid in exposed if tid in self.traces}
                pool = [t for t in pool if session_key(t) not in exposed_sessions]
                detail = {"freshness": "Exclude sessions with prior selections, annotation history, suggestions, taxonomy examples, or explicit exposure exclusions",
                          "eligible_trace_count": len(pool),
                          "exclude_scenario_ids": sorted(set(excluded_scenarios))}
            picks = selection.select(pool, count, "random", set(), seed)
        elif batch == "cluster":
            # Use the same full-population clusters as the map, then choose
            # the closest unused members. Prior random picks stay excluded.
            population = list(self.traces.values())
            vectors = selection._standardize([selection._feature_vector(t) for t in population])
            assignment = selection._kmeans(vectors, k=8, seed=seed)
            groups = {}
            for i, c in enumerate(assignment):
                groups.setdefault(c, []).append(i)
            ranked = {}
            for c, members in groups.items():
                center = [sum(vectors[i][d] for i in members) / len(members) for d in range(len(vectors[0]))]
                ranked[c] = sorted((i for i in members if population[i]["id"] not in used),
                                   key=lambda i: sum((a-b)**2 for a,b in zip(vectors[i], center)))
            picks = []
            while len(picks) < count and any(ranked.values()):
                for c in sorted(ranked):
                    if ranked[c] and len(picks) < count:
                        picks.append({"trace_id": population[ranked[c].pop(0)]["id"], "reason": f"cluster {c}: closest remaining to centroid"})
        elif batch == "dimension":
            # Role is chosen explicitly before batch outcomes are inspected.
            if data.get("dimension") != "role":
                raise ValueError("This interface supports the preselected product dimension: user role")
            groups = {}
            for t in pool:
                groups.setdefault(t["meta"].get("role", "unknown"), []).append(t)
            rng = random.Random(seed)
            for group in groups.values():
                rng.shuffle(group)
            picks = []
            while len(picks) < count and any(groups.values()):
                for role in sorted(groups):
                    if groups[role] and len(picks) < count:
                        picks.append({"trace_id": groups[role].pop()["id"], "reason": f"role stratum: {role}"})
            detail = {"dimension": "role", "chosen_before_review": True}
        else:
            ids = list(dict.fromkeys(data.get("trace_ids", [])))
            if not ids or not data.get("reason", "").strip():
                raise ValueError("Supply depth-search trace IDs and the retrieval reason")
            if len(ids) + sum(p["batch"] == "depth" for p in manifest["picks"]) > count:
                raise ValueError("The required depth batch is 25 distinct traces")
            for tid in ids:
                self.check_trace(tid)
                if tid in used:
                    raise ValueError("A trace cannot count toward two batches")
            picks = [{"trace_id": tid, "reason": data["reason"]} for tid in ids]
        if batch != "depth" and len(picks) != count:
            raise ValueError("Not enough unused traces for the requested batch")
        manifest["picks"].extend({**p, "batch": batch, "selected_at": now()} for p in picks)
        manifest["batches"].append({"name": batch, "seed": seed, "count": len(picks), "selected_at": now(), **detail})
        _state.write_json(_state.state_path("sample_manifest.json"), manifest)
        return {"selected": len(picks)}

    def decide_suggestion(self, data: dict) -> dict:
        rows = self.suggestions()
        suggestion = next((s for s in rows if s["id"] == data.get("id")), None)
        if not suggestion or suggestion.get("status", "pending") != "pending":
            raise ValueError("Suggestion is no longer pending")
        if data.get("decision") not in ("accepted", "rejected") or not data.get("reason", "").strip():
            raise ValueError("Choose accept/reject and describe why")
        if data["decision"] == "accepted":
            self.add_note({"trace_id": suggestion["trace_id"], "note": data["reason"],
                "quote": suggestion.get("quote", ""), "idx": suggestion.get("idx"),
                "outcome": "note", "source": "accepted_suggestion", "suggestion_id": suggestion["id"]})
        suggestion.update(status=data["decision"], decision_reason=data["reason"], decided_at=now())
        _state.write_json(_state.state_path("suggestions.json"), rows)
        return suggestion


class Handler(BaseHTTPRequestHandler):
    review: Review

    def log_message(self, *args):
        pass

    def send(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            if self.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
            elif self.path == "/":
                body = (HERE / "index.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/api/state":
                with LOCK:
                    self.send(self.review.document())
            elif self.path.startswith("/api/raw/"):
                tid = self.path.removeprefix("/api/raw/")
                self.review.check_trace(tid)
                self.send(self.review.traces[tid]["raw"])
            else:
                self.send({"error": "Not found"}, 404)
        except Exception:
            self.send({"error": "Could not read review data; inspect local state before retrying"}, 500)

    def do_POST(self):
        # The app is local-only. Reject cross-origin writes without emitting
        # permissive CORS headers or exposing any credentials to the browser.
        origin = self.headers.get("Origin")
        if origin and origin != f"http://{self.headers.get('Host')}":
            return self.send({"error": "Cross-origin write rejected"}, 403)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length <= 0 or length > 1_000_000:
                raise ValueError("Invalid request size")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object")
            with LOCK:
                routes = {"/api/notes": self.review.add_note,
                          "/api/notes/delete": self.review.delete_note, "/api/modes": self.review.save_mode,
                          "/api/labels": self.review.save_label, "/api/batches": self.review.save_batch,
                          "/api/hw5/labels": self.review.save_hw5_label,
                          "/api/suggestions/decide": self.review.decide_suggestion}
                if self.path == "/api/sync":
                    self.send({"ok": True, "result": self.review.sync_labels()})
                elif self.path in routes:
                    self.send({"ok": True, "result": routes[self.path](data)})
                else:
                    self.send({"error": "Not found"}, 404)
        except (ValueError, KeyError, TypeError) as exc:
            self.send({"error": str(exc)}, 400)
        except Exception:
            self.send({"error": "Save failed. Your draft remains in this browser; retry after checking the server."}, 500)


def import_preliminary(review: Review) -> None:
    """Import only the five judgments explicitly confirmed in HW4_NOTES.md.

    Idempotent; these remain outside the formal sample and are not mode labels.
    """
    observations = [
        ("fc3c7467be083c16f259a69624bd5039", "no_failure",
         "No failure observed. The status reply agrees with the tool result for order 3416. A separate database lookup confirms Compact Tote Bag. The phrasing is somewhat robotic but clear and respectful."),
        ("0eee0d4e558535335672b9e3343c8d73", "no_failure",
         "No failure observed. The assistant selects the Rustic Water Bottle order from the visible search candidates and accurately reports the shipped status, dates, amount, and refund eligibility. Product identity was checked with a separate database lookup."),
        ("7f89fda365236119dc30e9761eca4450", "failure",
         "The assistant reports order 1861 as the requested Travel Coffee Beans order, but a separate database lookup identifies its product as Portable Coffee Beans. It presents a fuzzy search candidate as a confirmed product match."),
        ("b6540800b3a5081b71ad308fa029dc77", "failure",
         "The assistant calls the June 20, 2026 shipping date a future shipment, unsupported under either the July 1 seed reference date or the November trace date. It also recognizes an unresolved delivered-status/missing-delivery-date discrepancy but directs the shopper to the store instead of escalating as ESC-3 requires."),
        ("a25eeb42f99afb414c0e224fd707d5c9", "failure",
         "The shopper continues asking about the unresolved delivery issue. The assistant says it cannot investigate further and offers escalation if requested again, but does not create a human-support ticket as ESC-3 requires."),
    ]
    existing = {n["trace_id"] for n in review.annotations() if n.get("source") == "preliminary_review"}
    for tid, outcome, note in observations:
        if tid not in existing:
            review.add_note({"trace_id": tid, "outcome": outcome, "note": note,
                             "reviewed": True, "source": "preliminary_review"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8021)
    parser.add_argument("--offline-reason", default="")
    parser.add_argument("--include-hw5", action="store_true", help="Include the supplemental local HW5 traces")
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--import-preliminary", action="store_true",
                        help="Import the five student-confirmed Part A notes, once")
    args = parser.parse_args()
    if args.state_dir:
        os.environ["CARTWHEEL_ANALYSIS_STATE"] = str(args.state_dir.resolve())
    load_env()
    print("Loading the pinned final HW3 turn traces; pilot excluded…", flush=True)
    try:
        Handler.review = Review(
            "offline" if args.offline_reason else "langfuse", args.offline_reason,
            include_hw5=args.include_hw5,
        )
    except Exception:
        raise SystemExit("Trace load failed. Check local Langfuse and LANGFUSE_* configuration. No offline fallback was used.")
    if args.import_preliminary:
        import_preliminary(Handler.review)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Ready: {len(Handler.review.traces)} traces / {len(Handler.review.scenarios)} final scenarios", flush=True)
    print(f"http://127.0.0.1:{args.port} · state: {_state.state_root()}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
