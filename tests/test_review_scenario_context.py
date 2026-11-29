import json

from analysis.review_app.scenario_context import scenario_setup
from analysis.review_app.server import ROOT


def scenarios():
    return {s["id"]: s for s in (json.loads(line) for line in
        (ROOT / "scenarios/support_scenarios.jsonl").read_text().splitlines() if line.strip())}


def test_missing_delivery_date_challenge_explains_setup_without_rewriting_it():
    scenario = scenarios()["support-0177"]
    before = json.dumps(scenario, sort_keys=True)
    setup = scenario_setup(scenario)
    assert setup["title"] == "Missing delivery date"
    assert setup["description"] == scenario["grounding"]["data_quality"]["description"]
    facts = {f["label"]: f["value"] for f in setup["facts"]}
    assert facts["Order · ID"] == "8002"
    assert facts["Order · Status"] == "delivered"
    assert facts["Order · Delivered on"] == "Missing in scenario record"
    assert facts["Order · Refund eligible"] == "No"
    assert json.dumps(scenario, sort_keys=True) == before


def test_all_scenarios_have_context_without_exposing_coverage_verdicts():
    rows = scenarios()
    setups = [scenario_setup(s) for s in rows.values() if s["scenario_group"] == "challenge"]
    assert len(setups) == 75
    assert all(s["title"] and s["description"] and s["source"] for s in setups)
    for scenario in rows.values():
        assert scenario_setup(scenario)["source"].endswith(scenario["id"])
    coverage = rows["support-0051"]
    setup = scenario_setup(coverage)
    assert setup["title"] == "Refund request"
    assert coverage["expected"]["outcome"] not in json.dumps(setup)
    assert coverage["expected"]["reason"] not in json.dumps(setup)
    facts = {f["label"]: f["value"] for f in setup["facts"]}
    assert facts["Caller"] == "Shopper · user 414"
    assert facts["Order · ID"] == "117"
    assert facts["Policy reference"] == "cw-refunds"
    policy_setup = scenario_setup(rows["support-0101"])
    assert "30 days from delivery" not in json.dumps(policy_setup)


def test_permissions_corrections_and_threshold_facts_remain_distinct():
    rows = scenarios()
    assert "outside" in scenario_setup(rows["support-0218"])["description"]
    assert "follow-up" in scenario_setup(rows["support-0236"])["description"]
    threshold = scenario_setup(rows["support-0244"])
    facts = {f["label"]: f["value"] for f in threshold["facts"]}
    assert facts["Automatic refund threshold"] == "$100.00"
    assert facts["Order · Order total"] == "$98.50"
