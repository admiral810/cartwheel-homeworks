"""Offline persistence and identity checks for the HW4 review app.

All writes use temporary state. The score client is simulated; these checks
never create labels in the real Langfuse project or call a model.
"""
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from analysis.helpers import _state
from analysis.review_app.server import Review, current_notes, import_preliminary, mode_version


@pytest.fixture
def review(tmp_path, monkeypatch):
    monkeypatch.setenv("CARTWHEEL_ANALYSIS_STATE", str(tmp_path))
    return Review("offline", "Temporary automated verification")


def final_mode(review):
    ids = list(review.traces)[:6]
    notes = [review.add_note({"trace_id": tid, "note": "Temporary test observation",
                            "outcome": "failure", "reviewed": True}) for tid in ids[:3]]
    return review.save_mode({"name": "temporary_check", "definition": "A test-only binary rule",
        "boundary": "Test-only boundary", "requirement_source": "RESP-2", "evaluator": "code",
        "status": "final", "positive_trace_ids": ids[:3], "negative_trace_ids": ids[3:],
        "annotation_ids": [n["id"] for n in notes], "revision_reason": "Temporary test fixture"})


def test_scope_and_session_identity(review):
    document = review.document()
    assert document["scenario_count"] == len(document["sessions"]) == 250
    assert len({t["id"] for t in document["traces"]}) == 264
    ids = document["sessions"]["7673ec1c-d744-4ff4-b3b7-279db9d3b6f3"]
    assert ids == ["b6540800b3a5081b71ad308fa029dc77", "a25eeb42f99afb414c0e224fd707d5c9"]
    assert all(t["meta"]["scenario_id"].startswith("support-") for t in document["traces"])
    assert all(t["system_messages"] for t in document["traces"])
    assert review.enrichment["products"]["534"]["title"] == "Portable Coffee Beans"
    assert not review.manifest()["picks"]


def test_note_autosave_and_edits_keep_history(review):
    tid = next(iter(review.traces))
    first = review.add_note({"trace_id": tid, "note": "Draft observation", "outcome": "failure"})
    assert not first["reviewed"]
    second = review.add_note({"trace_id": tid, "note": "Finished observation", "outcome": "failure",
                              "reviewed": True, "supersedes": first["id"]})
    assert len(review.annotations()) == 2
    assert current_notes(review.annotations()) == [second]
    with pytest.raises(ValueError, match="changed elsewhere"):
        review.add_note({"trace_id": tid, "note": "Stale edit", "outcome": "failure", "supersedes": first["id"]})


def test_preliminary_import_is_idempotent_and_not_a_formal_sample(review):
    import_preliminary(review)
    import_preliminary(review)
    assert len(review.annotations()) == 5
    assert sum(n["outcome"] == "failure" for n in review.annotations()) == 3
    assert all(n["reviewed"] for n in review.annotations())
    assert review.manifest()["picks"] == []
    assert review.patterns() == {"modes": []}


def test_existing_observation_history_is_preserved(review):
    tid = next(iter(review.traces))
    concern = review.add_note({"trace_id": tid, "note": "The phrasing feels robotic",
                               "outcome": "note", "reviewed": True})
    assert concern["reviewed"] is False
    conclusion = review.add_note({"trace_id": tid, "note": "Status is accurate; no failure observed",
                                  "outcome": "no_failure", "reviewed": True})
    additional = review.add_note({"trace_id": tid, "note": "The closing is generic too",
                                  "outcome": "note", "reviewed": False})
    active = review.document()["annotations"]
    assert active == [concern, conclusion, additional]
    assert [n["outcome"] for n in active if n["reviewed"]] == ["no_failure"]


def test_changing_conclusion_preserves_independent_observations(review):
    tid = next(iter(review.traces))
    observation = review.add_note({"trace_id": tid, "note": "Style concern",
                                   "outcome": "note"})
    prior = review.add_note({"trace_id": tid, "note": "Initial conclusion",
                            "outcome": "no_failure", "reviewed": True})
    revised = review.add_note({"trace_id": tid, "note": "Found a wrong-product claim",
                              "outcome": "failure", "reviewed": True, "supersedes": prior["id"]})
    assert review.document()["annotations"] == [observation, revised]
    assert len(review.annotations()) == 3


def test_saved_open_code_automatically_records_failure_and_review(review):
    tid = next(iter(review.traces))
    assert review.review_status()[tid] == {"reviewed": False, "state": "unreviewed"}
    # Old manual overrides must not keep a saved observation unreviewed.
    _state.write_json(_state.state_path("review_status.json"), {tid: {"reviewed": False}})
    note = review.add_note({"trace_id": tid, "note": "The wording feels robotic", "outcome": "note"})
    assert review.review_status()[tid] == {"reviewed": True, "state": "failure_noted"}
    assert review.annotations() == [note]  # No duplicate conclusion/completion record.
    review.delete_note({"id": note["id"]})
    assert review.review_status()[tid] == {"reviewed": False, "state": "unreviewed"}


def test_no_failure_notes_and_ordinary_observations_have_distinct_states(review):
    tid = next(iter(review.traces))
    negative = review.add_note({"trace_id": tid, "note": "No failure observed.", "outcome": "note"})
    assert review.review_status()[tid] == {"reviewed": True, "state": "no_failure"}
    observation = review.add_note({"trace_id": tid, "note": "The closing sounds corny", "outcome": "failure"})
    assert review.review_status()[tid] == {"reviewed": True, "state": "failure_noted"}
    review.delete_note({"id": observation["id"]})
    assert review.review_status()[tid]["state"] == "no_failure"
    review.delete_note({"id": negative["id"]})
    assert review.review_status()[tid]["state"] == "unreviewed"


def test_editing_legacy_notes_retains_review_and_deletion_resets_it(review):
    import_preliminary(review)
    old = review.document()["annotations"][0]
    tid = old["trace_id"]
    assert review.review_status()[tid]["reviewed"] is True
    edited = review.add_note({"trace_id": tid, "note": "Reworded failure observation",
                              "outcome": "failure", "supersedes": old["id"]})
    assert review.review_status()[tid]["state"] == "failure_noted"
    review.delete_note({"id": edited["id"]})
    assert review.review_status()[tid]["reviewed"] is False
    review.add_note({"trace_id": tid, "note": "Another product failure", "outcome": "failure"})
    assert review.review_status()[tid]["reviewed"] is True


def test_session_failure_status_preserves_individual_trace_review_identity(review):
    sid = "7673ec1c-d744-4ff4-b3b7-279db9d3b6f3"
    first, second = review.session_groups()[sid]
    assert review.session_status()[sid] == "unreviewed"
    note = review.add_note({"trace_id": first, "outcome": "failure", "note": "Unnecessary phone-call language"})
    assert review.session_status()[sid] == "failure_noted"
    assert review.review_status()[first]["reviewed"] is True
    assert review.review_status()[second]["reviewed"] is False
    review.delete_note({"id": note["id"]})
    assert review.session_status()[sid] == "unreviewed"


def test_explicit_session_negative_covers_all_turns_and_failure_takes_precedence(review):
    sid = "7673ec1c-d744-4ff4-b3b7-279db9d3b6f3"
    first, second = review.session_groups()[sid]
    review.add_note({"trace_id": first, "outcome": "no_failure", "note": "First turn looked fine"})
    assert review.session_status()[sid] == "unreviewed"  # A partial negative is not a full-session review.
    negative = review.add_note({"trace_id": first, "outcome": "no_failure", "scope": "session",
                                "note": "No failure observed across the complete conversation."})
    assert negative["session_id"] == sid
    assert review.session_status()[sid] == "no_failure"
    assert all(review.review_status()[tid]["reviewed"] for tid in (first, second))
    failure = review.add_note({"trace_id": second, "outcome": "failure", "note": "Missed escalation"})
    assert review.session_status()[sid] == "failure_noted"
    review.delete_note({"id": failure["id"]})
    assert review.session_status()[sid] == "no_failure"
    review.delete_note({"id": negative["id"]})
    assert review.session_status()[sid] == "unreviewed"


def test_deleting_completed_note_clears_review_status_and_preserves_edit_history(review):
    tid = next(iter(review.traces))
    first = review.add_note({"trace_id": tid, "note": "Exploring the button",
                            "outcome": "no_failure", "reviewed": True})
    edited = review.add_note({"trace_id": tid, "note": "Edited exploratory note",
                             "outcome": "no_failure", "reviewed": True, "supersedes": first["id"]})
    review.delete_note({"id": edited["id"]})
    assert review.document()["annotations"] == []
    history = review.annotations()
    assert len(history) == 3
    assert history[0]["note"] == "Exploring the button"
    assert history[-1]["deleted"] is True
    # The older version must not reappear when its successor is deleted.
    assert not current_notes(history)
    with pytest.raises(ValueError, match="edited or deleted"):
        review.delete_note({"id": edited["id"]})


def test_deleting_one_note_preserves_other_judgments_and_does_not_reimport(review):
    import_preliminary(review)
    original = review.document()["annotations"][0]
    extra = review.add_note({"trace_id": original["trace_id"], "note": "Exploration",
                             "outcome": "no_failure", "reviewed": True})
    review.delete_note({"id": extra["id"]})
    assert original in review.document()["annotations"]
    review.delete_note({"id": original["id"]})
    import_preliminary(review)
    assert not any(n["trace_id"] == original["trace_id"] for n in review.document()["annotations"])


def test_batches_are_disjoint_and_role_dimension_explicit(review):
    review.save_batch({"batch": "initial_random"})
    review.save_batch({"batch": "cluster"})
    with pytest.raises(ValueError, match="preselected"):
        review.save_batch({"batch": "dimension", "dimension": "outcome"})
    review.save_batch({"batch": "dimension", "dimension": "role"})
    picks = review.manifest()["picks"]
    assert len(picks) == len({p["trace_id"] for p in picks}) == 60
    role_counts = {}
    for p in picks:
        if p["batch"] == "dimension":
            role = review.traces[p["trace_id"]]["meta"]["role"]
            role_counts[role] = role_counts.get(role, 0) + 1
    assert role_counts == {"shopper": 10, "merchant": 10, "support": 10}
    with pytest.raises(ValueError, match="already exists"):
        review.save_batch({"batch": "initial_random"})
    with pytest.raises(ValueError, match="two batches"):
        review.save_batch({"batch": "depth", "trace_ids": [picks[0]["trace_id"]], "reason": "Test search"})


def test_final_random_excludes_previously_exposed_sessions(review, monkeypatch):
    sibling_ids = review.session_groups()["7673ec1c-d744-4ff4-b3b7-279db9d3b6f3"]
    note = review.add_note({"trace_id": sibling_ids[0], "note": "Temporary observation", "outcome": "failure"})
    review.delete_note({"id": note["id"]})
    review.save_batch({"batch": "initial_random"})
    previous = {p["trace_id"] for p in review.manifest()["picks"]}
    suggested = next(tid for tid in review.traces if tid not in previous and tid not in sibling_ids)
    _state.write_json(_state.state_path("suggestions.json"), [{"id": "temporary", "trace_id": suggested}])
    _state.write_json(_state.state_path("patterns.json"), {"modes": [{"status": "final"} for _ in range(5)]})
    captured = []
    def choose(pool, count, *args):
        captured.extend(pool)
        return [{"trace_id": t["id"], "reason": "Temporary selection"} for t in pool[:count]]
    monkeypatch.setattr("analysis.review_app.server.selection.select", choose)
    review.save_batch({"batch": "final_random", "exclude_scenario_ids": ["support-0203", "support-0205"]})
    exposed = previous | set(sibling_ids) | {suggested}
    exposed_sessions = {review.traces[tid]["meta"].get("session_id") or tid for tid in exposed}
    assert captured
    assert all((t["meta"].get("session_id") or t["id"]) not in exposed_sessions for t in captured)
    assert all(t["meta"]["scenario_id"] not in {"support-0203", "support-0205"} for t in captured)
    assert len(review.manifest()["picks"]) == 30


def test_labels_keep_history_and_definition_changes_require_recheck(review):
    mode = final_mode(review)
    review.save_batch({"batch": "initial_random"})
    tid = review.manifest()["picks"][0]["trace_id"]
    result = review.save_label({"trace_id": tid, "mode": mode["name"], "label": 1, "comment": "Test evidence"})
    assert result["status"] == "local_only"
    review.save_label({"trace_id": tid, "mode": mode["name"], "label": 0, "comment": "Corrected test judgment"})
    assert review.labels()[0]["label"] == 0
    assert len(_state.read_jsonl(_state.state_path("labels", "temporary_check.jsonl"))) == 2
    old_version = review.labels()[0]["mode_version"]
    revised = review.save_mode({**mode, "definition": "Revised test binary rule", "revision_reason": "Test revision"})
    assert old_version != mode_version(revised)
    assert len(_state.read_jsonl(_state.state_path("taxonomy_history.jsonl"))) == 2


def test_failed_sync_is_pending_and_retry_uses_one_stable_score_id(review):
    mode = final_mode(review)
    review.save_batch({"batch": "initial_random"})
    tid = review.manifest()["picks"][0]["trace_id"]
    review.source = "langfuse"
    with patch("analysis.review_app.server.langfuse_io._client", side_effect=RuntimeError("Simulated failure")):
        result = review.save_label({"trace_id": tid, "mode": mode["name"], "label": 1, "comment": "Test evidence"})
    assert result["status"] == "pending"
    assert len(review.labels()) == 1
    scores = {}
    def create_score(**kwargs):
        scores[kwargs["score_id"]] = SimpleNamespace(id=kwargs["score_id"], name=kwargs["name"],
            value=kwargs["value"], comment=kwargs["comment"])
    client = SimpleNamespace(create_score=create_score, flush=lambda: None,
        api=SimpleNamespace(score_v_2=SimpleNamespace(get=lambda **kwargs: SimpleNamespace(data=list(scores.values())))))
    with patch("analysis.review_app.server.langfuse_io._client", return_value=client):
        assert review.sync_label(review.labels()[0])["status"] == "synced"
        assert review.sync_label(review.labels()[0])["status"] == "synced"
        assert len(scores) == 1
        review.save_label({"trace_id": tid, "mode": mode["name"], "label": 0, "comment": "Revised evidence"})
        assert len(scores) == 1
        assert next(iter(scores.values())).value == 0


def test_suggestion_rejection_retains_evidence_and_reason(review):
    tid = next(iter(review.traces))
    suggestion = {"id": "test-suggestion", "trace_id": tid, "quote": "Test quotation", "mode": "temporary_check"}
    _state.write_json(_state.state_path("suggestions.json"), [suggestion])
    review.decide_suggestion({"id": "test-suggestion", "decision": "rejected", "reason": "Outside the definition"})
    saved = review.suggestions()[0]
    assert saved["quote"] == suggestion["quote"]
    assert saved["status"] == "rejected"
    assert saved["decision_reason"] == "Outside the definition"
    assert not review.annotations()
