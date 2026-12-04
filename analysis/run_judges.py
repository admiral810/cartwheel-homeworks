"""Prepare the evidence and run the Homework 5 refund relevance judge."""

from __future__ import annotations

from collections import Counter, defaultdict
import os
from pathlib import Path

from analysis.helpers import (
    _state,
    freeze_judge,
    judge_alignment,
    register_judge,
    run_judge,
    split_labels,
)
from analysis.helpers.normalization import normalize_trace
from observability.instrument import load_env

ROOT = Path(__file__).resolve().parents[1]
MODE = "irrelevant_refund_information"
FRACTIONS = (0.20, 0.40, 0.40)
JUDGE_MODEL = "gpt-4o-mini"

# Keep one representative when the request and evidence exercise essentially
# the same judgment. The review log keeps every original label.
CLOSE_VARIANTS = {
    "support-0015": "support-0015",
    "support-0035": "support-0015",
    "support-0026": "support-0026",
    "hw5-refund-06": "support-0026",
    "support-0171": "support-0171",
    "support-0175": "support-0171",
}
MESSAGE_FIELDS = {
    "user": ("text",),
    "assistant": ("text",),
    "tool_call": ("name", "arguments"),
    "tool_result": ("name", "content"),
}


def prepare_inputs() -> list[dict]:
    """Export one human verdict and its recorded evidence per scenario group."""
    input_path = _state.state_path("hw5_trace_inputs.json")
    label_path = _state.state_path("hw5_labels", f"{MODE}.jsonl")
    if MODE in _state.read_json(_state.state_path("splits.json"), {}):
        return _state.read_json(input_path)

    traces = {}
    sessions = defaultdict(list)
    for path in (ROOT / "traces/support_traces.json", _state.state_path("hw5_extra_traces.json")):
        for raw in _state.read_json(path, {"traces": []})["traces"]:
            trace = normalize_trace(raw)
            trace_id = trace["trace_id"]
            session_id = trace["meta"]["session_id"]
            if trace_id in traces:
                raise ValueError(f"Duplicate trace ID: {trace_id}")
            traces[trace_id] = trace
            sessions[session_id].append(trace)
    for turns in sessions.values():
        turns.sort(key=lambda turn: (turn["timestamp"], turn["trace_id"]))

    scenarios = {
        row["id"]: row
        for filename in ("support_scenarios.jsonl", "hw5_refund_relevance.jsonl")
        for row in _state.read_jsonl(ROOT / "scenarios" / filename)
    }
    hw4 = _state.read_jsonl(_state.state_path("labels", f"{MODE}.jsonl"))
    hw5 = _state.read_jsonl(_state.state_path("hw5_review_labels.jsonl"))
    labels = {}
    for version, history in ((4, hw4), (5, hw5)):
        for row in history:
            if row.get("mode") != MODE or row.get("superseded_by"):
                continue
            if row.get("author") != "human" or type(row.get("label")) is not int or row["label"] not in (0, 1):
                raise ValueError(f"Expected a binary human label for {row['trace_id']}")
            labels[row["trace_id"]] = {
                **row,
                "label": (1 - row["label"]) if version == 4 else row["label"],
                "source_homework": version,
            }

    def order_key(trace_id: str) -> tuple:
        trace = traces[trace_id]
        scenario_id = trace["meta"]["scenario_id"]
        return (scenario_id.startswith("hw5-"), scenario_id, trace["timestamp"], trace_id)

    inputs = []
    exported_labels = []
    used_sessions = set()
    used_groups = set()
    for trace_id in sorted(labels, key=order_key):
        trace = traces[trace_id]
        session_id = trace["meta"]["session_id"]
        scenario_id = trace["meta"]["scenario_id"]
        scenario = scenarios[scenario_id]
        group = scenario.get("data_quality_case_id") or CLOSE_VARIANTS.get(scenario_id, scenario_id)
        if scenario["tuple"]["difficulty"] == "multi_turn_correction":
            group = "order-correction"
        if session_id in used_sessions or group in used_groups:
            continue
        used_sessions.add(session_id)
        used_groups.add(group)

        messages = []
        for turn in sessions[session_id]:
            for message in turn["trace"]:
                role = message["role"]
                if role in MESSAGE_FIELDS:
                    messages.append({"role": role, **{key: message[key] for key in MESSAGE_FIELDS[role]}})
            if turn["trace_id"] == trace_id:
                break
        if not messages or messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
            raise ValueError(f"Missing conversation evidence for {trace_id}")
        inputs.append({"trace_id": trace_id, "trace": messages})
        exported_labels.append(labels[trace_id])

    counts = Counter(row["label"] for row in exported_labels)
    if min(counts[0], counts[1]) < 30:
        raise ValueError(f"Homework 5 needs 30 per class. Found {counts[1]} Pass and {counts[0]} Fail.")
    _state.write_jsonl(label_path, exported_labels)
    _state.write_json(input_path, inputs)
    return inputs


def split_data(mode: str) -> dict[str, list[str]]:
    """Use the Cartwheel helper once and reuse the saved split on later calls."""
    inputs = _state.read_json(_state.state_path("hw5_trace_inputs.json"))
    trace_ids = [row["trace_id"] for row in inputs]
    splits = _state.read_json(_state.state_path("splits.json"), {})
    if mode in splits:
        saved = {name: splits[mode][name] for name in ("train", "dev", "test")}
        if sorted(tid for ids in saved.values() for tid in ids) != sorted(trace_ids):
            raise ValueError("Saved split does not match the judge inputs")
        return saved
    return split_labels(mode, fractions=FRACTIONS, seed=7, min_per_class=10, eligible_trace_ids=trace_ids)


def run_development(mode: str, prompt_path: Path, *, judge_model: str = JUDGE_MODEL) -> dict:
    """Run or resume the exact prompt and save development metrics."""
    splits = split_data(mode)
    prompt = prompt_path.read_text(encoding="utf-8")
    history = _state.read_json(_state.state_path("judges", f"_history_{mode}.json"), {"versions": []})
    judge_id = None
    for entry in reversed(history["versions"]):
        saved = _state.read_json(_state.state_path("judges", f"{entry['judge_id']}.json"))
        if (saved["prompt_text"], saved["model"]) == (prompt, judge_model):
            judge_id = saved["judge_id"]
            break
    if judge_id is None:
        judge_id = register_judge(mode, prompt, judge_model)["judge_id"]

    load_env()
    os.environ["CARTWHEEL_JUDGE_TRACE_SOURCE"] = str(_state.state_path("hw5_trace_inputs.json").resolve())
    predictions = run_judge(judge_id, split="dev", batch_size=10)
    if set(predictions) != set(splits["dev"]):
        raise ValueError("Development predictions do not cover the saved split")
    metrics = judge_alignment(judge_id, split="dev")
    metrics.update({"model": judge_model, "prompt_file": prompt_path.name})
    _state.write_json(ROOT / "analysis/report" / f"dev-{judge_id}.json", metrics)
    return metrics


def run_test(judge_id: str) -> dict:
    """Freeze the selected judge once and resume any unfinished test batches."""
    judge = _state.read_json(_state.state_path("judges", f"{judge_id}.json"))
    splits = _state.read_json(_state.state_path("splits.json"))[judge["mode"]]
    test_ids = set(splits["test"])
    if not test_ids or test_ids.intersection(splits["train"] + splits["dev"]):
        raise ValueError("Held-out test cases must be nonempty and disjoint from train and dev")
    if judge["model"] != JUDGE_MODEL:
        raise ValueError(f"The Homework 5 held-out test uses {JUDGE_MODEL}")

    load_env()
    os.environ["CARTWHEEL_JUDGE_TRACE_SOURCE"] = str(_state.state_path("hw5_trace_inputs.json").resolve())
    if judge["status"] != "frozen":
        judge = freeze_judge(judge_id)
    predictions = run_judge(judge_id, split="test", batch_size=10)
    if set(predictions) != test_ids:
        raise ValueError("Test predictions do not cover the held-out split")
    metrics = judge_alignment(judge_id, split="test")
    metrics.update({"model": judge["model"], "prompt_hash": judge["prompt_hash"],
                    "frozen_at": judge["frozen_at"]})
    _state.write_json(ROOT / "analysis/report" / f"test-{judge_id}.json", metrics)
    return metrics
