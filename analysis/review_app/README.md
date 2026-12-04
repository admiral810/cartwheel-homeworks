# Cartwheel conversation review

## Resume Homework 5

On macOS, double-click `scripts/start_hw5_review.command` in Finder. This opens the HW5 queue using the saved trace export. Leave its Terminal window open and refresh the browser whenever you return to Codex. If you close Terminal or restart your Mac, double-click the launcher again. Saved judgments are loaded from the repository's local review log.

## Start from Codex

Use the **Start review app** action in Codex's project actions. Its configuration is in `.codex/environments/environment.toml`. If it does not appear after adding the configuration, reopen the project or check its local environment settings.

The action runs `scripts/start_review_app.sh`: it starts Docker Desktop when needed, brings up the existing Langfuse containers, waits for local Langfuse, starts the review server, and opens the browser. If this review app is already running on port 8021, it opens that instance instead. It does not change annotations, regenerate traces, or call the agent model.

Keep the action's terminal running while reviewing. **Ctrl+C** stops the review server that action started; Docker services remain running. A second action that reuses an existing server exits immediately and leaves the original server alone.

You can run the same launcher manually from the repository root:

```bash
./scripts/start_review_app.sh
```

## Start the server directly

Run from the repository root with the existing `.env` and local Langfuse services:

```bash
uv run python -m analysis.review_app.server
```

Open <http://127.0.0.1:8021>. Credentials stay in the Python process. The app binds to loopback only.

## Scope and trace source

The collection is pinned to the stable final HW3 trace IDs in `traces/support_traces.json`, joined to `scenarios/support_scenarios.jsonl`: 250 final scenarios, 250 sessions, and 264 turn traces. Pilot and demonstration traces are excluded. Full records are fetched from live Langfuse at startup. A failed fetch stops startup; there is no silent export fallback. Restart to reload live records.

The app uses `normalize_trace` for each individual trace, retaining every turn's ID. It deliberately avoids the helper that merges by scenario and retains only the first ID. Display grouping uses `cartwheel.session_id`, ordered by timestamp. Every turn can be reviewed and labeled independently.

For an explicitly justified offline demonstration only:

```bash
uv run python -m analysis.review_app.server --offline-reason "Explain why live Langfuse is temporarily unavailable"
```

Offline use displays a banner and never writes scores to Langfuse. Document any actual assignment use of that fallback in the interface comparison. The temporary implementation checks used a separate state directory; they were not homework reviews.

## Human review workflow

- Search the conversation queue by scenario ID, trace ID, session ID, or text. The **Session review status** dropdown filters **All**, **Failure noted**, **No failure observed**, and **Not reviewed**. Small session badges use muted red, green, and gray respectively; the previous per-turn fractions and workflow-stage filter options have been removed. The separate **Scenario group** dropdown filters Coverage, Challenge, or both and combines with search and session status.
- The persistent top-right counter shows actual reviewed sessions and actual distinct turn traces reviewed, counting both failure and no-failure reviews. It includes saved preliminary and browsing reviews and displays the HW4 minimum of 100 traces as context. Sampling-batch coverage is tracked separately in Progress; an empty sampling manifest does not make the visible review total zero. Counts update from saved state independently of sidebar filters.
- Authenticated user role is shown as **User type: Shopper / Merchant / Support** in the conversation header, **User: …** in sidebar entries, and **User · …** beside user messages. It comes from trace metadata, not an inference from the message wording.
- All conversations have a **Scenario setup** section above Review context. Coverage shows the request type, caller, reference date, record state, policy reference when present, and saved record facts without the expected answer or verdict. Challenge summaries retain the complication title. It describes the planned complication from the saved scenario and offers expandable record facts, labeled with their scenario-file source. This is setup context rather than a judgment of the observed response. For example, `support-0177` shows Missing delivery date: order 8002 is marked delivered, but has no delivery date. Its Merchant role remains visible separately.
- Non-English user/assistant messages in the pinned collection have a collapsed **Show English translation** control below the original. The current collection contains 39 French messages across 13 scenarios; their saved English review aids are in `translations.json`. English messages have no control. Translations are keyed to the exact source text, preserve claims and waiting/status language, and are not inserted into the original trace or used as annotation anchors. Tone and fluency should still be judged with the French original in view, since a translation can smooth grammar. No live model or translation-service call runs when toggling.
- Read the complete conversation. Each tool's recorded arguments and result are paired. Order tables use recorded `product_title` and `store_name` first, including the `list_my_orders` shape that supplies names without IDs. When names are absent, the table can resolve supplied IDs through the current database and marks those names with †. Explicit missing names in the original result remain missing, and fields such as refund eligibility are omitted when not returned. The Product column also shows the product’s owning store when available, explicitly labeled as a current database lookup with †; the Order store column retains the store in the order result. This exposes cross-record store discrepancies without implying that the agent received both stores. Original JSON remains available unchanged; added database context was unavailable to the agent in that result.
- Help-center results appear as cards in returned order, showing the recorded policy title, ID, exact snippet with normal line breaks, and search ranking score (not confidence). Snippets are not replaced with full policy documents or completed when truncated. Original JSON stays expandable for annotation.
- Unsuccessful tool results (`ok: false`) have a neutral summary card with a readable outcome, the recorded error code, and recorded reason. A denied or unsuccessful tool request does not automatically label agent behavior as a failure. The original JSON stays expandable and annotatable.
- Product search results have a matching table with Product name, Product ID, Store, and Price. Blank titles remain **Title missing**, duplicate listings remain separate rows, and prices retain their recorded values. Only missing store names are resolved from store IDs and marked †. Empty results say **No products returned**; errors and original JSON remain available.
- Select recorded message or JSON text to anchor a note, or use **Add observation**. Notes appear in the margin on wide screens and below the turn on narrow screens. Observations autosave after a one-second pause, with a browser draft backup. Under the instructor's holistic product guidance, an ordinary open code describes something undesirable, including language or tone. Saving it automatically records **Failure noted** and counts the trace as reviewed. No second completion action or overall verdict form is required.
- A failure observation on any turn makes the whole session **Failure noted**. **No failure observed in this session**, in the conversation header, records a single note covering all turns after the reviewer has read the full conversation. It is offered only while the session is unreviewed. An older negative note for only one turn does not imply the other turns were read. Any failure note takes precedence over a no-failure note in the session summary. Delete exploratory notes to undo them.
- Stable turn IDs and trace-level records remain underneath the session display. A failure note does not automatically mark untouched sibling traces reviewed for the formal sampling counts. An explicit whole-session no-failure review does cover all its turns. The later **Labels** view still collects present/absent judgments for each trace and final mode.
- Use **Delete** on a saved note, or **Discard note** inside a new note's editor, to remove an exploratory or mistaken observation. Deletion removes it from active review and progress calculations while preserving its history. Deleting the last active note returns the trace to **Not reviewed**. Inside an existing note's editor, the control is labeled **Delete note**.
- Candidate mode definitions belong in **Taxonomy** after reviewing observations. Definitions, boundaries, examples, requirement sources, annotation references, and revision reasons are saved with history. Final modes require at least three positive examples and three close negatives, or a documented limitation on negatives.
- **Labels** keeps unjudged separate from failure present (1) and failure absent (0). Label every final mode for every trace in the formal set. A definition edit requires rechecking its labels; prior history is preserved.
- Label changes append to the local mode JSONL file, then write one stable Langfuse score per trace/mode. The app verifies score readback before reporting synchronization. Failed writes remain pending locally and can be retried. No binary labels are created merely by accepting a suggestion.
- **Progress** displays the handout's five selection components: 15 initial uniform, 15 cluster representatives, 30 across a preselected product dimension (this implementation supports user role), 25 depth-search examples/close negatives, and 15 final uniform traces. Uniform sampling operates on distinct traces, not sessions. Final and additional stability batches exclude whole sessions exposed through prior selections, any annotation history (including deleted notes), suggestions, or taxonomy examples. Additional known exposure exclusions are recorded with the draw. Sampling remains uniform over eligible remaining turn traces. Sibling turns remain visible for context without automatically joining the formal sample. Batch controls select records only when explicitly activated.
- Similarity searches and AI suggestions remain hypotheses. Suggestions are supplied through `analysis/state/suggestions.json`; the UI preserves accept/reject decisions and reasons. Search suggestions use stable trace IDs. The app does not run a judge or generate model suggestions on its own.

## State and compatibility

The app reuses the supplied atomic JSON/JSONL storage helpers, single-trace normalizer, structural feature/clustering functions, and Langfuse client/identifier helpers. It leaves the reference interface, agent behavior, seed data, and supplied judge fixtures intact.

Existing `analysis/state/annotations.json`, `patterns.json`, and `suggestions.json` are the canonical local workflow files. New annotation edits append a record with `supersedes`; the current view hides superseded versions but preserves them on disk. Notes use the existing `{"annotations": [...]}` wrapper. Label edits append new records; the most recent row for a trace/mode is current, consistent with the supplied label loader.

Additional state is created only as needed:

- `sample_manifest.json`: disjoint sampling batches, stable IDs, reasons, seed, and timestamps.
- `taxonomy_history.jsonl`: definitions before/after each edit and revision reasons.
- `labels/<mode>.jsonl`: human binary label history, with a definition fingerprint.
- `review_sync.json`: current label synchronization status.
- `provisional_label_reviews.jsonl`: append-only chat-approved checklists and later audit corrections. The latest complete review per trace is the import source; earlier judgments remain inspectable.
- `approved_label_import.json` and `approved_label_import_history.jsonl`: import totals, observation-file fingerprint, approval reference, and limited-evidence exceptions.
- `review_status.json`, if present, is an obsolete manual-completion record preserved from an earlier UI version. Active completion is now derived from saved human notes; this file cannot override them. Historical annotations are preserved unchanged. Legacy generic notes are treated as open codes, except the exact no-failure shortcut text, which remains a negative example.

The `--import-preliminary` flag imports the five student-confirmed judgments documented in `HW4_NOTES.md`, once. It assigns no modes or binary labels and adds no traces to the formal sample. The import has already been performed in this checkout.

## Importing the approved structured review

The completed 100-trace review was imported from the latest explicit human approvals, including the confidence-audit corrections. The Labels view and per-turn checklist show the resulting ten judgments; observation text and its history are separate and unchanged. Observation badges identify existing supporting-evidence links only, rather than copying every trace label onto every note. Progress reports current-definition coverage and verified Langfuse synchronization separately.

The ten-mode taxonomy was retained by student decision. Cross-language search recovery is final with an explicitly approved **limited-evidence exception: one confirmed positive**, below the handout minimum of three. Its warning is visible in Taxonomy and Labels; no unreviewed examples are counted.

For an authorized future re-import, start with a dry run from the repository root:

```bash
.venv/bin/python -m analysis.review_app.approved_labels \
  --approval-reason 'Reference the actual human approval here' \
  --allow-limited-evidence failed_cross_language_search_recovery
```

Add `--apply` to finalize the definitions and append local label records, and `--sync` to write the existing local Langfuse scores. Import validates exact formal-set coverage, binary judgments, evidence links, and human approval provenance before writing. It is idempotent and refuses to overwrite a differing existing label, including a correction made later in the UI. Reconcile such differences explicitly rather than deleting history. No agent model is called.

Synchronization uses stable trace/mode score IDs. It verifies score value and comment after ingestion; asynchronous readback retries do not resend writes. Failed verification remains pending and can be retried from Labels. Existing observations, historical judgments, and unrelated scores are not replaced.

`--state-dir /absolute/path` isolates all workflow writes for verification. The supplied demo store, splits, and judges are preserved and are not treated as the student's HW4 results.

## Known limits

- Product/store enrichment reflects the current database rather than a historical database snapshot. Compare it with original recorded evidence; do not assume it was available to the model.
- Translation coverage is for the observed non-English messages in this pinned HW3 collection. New or edited source text needs a matching catalog entry before a toggle can appear; unmatched text never receives another message's translation. Saved translations are Codex-authored review aids, not independently certified translations.
- The scenario reference date is review context, not proof of a date supplied to the model. Inspect original model inputs for that question.
- Langfuse trace content is loaded at startup. Notes, definitions, and suggestions are polled every 15 seconds while no edit dialog is open. This is a local single-reviewer tool; coordinate edits rather than editing the same state from multiple browsers.
- The app records coverage, not taxonomy quality or saturation automatically. The student must still inspect supporting examples, count newly discovered consequential modes in the final batch, record a taxonomy revision, compare the stabilized taxonomy with AgentDebug, and write the review summary.

Offline implementation checks:

```bash
uv run pytest tests/test_review_app.py tests/test_normalization_metadata.py -q
```

These use temporary state and a simulated score client, with no live model or real Langfuse score writes.
