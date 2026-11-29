"""Import safety checks use isolated state and never write live scores."""
from copy import deepcopy
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from analysis.helpers import _state
from analysis.review_app.approved_labels import apply_import, prepare_import
from analysis.review_app.server import Review


@pytest.fixture
def approved(tmp_path, monkeypatch):
    monkeypatch.setenv("CARTWHEEL_ANALYSIS_STATE", str(tmp_path))
    review = Review("offline", "Isolated import verification")
    ids = list(review.traces)[:6]
    notes = [review.add_note({"trace_id": tid, "note": "Retained human observation",
                             "outcome": "failure"}) for tid in ids[:3]]
    mode = review.save_mode({"name": "test_failure", "definition": "Test failure rule",
        "boundary": "Test boundary", "requirement_source": "RESP-2",
        "evaluator": "llm_judge", "status": "candidate", "positive_trace_ids": ids[:3],
        "negative_trace_ids": ids[3:], "annotation_ids": [n["id"] for n in notes],
        "negative_limitation": "", "revision_reason": "Isolated test fixture"})
    review.save_batch({"batch": "initial_random"})
    for pick in review.manifest()["picks"]:
        tid = pick["trace_id"]
        _state.append_jsonl(_state.state_path("provisional_label_reviews.jsonl"), {
            "trace_id": tid, "scenario_id": review.traces[tid]["meta"]["scenario_id"],
            "ts": "2026-11-29T00:00:00Z", "reviewer": "human",
            "status": "human_approved_pending_taxonomy_finalization",
            "approval_source": "Explicit test approval", "taxonomy_snapshot": [mode],
            "judgments": [{"mode": mode["name"], "label": int(tid in ids[:3]),
                           "comment": "Approved test evidence"}]})
    return review, mode


def test_import_uses_latest_correction_preserves_notes_and_is_idempotent(approved):
    review, mode = approved
    path = _state.state_path("provisional_label_reviews.jsonl")
    rows = _state.read_jsonl(path)
    row = next(r for r in rows if r["trace_id"] not in mode["positive_trace_ids"] + mode["negative_trace_ids"])
    correction = deepcopy(row)
    correction["ts"] = "2026-11-29T01:00:00Z"
    correction["judgments"][0].update(label=1, comment="Later human correction")
    _state.append_jsonl(path, correction)
    legacy = _state.state_path("labels", "unrelated_course_example.jsonl")
    legacy.parent.mkdir(parents=True, exist_ok=True)
    legacy.write_bytes(b"Preserved course example\n")
    before = _state.state_path("annotations.json").read_bytes()
    apply_import(review, prepare_import(review, "Human approved import"))
    assert _state.state_path("annotations.json").read_bytes() == before
    assert legacy.read_bytes() == b"Preserved course example\n"
    labels = review.labels()
    assert len(labels) == 15
    imported = next(l for l in labels if l["trace_id"] == row["trace_id"])
    assert imported["label"] == 1
    assert imported["comment"] == "Later human correction"
    assert imported["author"] == "human"
    assert len(_state.read_jsonl(path)) == len(rows) + 1
    plan = prepare_import(review, "Human approved import")
    assert plan["labels"] == [] and plan["skipped"] == 15
    apply_import(review, plan)
    assert len(_state.read_jsonl(_state.state_path("labels", mode["name"] + ".jsonl"))) == 15
    review.save_label({"trace_id": row["trace_id"], "mode": mode["name"],
                       "label": 0, "comment": "Later edit in the UI"})
    with pytest.raises(ValueError, match="reconcile explicitly"):
        prepare_import(review, "Do not overwrite UI corrections")


def test_incomplete_or_duplicate_approved_checklists_fail_before_writes(approved):
    review, _ = approved
    path = _state.state_path("provisional_label_reviews.jsonl")
    rows = _state.read_jsonl(path)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows[:-1]))
    with pytest.raises(ValueError, match="exactly the formal"):
        prepare_import(review, "Test approval")
    assert not _state.state_path("labels").exists()
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    invalid = deepcopy(rows[-1])
    invalid["judgments"] *= 2
    _state.append_jsonl(path, invalid)
    with pytest.raises(ValueError, match="exactly one judgment"):
        prepare_import(review, "Test approval")
    assert not _state.state_path("labels").exists()


def test_limited_evidence_needs_explicit_approval_and_documentation(approved):
    review, mode = approved
    limited = {**mode, "name": "limited_case", "status": "final",
               "positive_trace_ids": mode["positive_trace_ids"][:1],
               "revision_reason": "Documented student exception"}
    with pytest.raises(ValueError, match="explicit approval"):
        review.save_mode(limited)
    with pytest.raises(ValueError, match="explicit approval"):
        review.save_mode({**limited, "positive_limitation": "Only one observed"})
    with pytest.raises(ValueError, match="explicit approval"):
        review.save_mode({**limited, "limited_evidence_approved": True})
    saved = review.save_mode({**limited, "limited_evidence_approved": True,
                              "positive_limitation": "Student retains one observed example"})
    assert saved["limited_evidence_approved"] is True
    assert saved["positive_limitation"]


def test_bulk_sync_verifies_remote_values_and_does_not_duplicate(approved):
    review, _ = approved
    apply_import(review, prepare_import(review, "Test approval"))
    review.source = "langfuse"
    remote = {}
    def create_score(**kwargs):
        remote[kwargs["score_id"]] = SimpleNamespace(
            id=kwargs["score_id"], name=kwargs["name"], value=kwargs["value"],
            comment=kwargs["comment"], trace_id=kwargs["trace_id"])
    def get_scores(**kwargs):
        return SimpleNamespace(data=[s for s in remote.values() if s.trace_id == kwargs["trace_id"]])
    client = SimpleNamespace(create_score=create_score, flush=lambda: None,
        api=SimpleNamespace(score_v_2=SimpleNamespace(get=get_scores)))
    with patch("analysis.review_app.server.langfuse_io._client", return_value=client):
        result = review.sync_labels()
        assert result == {"synced": 15, "pending": 0, "total": 15}
        assert review.sync_labels() == result
        assert len(remote) == 15
        reads = 0
        def delayed_scores(**kwargs):
            nonlocal reads
            reads += 1
            return get_scores(**kwargs) if reads > 15 else SimpleNamespace(data=[])
        client.api.score_v_2.get = delayed_scores
        assert review.sync_labels() == result
        assert reads > 15  # Post-ingestion readback, not flush, confirms scores.
        client.api.score_v_2.get = lambda **kwargs: SimpleNamespace(data=[])
        with patch("analysis.review_app.server.time.sleep"):
            assert review.sync_labels()["pending"] == 15
