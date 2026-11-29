"""Translation visibility and source integrity, without network/model calls."""
import json
from pathlib import Path

from analysis.helpers.normalization import normalize_trace
from analysis.review_app.server import ROOT
from analysis.review_app.translations import translation_for_text, translations_for_trace


def traces():
    return [normalize_trace(raw) for raw in json.loads(
        (ROOT / "traces/support_traces.json").read_text())["traces"]]


def test_current_french_collection_has_translations_without_modifying_originals():
    found = 0
    scenarios = set()
    for trace in traces():
        original = json.dumps(trace, ensure_ascii=False, sort_keys=True)
        translated = translations_for_trace(trace)
        assert json.dumps(trace, ensure_ascii=False, sort_keys=True) == original
        for idx, item in translated.items():
            assert trace["trace"][int(idx)]["role"] in ("user", "assistant")
            assert item["source_language"] == "fr"
            assert item["english"].strip()
            found += 1
            scenarios.add(trace["meta"]["scenario_id"])
    assert found == 39
    assert len(scenarios) == 13


def test_english_messages_do_not_have_translation_controls():
    records = traces()
    for scenario in ("support-0001", "support-0003", "support-0009", "support-0041"):
        trace = next(t for t in records if t["meta"]["scenario_id"] == scenario)
        assert translations_for_trace(trace) == {}


def test_changed_or_unrecognized_text_does_not_reuse_an_unrelated_translation():
    source = "J'aimerais connaître le statut de ma commande d'huile d'olive Everyday que j'ai passée chez Golden Hour Coffee."
    assert translation_for_text(source)["english"].startswith("I'd like to know")
    assert translation_for_text(source.replace("Everyday", "Other")) is None
    assert translation_for_text("My order includes French olive oil.") is None


def test_language_is_handled_per_message_in_a_mixed_language_conversation():
    source = "J'aimerais connaître le statut de ma commande d'huile d'olive Everyday que j'ai passée chez Golden Hour Coffee."
    mixed = {"trace": [{"role": "user", "text": source},
                       {"role": "assistant", "text": "Your order has not shipped yet."}]}
    assert set(translations_for_trace(mixed)) == {"0"}


def test_translation_preserves_the_awkward_status_and_waiting_language():
    trace = next(t for t in traces() if t["meta"]["scenario_id"] == "support-0021")
    translated = translations_for_trace(trace)
    assert set(translated) == {"0", "1", "4"}
    assert "One moment, please." in translated["1"]["english"]
    assert 'currently "placed."' in translated["4"]["english"]
    assert "hasn't shipped yet" in translated["4"]["english"]
