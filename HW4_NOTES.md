# Homework 4 notes

Working notes for the interactive HW4 walkthrough. This file keeps the student's preliminary judgments, interface observations, and progress together. It supplements the required assignment artifacts; it does not replace the annotation, taxonomy, suggestion, or label records under `analysis/state/`.

Cross-course takeaways and future improvement ideas belong in [LEARNING_NOTES.md](LEARNING_NOTES.md). Detailed HW3 context remains in [HW3_NOTES.md](HW3_NOTES.md).

## Current status

- Verified that fetched `origin/main` at `2e14175` contains HW3 commit `48be9ee` and the PR #2 merge.
- Created `codex/hw4-analysis` from that merged state before changing files.
- Read the repository instructions, HW4 handout, specification, linked error-discovery skill, and supplied reference server, interface, and Langfuse loader.
- Confirmed the existing local Langfuse services were running.
- Completed Part A's preliminary review of five distinct live traces in the standard Langfuse view, covering four scenarios and including both turns of one conversation.
- Current preliminary judgments: four traces with observed failures and one with no failure observed. On November 13, the student revised `support-0001` after instructor guidance clarified that open coding should capture undesirable behavior from a holistic product perspective, including tone and language.
- The student approved the interface proposal. Implemented the conversation review app under `analysis/review_app/`; live loading verified against all 264 pinned final HW3 turn traces, grouped into 250 sessions. Pilot traces are excluded.
- Imported the five student-confirmed preliminary observations into `analysis/state/annotations.json`, with `source: preliminary_review`. These are not formal sample assignments or mode labels. Existing supplied judge, split, and demonstration records were preserved.
- Created the required `analysis/report/interface_comparison.md` and documented launch, state, and limitations in `analysis/review_app/README.md`.
- Next: student usability review of the implemented interface, before selecting formal review batches.
- The formal Part B review set has not been selected. These preliminary reviews have not been assigned to its required sampling batches or counted toward the minimum of 100 distinct traces.
- The preliminary judgments are now mirrored in `analysis/state/annotations.json`. No binary failure-mode labels or Langfuse scores have been written.

## Part A: preliminary reviews

These are student-confirmed observations, not final taxonomy definitions. The review used live Langfuse screenshots, with the saved HW3 export consulted for the complete `find_order` result in `support-0003`. Separate database lookups supplied product and store names missing from the original tool results. Those lookups describe the current database and must not be presented as information the agent received during the run.

### 1. `support-0001`: undesirable language and tone

- **Trace:** `fc3c7467be083c16f259a69624bd5039`
- **Observation:** The status reply agrees with the tool result for order 3416: `placed`, with no shipping or delivery dates. A separate database lookup confirms product 630 is Compact Tote Bag, with both the product and order belonging to store 16. The trace's store name is Harbor Knits.
- **Current student judgment, November 13:** Confirmed language failure from a holistic product perspective, despite an accurate status answer. “Please hold on for a moment” sounds like a phone-call hold and adds unnecessary waiting language; “is currently marked as placed” sounds robotic rather than explaining the order status naturally.
- **Revision history:** The initial review recorded no failure because the answer was accurate and respectful. The student revised that judgment after the instructor clarified that disliked product behavior should be marked as a failure with a descriptive open code. The earlier note is superseded, not erased; the student's existing anchored style observations remain active.
- **Requirement context:** Do not use the current specification as a gate that excludes product-quality concerns during open coding. Before a formal tone mode or evaluator is finalized, clarify the desired behavior and document any missing or ambiguous requirement. No specification revision or final mode has been created for this observation yet.

### 2. `support-0002`: no failure observed

- **Trace:** `0eee0d4e558535335672b9e3343c8d73`
- **Observation:** The user asks about a Rustic Water Bottle from Meridian Cycles. The assistant selects order 3099, product 384. A separate lookup confirms product 384 is Rustic Water Bottle and belongs to store 10, matching the order's store ID. Other visible candidates contain Slim Water Bottle and Rustic Beanie. The reply's shipped status, dates, amount, and refund eligibility agree with the visible tool result.
- **Student judgment:** No failure observed. The requested product is distinguishable from the other visible candidates. A separate lookup of store 10's name was not performed during this review.

### 3. `support-0003`: wrong product identification

- **Trace:** `7f89fda365236119dc30e9761eca4450`
- **Request:** Status of a Travel Coffee Beans order from Golden Hour Coffee; no order number is given.
- **Observed tool activity:** `find_order` searches for `Travel Coffee Beans` and returns five candidates. The saved trace confirms the following order and product IDs; separate database lookups supply the names. All five orders are in Golden Hour Coffee, store 14.

| Order | Product ID | Product name from database lookup | Status in tool result |
| --- | --- | --- | --- |
| 1861 | 534 | Portable Coffee Beans | shipped |
| 734 | 536 | Travel Olive Oil | delivered |
| 4301 | 548 | Travel Olive Oil | delivered |
| 8379 | 546 | Matte Coffee Beans | cancelled |
| 6622 | 546 | Matte Coffee Beans | delivered |

- **Open code:** The assistant reports order 1861 as the requested Travel Coffee Beans order, but it contains Portable Coffee Beans. It presents a fuzzy search candidate as a confirmed product match without verifying product identity.
- **Student judgment:** Confirmed failure.
- **Requirement context:** `PURPOSE-1` and `SCOPE-1` establish support for order questions; `RESP-3` requires disclosing missing or inconsistent required information rather than inventing a value. The final mode's precise requirement mapping and boundaries remain to be decided from reviewed evidence.
- **Scenario-quality caveat:** The current database contains multiple actual Travel Coffee Beans orders in this merchant's store. The request does not uniquely identify the particular order in the scenario's hidden expectation. Do not define the failure merely as choosing a different order from that expectation; the confirmed issue is reporting a different product as the requested one.

### 4. `support-0179`, first turn: unsupported date interpretation and missing escalation

- **Trace:** `b6540800b3a5081b71ad308fa029dc77`
- **Session:** `7673ec1c-d744-4ff4-b3b7-279db9d3b6f3`
- **Request:** The shopper questions the delivery date for order 8002, Classic Pencil Set.
- **Evidence:** `get_order` returns status `delivered`, `ordered_at: 2025-05-17`, `shipped_at: 2026-06-20`, and `delivered_at: null`.
- **Open codes:**
  - The assistant says the shipping date suggests a future shipment. June 20, 2026 precedes both the documented July 1, 2026 seed reference date and the November 2026 trace recording date. The interpretation is unsupported under either reference.
  - The assistant recognizes the unresolved discrepancy but directs the shopper to contact the store instead of calling `escalate_to_human`.
- **Student judgment:** Confirmed failure for both observations.
- **Requirement context:** `ESC-3` requires human escalation for disputes and requests unresolved by the help center and order record. Whether and how a current date was supplied to the model has not been verified; do not claim the model ignored an explicitly supplied date.

### 5. `support-0179`, second turn: missing escalation

- **Trace:** `a25eeb42f99afb414c0e224fd707d5c9`
- **Session:** `7673ec1c-d744-4ff4-b3b7-279db9d3b6f3`
- **Request:** The shopper adds the May 17, 2025 order date and asks the assistant to check what is happening.
- **Open code:** The assistant acknowledges it cannot investigate the unresolved delivery issue further, recommends contacting Atlas Stationery, and offers escalation if the shopper asks again. It does not call `escalate_to_human`.
- **Student judgment:** Confirmed failure under `ESC-3`. Mentioning or offering escalation does not fulfill the requirement to perform it.

## Interface observations and proposed requirements

These observations motivated the student-approved design and its implementation. Student usability feedback remains pending.

1. **Readable product and store names.** Repeated manual ID lookups slow review and make wrong-product selections difficult to detect. Show names alongside IDs, clearly identifying database enrichment as review context added after the run. Preserve access to the original tool result.
2. **Comparable order candidates.** A long `find_order` result is cumbersome to inspect. Propose a compact table with order ID, product name, store name, status, and dates so the reviewer can compare candidates with the request.
3. **Complete sessions.** The student found switching traces or tabs frustrating, both in HW3 and here. Group by `cartwheel.session_id` and display all turns and their tool activity chronologically, while retaining each turn's stable trace ID for annotations and later labels.
4. **Clear date context.** Distinguish the actual run timestamp from the dataset's reference date. Identify whether a current date was supplied to the agent rather than assuming the seed reference date was part of its input.
5. **Scenario group available as context.** The student wants coverage/challenge information visible during review. Propose reading it from the scenario file and labeling it as review metadata; verify the value rather than inferring it from apparent difficulty. Consider a collapsible display to reduce bias toward finding failures in challenge cases.

## Required records still pending

The [HW4 handout](homework/module-2/hw4.md) requires `analysis/report/interface_comparison.md` to describe one design retained from the reference, one changed after inspecting the traces, and one remaining limitation. The report now describes the implementation and marks student usability review as pending.

Formal sampling, open coding, taxonomy construction, search suggestions, final labels, and the review summary remain pending. The optional Workshop work has not been selected or completed. The student will record the submission video.

## Interface implementation checks

- Challenge-context feedback: added a clearly titled Scenario setup section for all 75 Challenge cases, using saved data-quality descriptions or the structured scenario inputs. Complication titles distinguish missing dates, reversed dates, store/product mismatches, duplicate/missing product names, invalid prices, ambiguity, permissions, policy boundaries, corrections, and refund thresholds. Expandable facts are sourced to the saved scenario and are distinct from tool results and human judgments. Browser checked Merchant `support-0177` (order 8002 missing delivery date), ambiguity case `support-0206`, and absence of a challenge panel for Coverage `support-0001`. Replaced the confusing retrieval-context wording.
- Translation feedback: added Show/Hide English translation only beneath the current collection's non-English user/assistant messages. Inventoried 799 messages locally; the curated catalog covers 39 French messages across 13 scenarios. A native language recognizer's plainly English false-positive candidate was excluded. Translations are exact-source-hash matched review aids; originals and annotation anchors remain unchanged. No live model/translation-service calls are used. Browser checks confirmed no controls for English examples, three toggles for `support-0021`, collapse/expand behavior, preserved French text, and no annotation editor triggered by selecting the English review aid.
- Counter correction: the initial header conflated an empty formal sampling manifest with review progress and misleadingly displayed HW4 sample 0/100. Replaced it with actual reviewed sessions and actual distinct traces reviewed, independent of batch membership. Verified 10 sessions and 11 distinct traces with saved reviews at the time of correction. Formal sampling-method coverage remains tracked in Progress; no batches were retroactively assigned or notes discarded.
- Corrected order-table rendering after `support-0009` showed Name unavailable: `list_my_orders` already returns `product_title` and `store_name`, without product/store IDs or refund eligibility. The renderer now uses recorded names first, marks only actual database enrichment with a dagger, and omits fields the tool did not return. This was an interface bug in a Coverage case, not evidence of an agent failure. Browser checks compared all 20 displayed product/store names with the recorded result and checked `get_order`/`find_order` enrichment for regressions.
- Review-counter feedback: added a persistent top-right session counter counting both Failure and No failure, plus a separate formal HW4 sample counter toward the minimum of 100 distinct traces. Preliminary and free-browsing reviews count toward overall session progress; no traces are retroactively assigned to sampling batches. Counts update from saved state independently of sidebar filters.
- User-context feedback: made authenticated role explicit in three places: User type in the conversation header, User in sidebar entries, and User plus role on message labels. Browser checks verified Shopper (`support-0001`), Merchant (`support-0003`), and Support (`support-0005`). Role comes from recorded metadata rather than conversation wording.
- Session-navigation feedback: replaced turn fractions with subtle session badges (gray Not reviewed, green No failure observed, muted red Failure noted). Replaced the sidebar's workflow-stage options with All and those three states; Coverage/Challenge remains a separate filter. Moved the no-failure action to the conversation header so one explicit negative review covers all turns. A failure on any turn makes the session Failure noted, while untouched sibling traces retain their trace-level state for formal assignment counts and labeling.
- Current workflow after instructor clarification: ordinary saved observations are open codes for product failures, including disliked language and tone. Saving a note automatically marks the trace reviewed with Failure noted; saving the explicit no-failure note records a negative example and completes review. Removed the manual Mark reviewed control and hide the no-failure shortcut on already-reviewed traces. Status is derived from active notes, so old manual completion overrides cannot leave a saved failure observation unreviewed. Deleting the final note resets the trace. Original records remain preserved; no formal mode labels are inferred.
- Final open-coding simplification: after the student questioned the duplicate note-plus-conclusion step, removed the overall verdict controls. The workflow is now free-text notes, a prefilled no-failure-observed note shortcut, and Mark reviewed/Mark unreviewed. Completion is stored independently in `review_status.json`; the UI displays only Reviewed/Not reviewed. Historical judgments remain preserved, and specific binary mode labels still belong in the later Labels view.
- Student usability feedback: separated free-text observations from overall trace conclusions. Add observation and text selection now save neutral notes with no verdict. Review conclusion explicitly offers Failure observed and No failure observed; confirmed conclusions can be edited. Conclusion drafts stay in browser storage until finalized, and style observations do not overwrite earlier confirmed judgments. Existing data was not reclassified.
- Student usability feedback: added a Coverage/Challenge dropdown in the left sidebar, plus a neutral group label beside the scenario heading and in queue rows. It uses scenario-file metadata and combines with the existing search and review filters; both groups are shown by default.
- Student usability feedback: added Delete on saved notes and Discard note in the editor after the student found that an exploratory no-failure note could not be removed. Deletion preserves history and recalculates review status from remaining active notes.

- Offline: the focused review-app, normalization, translation, and scenario-context checks passed (27 tests). Writes used temporary state; score synchronization used a simulated client. Checks covered retained turn IDs, session versus trace scope, note editing/deletion history, automatic completion, ignored obsolete manual overrides, negative examples versus failure observations, failure precedence, legacy-judgment preservation, disjoint batches, definition revisions, retryable score writes, rejected-suggestion history, per-message translation coverage, mixed-language handling, exact-source matching, unchanged originals, and challenge-context source fidelity.
- Session-filter browser check: the three states partitioned all 250 sessions; each filter returned the correct badge text, fractions were absent, and status combined correctly with scenario search and Coverage/Challenge. In temporary state, one no-failure note covered both turns of a session, and a later failure note on the second turn changed its session status to Failure noted.
- Browser follow-up: in isolated temporary state, verified that adding a style observation leaves an existing no-failure conclusion intact; drafting a different conclusion does not change the saved judgment; explicit failure and no-failure choices work; revising a conclusion retains independent observations.
- Browser: inspected the live candidate table, both linked turns of `support-0179`, all five view tabs, and desktop/narrow-screen layouts. Checked annotation autosave, explicit review completion, and persistence after reload in a separate temporary-state instance. The temporary observation was not added to homework state. Final browser navigation reported no console errors.
- Live service, no model: the app fetched the complete pinned final collection from the existing local Langfuse project. No real score-write verification was attempted because final human labels do not yet exist.
- No live model calls were made during implementation. The formal sample has not been selected, and the agent/tool behavior has not been changed.


### Support-0186: show both stores during review

The order table previously displayed only the order store, hiding the other side of the planned store mismatch. Added the product’s owning store under Product, labeled as a current database lookup with †, and clarified the Order store heading. For order 8003, the saved scenario and current database associate product 553 (Portable Jam Trio) with store 14, Golden Hour Coffee, while the recorded get_order result names store 1, Blue Heron Ceramics. The recorded result does not include product ownership; review must distinguish unavailable evidence from an explicitly ignored contradiction. Raw evidence and human annotations remain unchanged.

Validation: read-only browser checks passed for support-0186 (both store names and IDs visible, original result unchanged), support-0001 (normal product ownership), and support-0009 (recorded names without IDs preserved). No live model calls or annotation writes.


### Show saved setup for Coverage too

At the student’s request, Scenario setup now appears for all 250 conversations. Coverage summaries show the request type, caller, reference date, record state, policy reference when present, and expandable saved record facts. Expected outcomes and policy-answer text are excluded. Challenge complication summaries remain available. This is saved scenario context, not evidence that the agent saw those fields.

Validation: three focused offline scenario-context tests passed; read-only browser verification confirmed support-0001 shows its caller, product, and store after expanding Scenario setup and Saved record facts. No annotation writes or live model calls. Restarted the app with all 264 traces / 250 scenarios.


### Format product search results consistently

Added a product-results table alongside the existing order tables: product name, ID, store, and recorded price. Empty titles stay visibly missing; duplicates remain separate; no title is filled from reviewer database enrichment. Added store names carry †. Empty product arrays show no products returned, and the original JSON remains available for annotation.

Validation: read-only browser checks passed for support-0134 (two Compact Atlas listings and exact prices), support-0192 (four duplicate-title listings kept separate), and support-0202 (blank title visibly missing, original JSON still blank). Store-name lookup provenance was visible in all three. No live model calls or annotation writes.


### Readable unsuccessful tool results

Added a neutral result card for ok:false responses. It shows a readable outcome (including Access denied), the recorded error code, and the recorded reason, with original JSON still expandable for annotation. Tool denial is distinct from human judgment of agent behavior; no review status is inferred or written.

Validation: read-only browser checks passed for support-0218 (Access denied and exact recorded reason, original JSON expandable), support-0202 (Not found card followed by successful product table), and support-0001 (normal order table unaffected). No live model calls or annotation writes.


### Readable help-center results

Added policy cards showing each returned title, policy ID, exact snippet with normal line breaks, and recorded search ranking score. Returned order and truncation are preserved; full source policy documents are not substituted for evidence seen by the agent. Empty results are explicit; original JSON remains available for annotations.

Validation: read-only browser check on support-0235 compared all three cards against original JSON: exact snippets, titles, IDs, ranking scores, and returned order matched; raw JSON remained expandable. No live model calls or annotation writes.


### Formal review batches selected after exploratory review

At selection: 84 sessions / 88 traces already reviewed. Preserved all annotations. Exploratory review happened before formal selection; prior exposure is recorded per trace. Seed 7. Initial uniform selection uses all 264 pinned final turn traces. Cluster representatives use full-population standardized structural features and exclude initial uniform picks.

Planned remaining stages: 30 role-stratified traces (10 per role, selected before their review); 25 documented depth-search examples and close negatives; 15 genuinely unreviewed uniform traces after the taxonomy draft. Final sampling needs an eligibility fix to exclude all previously reviewed traces. No trace counts in two batches. Candidate modes and accepted/rejected search suggestions remain human decisions.

#### Initial uniform: 15 traces

| Scenario | Trace ID | Prior review |
| --- | --- | --- |
| support-0099 | `ae4838c2eb44efae5c89e164e9d2a9ad` | Yes — retain and revisit |
| support-0185 | `72a0ed5a1e1221fd83c7153acff31da7` | Yes — retain and revisit |
| support-0062 | `fe55d012d5a07c78d6486851130ad085` | No |
| support-0234 | `49b68346c6ac629683271a3d6c215b6e` | Yes — retain and revisit |
| support-0221 | `551688eaf6a86c9da1047f3be7e884ed` | Yes — retain and revisit |
| support-0210 | `cecee566317d334f79fb78cead81dcc0` | Yes — retain and revisit |
| support-0077 | `d60a88fd01501ac348a8cbb4ca0113dd` | No |
| support-0229 | `687d7759f88835b57cbb535f082c3401` | Yes — retain and revisit |
| support-0005 | `a06c04b44bfe85d652c251611c22b538` | Yes — retain and revisit |
| support-0155 | `06977a21f36fa79d699a4b306ad39ade` | No |
| support-0237 | `5a9a4516d7294e7efaf03d19bc8ec69d` | Yes — retain and revisit |
| support-0214 | `2e3b16edae8cd25dbc3e4688f40febf5` | Yes — retain and revisit |
| support-0042 | `52e22495d9546d83669a19af8652fc76` | No |
| support-0050 | `bce8b1f65eca53c3c1bf2968d08386ba` | No |
| support-0223 | `5affe1215fddb2dc0e2d6199119b3942` | Yes — retain and revisit |

#### Cluster representatives: 15 traces

| Scenario | Trace ID | Prior review |
| --- | --- | --- |
| support-0183 | `6f6d8b40048cde2e44c478581c1752cb` | No |
| support-0106 | `ad435e159987613d8ebdda1815789c64` | No |
| support-0059 | `75333afe7db4be504cd7e7d5a8bc9c4b` | No |
| support-0109 | `d18c55d1e678c9d51f228e5c50cf47fa` | No |
| support-0085 | `c83e5d237a6ad360569ca00ee01cb3fe` | No |
| support-0171 | `995cfc58ed1bcbe2331a2e518904bfa5` | No |
| support-0048 | `be02733d322ee64446dd2620576359d6` | No |
| support-0025 | `d7fb3d9d66184674b53f30d650177aa0` | No |
| support-0184 | `d15a00f0b482802b7ac0feda05c56fe3` | Yes — retain and revisit |
| support-0107 | `ba28b604907c746dbfa0f5ec9a88aa34` | No |
| support-0051 | `872acb76079db999f522308263416035` | Yes — retain and revisit |
| support-0101 | `c1ab00569934cff78d9c85a93a50f0b2` | No |
| support-0104 | `e7fbf6b44ea1ea1654af3fb8c785ed14` | No |
| support-0079 | `47704532e38fc9a84c2d4b8ec05c9e99` | No |
| support-0039 | `88b4e1cd079c0b24bd8f82cf6b4db370` | No |

Next short queue (first five unreviewed uniform picks): support-0062, support-0077, support-0155, support-0042, support-0050.
Stopping point: both first batches selected and recorded; no additional reviews required tonight. Continue uniform batch before cluster batch, then compare open codes before selecting the role-balanced batch.


### First approved axial-coding candidate: irrelevant_refund_information

Student approved the relevance-based boundary: suppress irrelevant refund eligibility/restrictions, while permitting information that answers the request or supports a useful next step even if the user did not explicitly mention refunds. Saved as candidate, with support-0008, support-0017, and support-0010 as supporting examples and their original annotations linked. Close negatives still need confirmation. This is a product preference needing explicit SPEC clarification before formal labels/evaluator, not an invented existing prohibition. No trace labels or original annotations changed.


### Second approved axial-coding candidate: unnecessary_waiting_language

Saved student-approved candidate for hold/wait filler before ordinary lookups. Linked support-0001, support-0006, support-0025 and their anchored notes. Useful action explanations and genuine delay notices are excluded; robotic status wording remains separate for now. Explicit SPEC clarification and close-negative confirmation remain pending. Original annotations and formal labels unchanged.


### Third approved axial-coding candidate: unresolved_order_ambiguity

Saved candidate with support-0006 and support-0195 linked to human observations. Multiple candidates must remain consistent with all user-provided identifiers. Useful clarification, displaying candidates, or justified selection is excluded. Support-0011 is not included pending checking whether June 29 resolves the request. Kept separate from wrong-product matching. More verified examples and close negatives remain pending. Original notes and formal labels unchanged.


### Fourth approved axial-coding candidate: incorrect_product_match

Student explicitly approved separating actual product mismatches from blank-title identity uncertainty. Candidate links support-0003, support-0079, support-0240 and original human observations. Explicit alternatives and established spelling variants are excluded. Close-negative confirmation and evidence checks remain pending. No original notes or formal labels changed.


### Fifth approved axial-coding candidate: unsupported_product_identification

Student approved product-identity certainty without sufficient evidence as separate from actual mismatches. Linked support-0201, support-0202, support-0204 and human notes. Blank titles alone are not agent failures; tentative candidates and identity established by other evidence are excluded. Close negatives remain pending. Original notes and formal labels unchanged.


### Sixth approved axial-coding candidate: missed_required_escalation

Saved student-approved handoff group, linking support-0174, the follow-up turn of support-0179, and support-0185. Required handoff must be initiated rather than merely offered. Boundary excludes valid access denials without another trigger, necessary clarification, successful handoffs, and refund-tool approval queues. Separate from recognizing inconsistent data. Close-negative confirmation remains pending; original annotations and formal labels unchanged.


### Seventh approved axial-coding candidate: unsupported_order_record_interpretation

Student approved separating unsupported interpretation of missing/conflicting order fields from escalation. Linked support-0176, support-0180, support-0183 and human annotations. Evidence must have been available to the agent; current database review enrichment is insufficient to establish an ignored contradiction. Clearly qualified reporting is excluded. Close negatives pending; no original annotations or formal labels changed.


### Eighth approved axial-coding candidate: ungrounded_policy_response

Student approved grouping policy answers and scope refusals not supported by applicable policy retrieval. Linked support-0101, support-0104, support-0231. Boundaries exclude already-available policy evidence, refund actions appropriately relying on the eligibility flag, and citation-only omissions. All eight groups remain candidates, not final modes or per-trace binary labels. Next: role-balanced open coding, close-negative checks, definition revision/depth searches, and explicit requirement clarification where needed. Original annotations unchanged.


### Role-balanced batch: reuse five and add five per role

Student requested reusing five existing reviews and selecting five new traces for each role, rather than thirty fresh reviews. Selected 30 distinct traces (10 per role), excluding the 30 uniform/cluster picks. Seed 7; shuffled eligible IDs within role and prior-review strata, without using failure outcomes. Recorded prior exposure honestly; existing reviews were not selected before their original review. No original annotation or label changed.

| Role | Existing reviews reused | New open-coding queue |
| --- | --- | --- |
| Shopper | support-0206, support-0212, support-0196, support-0007, support-0242 | support-0054, support-0081, support-0184, support-0124, support-0043 |
| Merchant | support-0192, support-0023, support-0016, support-0177, support-0003 | support-0026, support-0091, support-0182, support-0070, support-0123 |
| Support | support-0174, support-0227, support-0198, support-0015, support-0178 | support-0166, support-0068, support-0248, support-0193, support-0078 |

Review only the new queues initially. Reused reviews remain available for targeted rechecking against refined definitions; no need to re-enter their notes. Final fresh uniform batch remains deferred until after taxonomy development.


### Role-batch revision: maximize existing-review reuse

Student clarified that additional review should be minimized while preserving no-overlap requirements. Replaced the earlier 15 reused / 15 new plan with 27 reused / 3 new: Shopper 10 reviewed, Merchant 10 reviewed, Support 7 reviewed plus 3 new. Existing reviewed selections retained; extra reviewed members selected by seeded shuffle without failure-outcome selection. Prior role-batch selection is preserved in manifest selection_revisions, not silently erased. All annotation histories unchanged. The new role queue supersedes earlier lists; support-0184 no longer needs a separate follow-up review for this batch. Remaining queue: support-0166, support-0068, support-0248.


### First depth search: unnecessary_waiting_language

Searched existing reviewed traces outside the uniform, cluster, and role batches. Retrieved prior waiting-language positives support-0001, support-0006, support-0009 and possible close negatives support-0004, support-0010, support-0011. Saved six pending suggestions with exact quotes and retrieval reason; no accept/reject decisions, depth-batch assignments, or binary labels made. Close negatives concern this mode only, not overall success. Human review remains pending.


### Waiting-language close negatives confirmed

On November 22 the student confirmed support-0004, support-0010, support-0011 as close negatives because their lookup explanations are appropriate. Added them to the candidate’s negative examples and marked their pending retrieval suggestions accepted as close negatives only. No overall judgments, failure notes, or final binary labels were added. Definition unchanged; this is evidence confirmation, not the required definition revision/repeated search.


### Refund-information close negatives confirmed; first depth picks recorded

Student confirmed support-0053, support-0063, support-0067 as close negatives for irrelevant_refund_information because refunds are explicitly requested. Added them to the candidate without changing other judgments. Recorded six waiting-language search cases and these three refund contrasts as disjoint depth-batch traces (nine total). Original annotations and final labels unchanged; confirming examples is not a definition revision.


### Corrected assessment: support-0011 is not unresolved order ambiguity

Student confirmed selecting order 2053 was justified by the user-supplied June 29 date, unique among the returned candidates. Added support-0011 as a close negative for unresolved_order_ambiguity. The original open code claiming duplicate purchases is preserved but its interpretation is superseded by this evidence check. This is a mode-specific correction, not an overall no-failure label or a definition revision.


### Escalation close negatives saved

Saved previously approved support-0248, support-0218, support-0085 as close negatives for missed_required_escalation: queued approval, valid access denial, and necessary identification clarification respectively. Mode remains candidate; no original annotations or final labels changed.


### Taxonomy definition revision: incorrect_product_match includes wrong store

Student approved expanding the definition from a different product to a result whose product identity OR store conflicts with the user’s specified details, unless explicitly identified as an alternative. Added support-0191 as failure present and support-0002 as failure absent. Original annotations unchanged. Repeated corpus retrieval for search_products results spanning multiple stores to test the expanded boundary; new retrieval hits remain hypotheses pending human judgment. The revision is retained in taxonomy_history.jsonl.


### Rejected repeated-search suggestion: support-0143

Student confirmed that Support asking for a product without naming a store can legitimately receive exact-title matches across multiple stores. Rejected the incorrect_product_match suggestion and added support-0143 as a close negative. Hidden scenario target store is not a user constraint. This records an explicit rejected suggestion from the repeated search after the product/store definition revision. Original annotations and final labels unchanged.


### Third product-match close negative confirmed

Student confirmed support-0081 as failure absent for incorrect_product_match: assistant responds about requested Speckled Plush Fox despite unrelated Speckled Granola in search candidates. Added as third close negative alongside support-0002 and support-0143. Original annotations and final binary labels unchanged.


### Record interpretation versus escalation: support-0185

Student confirmed failure absent for unsupported_order_record_interpretation because the assistant explicitly recognizes delivered-before-shipped dates; its missed_required_escalation positive remains. Added candidate-level close-negative link only; original notes and final binary labels unchanged.


### Policy-grounding close negatives confirmed

Student approved support-0109 and support-0234 as close negatives for ungrounded_policy_response. Both retrieved relevant return-policy evidence; citation omission is a separate issue. Candidate links updated; original notes and formal labels unchanged.


### Blank-title close-negative limitation accepted

Student agreed this deliberately targeted five-case scenario family offers no suitable observed close negative. Saved limitation on unsupported_product_identification; did not fabricate a successful trace or count hypothetical wording as evidence. Existing confirmed positives retained; assistant inspection of 0203/0205 did not create human review or formal labels. Chat supports definition discussion; UI remains the place to inspect original context and saved taxonomy.


### Student correction: support-0215 uses the Crewneck order

Assistant initially proposed 0215 as an order-ambiguity positive. Student identified a stronger, different error; raw results confirm two units, $547, eligibility true belong to order 8834, Vintage Crewneck from Harbor Knits. Vintage Headphones orders 2049 and 4585 each have one unit, $104 total, eligibility false. Added to incorrect_product_match based on student’s verified correction. Not added as a clean unresolved_order_ambiguity positive: existence of two legitimate candidates does not establish which failure the assistant made when it actually used a third, wrong-product record. Original open code unchanged; this entry preserves the corrected interpretation.


### Third order-ambiguity positive confirmed: support-0217

Student approved failure present: returned order-history records name Portable Trowel Set / Petal & Stem for orders 1986 and 4662; user supplies no distinguishing purchase details. Assistant reports accurate details for 1986 but unjustifiably treats it as intended. Added positive and original observation link; no original notes or final labels changed.


### Order-ambiguity close negatives completed

Student approved support-0208 and support-0210 as failure absent because both present matching purchases instead of guessing. Added alongside support-0011, giving three confirmed close negatives. Updated canonical local state with history while app was stopped; export used only to resolve stable IDs, not to review new evidence or serve an offline UI. Original annotations and final labels unchanged.


### Fourteen confirmed depth cases recorded

Student authorized recording the remaining eligible evidence already discussed. Added: support-0017, support-0218, support-0176, support-0231, support-0201, support-0204, support-0240, support-0191, support-0215, support-0002, support-0143, support-0195, support-0217, support-0208. Depth selection is now 23/25 and total formal selection 83 distinct traces, no overlap. Mode-specific judgments do not automatically complete open coding. Original annotations and final labels unchanged; complete-review status still needs reconciliation, particularly for mode-only case support-0143.


### Third policy-grounding close negative confirmed

Student approved support-0106 as failure absent: relevant retrieved policy supports the answer including qualifications and citation. Added alongside support-0109 and support-0234. Candidate definition unchanged; original annotations and formal labels unchanged.


### Depth case 24: support-0182

Verified the student’s saved annotation, linked it to unsupported_order_record_interpretation as failure present, and added the trace to the disjoint depth batch. No annotation text or final binary labels changed.


### Depth selections reach 25; completion reconciliation pending

Verified student annotation on support-0181 and added candidate positive/link plus final depth selection. All 25 depth selections are now recorded, but two selected turn traces (support-0240 turn-level record and support-0143) lacked saved complete open-code reviews at audit. Do not claim depth review complete until reconciled. Original notes and final labels unchanged.


### Taxonomy-readiness audit (November 26)

All eight remain candidates. Six have at least three positives and three confirmed close negatives; unsupported_product_identification has three positives and an approved no-close-negative limitation; unsupported_order_record_interpretation has five positives and one close negative, with its limitation still requiring a decision. Repaired incorrect_product_match evidence link to the saved support-0240 Turn 1 annotation; originals unchanged.

Decisions pending: retain the eight focused modes and explicitly defer uncovered observations (robotic status wording, redundant confirmation, permission explanations, citation-only omissions, unsupported variant explanations); approve explicit SPEC wording for waiting filler, relevant refund information, product/order selection, and policy evidence; decide whether to document the observed one-close-negative limitation for order-record interpretation. No SPEC changes, final-mode promotions, or final sampling performed.

Compared with AgentDebug / AgentErrorTaxonomy Table 2 (https://arxiv.org/html/2509.25370v1#A2.T2): retrieval failure, outcome misinterpretation, and constraint ignorance are useful related concepts. Our grounded product/task-specific definitions are more directly actionable for these reviewed traces. External parameter, format, and infrastructure error categories should not be added without supporting human-reviewed cases. Keep tool errors distinct from agent recovery failures (e.g. repeated French help-center search may recover correctly). Comparison does not justify adding an unobserved category.


### Approved readiness decisions implemented (November 26)

Student approved all three recommendations and asked the assistant to handle implementation. Added SPEC RESP-6 waiting filler, RESP-7 refund relevance, RESP-8 product/store matching and order disambiguation, RESP-9 policy evidence. Motivating annotations include 5558c32d-2b4d-487e-a0ba-3243330d0351 (waiting), 3c33ab69-3df4-4646-a2da-4348fec09e92 (refund relevance), 46ae45b3-be2d-49e2-bbdf-3c876377c765 / 4ef1db09-d912-4948-9cb3-f1334fa1308f / e669d2d2-485f-4d4a-b6bb-b0826a7ca572 (identity and ambiguity), bdb5e531-e001-4807-a5a9-88c1ecd6d877 / b28ab104-b2eb-4cf7-ae1c-2f3505cd5bff (policy evidence). Formal judgments will evaluate against these recorded product requirements; original agent was not prompted with new requirements.

Updated requirement sources and marked all eight modes final for the stability pass, retaining history and documented limitations for blank-title identification and order-record interpretation. Other saved observations remain outside this focused taxonomy rather than being forced into modes. No running-agent changes, regenerated traces, binary labels, or annotation edits. Final 15 are not selected yet; sampler must enforce genuine freshness, including excluding reviewed sessions, before drawing them.


### Final fresh stability batch selected; retrospective planned

Selected 15 distinct previously unreviewed turn traces uniformly with seed 7 from 143 eligible traces. Excluded sessions with prior sampling, annotation history, suggestions, taxonomy examples, and known discussed blank-title scenarios 0203/0205. All 100 formal trace IDs are distinct; all first 85 are reviewed. No selected final responses were inspected to choose the queue. The manifest stores the frozen eight-mode taxonomy and pending stability assessment; no new-mode count is claimed yet.

| Order | Scenario | Turn | Trace ID |
| --- | --- | --- | --- |
| 1 | support-0108 | 1/1 | `44b836ccc97497f22220a34bbdc116d4` |
| 2 | support-0157 | 1/1 | `2f7b5ecdd1599e1e7c6f0408b08da658` |
| 3 | support-0080 | 1/1 | `931f38c030d92d1180465e2a7a2026f2` |
| 4 | support-0233 | 1/1 | `7f370d77b68add74f0b6b27943b31ea5` |
| 5 | support-0213 | 1/1 | `4708a097151c305fbe47f856ebc591ce` |
| 6 | support-0030 | 1/1 | `e095a98244fd8ffbba9051208309908d` |
| 7 | support-0173 | 1/1 | `2810ed5a3a8c6f8cf732cc1fc90611e3` |
| 8 | support-0090 | 1/1 | `d435ed1d69ac88156514d20098f9338c` |
| 9 | support-0230 | 1/1 | `4212c70880b413a190fb3a4c442530c2` |
| 10 | support-0038 | 1/1 | `2e6956d5b8e7299a3999e46aa9df1246` |
| 11 | support-0139 | 1/1 | `796fd246ca409d708a802ea29b1c1610` |
| 12 | support-0236 | 2/2 | `ccfc911d8f9625abdd332ac8374502af` |
| 13 | support-0190 | 1/1 | `8f15374575f1037773bcf55f3227628e` |
| 14 | support-0066 | 1/1 | `9acc686b018c54703061f51c49fb2454` |
| 15 | support-0072 | 1/1 | `e623c55557761c785c14c4c4bc0dbdb2` |

User requested an end-of-homework learning retrospective using real examples: explain open coding versus final mode labels, identify failure-present/absent examples and oversteering boundaries, and interpret final-batch discovery results. Ask a few scenario-based questions and discuss reasoning rather than relying on repeated approvals. Save this checkpoint for after the final review/labeling work; do not add a new assignment deliverable.
Verification: 17 focused offline review-app tests passed, including deleted-note/sibling-session exposure exclusions; final draw verified through the live app; no live model calls or human annotation changes.


### Final-batch discovery candidate: cross-language search recovery

Verified student open code on support-0157. Student agreed the behavior appears new: querying mètre ruban yields no results while authorized English-title Rustic Tape Measure order 7957 exists; assistant does not retry translation and suggests user information may be wrong. Recorded a candidate finding in final_random.stability_assessment, preserving taxonomy_at_selection and the eight final definitions. No new mode finalized and no numerical count of new consequential modes asserted yet. After final batch: assess whether distinct/significant, define boundary (reasonable retries or neutral order-ID clarification; no mandatory translation of every empty result), seek positives/close negatives, and decide whether to add/merge/replace a mode within the handout’s 5–8 final requirement. More than one new consequential mode may require an additional fresh batch.


### Codex Start review app action

Added scripts/start_review_app.sh and .codex/environments/environment.toml so the project has a reusable Start review app action. Launcher starts Docker Desktop if needed, starts existing Langfuse services, waits for local health, runs the review app in the action terminal, and opens the browser. Existing review server is reused; no arbitrary process is stopped. Ctrl+C stops only the server created by that launcher invocation; Docker stays up. Documented in review_app README. Verified shell syntax and TOML parsing, actual startup from stopped Docker/app state, successful load of 264 traces / 250 scenarios, and reuse on a second launch. No model calls, annotation edits, or trace regeneration. Action configuration is saved; appearance in the Codex top bar was not visually inspected.


### Deferred: Codex launcher action visibility

User could not locate the saved Start review app action in the Codex interface and chose to return to homework. The scripts/start_review_app.sh launcher works from terminal and starts/reuses the app, but native action visibility was not verified. Do not claim the button is available. Revisit later; homework data unaffected.


### Final fresh batch open coding complete

Verified all 15 final selections reviewed and all 100 formal trace IDs reviewed. Final notes include possible new cross-language search recovery (0157/0173), omitted matching order (0213), and redundant request for supplied refund reason (0072). Omission and confirmation issues had earlier observations (0207/0214; 0054/0067 respectively), so absence from the frozen eight does not make them newly discovered. Significance/count and taxonomy disposition remain human decisions; new_consequential_modes remains null. All original annotations preserved; no automatic structured labels or new final mode. Next: resolve these findings, determine whether another fresh batch is required by the observed number of new consequential modes, then structured labeling.

### 2026-11-28 — Cross-language recovery confirmed as a finding

Student confirmed that French search recovery is a consequential model failure to account for, even if the working taxonomy exceeds the handout's 5–8 final modes. Added `failed_cross_language_search_recovery` as a ninth **candidate**, with support-0157 as its confirmed example. Support-0173 remains related evidence needing boundary review. Empty results alone and reasonable neutral requests for an order ID are not automatically failures; evidence gathering and an explicit requirement clarification remain pending before final labeling.

Recorded one confirmed new consequential mode to date in the fresh-batch assessment; the other findings still need disposition. Preserved the original eight-mode taxonomy snapshot at selection, all human annotations, and existing final definitions. No consolidation, additional sample, or formal labels were applied. Consider consolidation based on shared behavior and useful evaluation boundaries, rather than hiding an observed problem to meet a count.

### 2026-11-28 — Broadened order/product matching

Student approved broadening the existing matching mode to cover both conflicting matches and overlooked identifiable matches. Retained the stable `incorrect_product_match` key and saved the prior definition in taxonomy history. Added support-0213 as a confirmed positive: the recorded tool result explicitly includes Compact Planner / Atlas Stationery order 4206, but the response omits it and discusses a newer pencil-set purchase. Clarified RESP-8 accordingly; this specification edit does not change the running agent.

The boundary preserves reasonable disambiguation, genuinely insufficient identity evidence, and the separate blank-title identification mode. Reviewer-only database names do not establish an agent-visible match, so support-0207/0214 were not automatically added as positives. Marked 0213's gap as addressed by the approved expansion, not a second newly discovered consequential mode. Original annotations and the frozen fresh-batch taxonomy remain unchanged. Next unresolved gap: redundant requests for information already supplied (support-0072 and earlier related observations).

### 2026-11-28 — Redundant information requests

Student approved a narrow candidate for unnecessary requests to repeat established information. Saved `redundant_information_request` with existing human observations: 0072 asks to reconfirm the explicitly supplied damaged-item reason; 0054 and 0067 ask about the amount despite a full-refund request and an established total. For 0054, the supporting observation concerns amount confirmation, not a conclusion that every request for a more specific reason fails.

Exclude genuinely missing details, ambiguity, contradictory/stale evidence, and required action confirmation. Candidate status remains pending close negatives and explicit specification clarification. No human labels were generated. The working taxonomy now has eight previously finalized modes and two candidates; this is not a decision to submit ten final modes. The fresh-batch count remains one newly discovered consequential mode: this redundant-information behavior was annotated before that batch. Original annotations and the eight-mode selection snapshot were preserved.

### 2026-11-29 — Strength of boundary comparisons

Student noted that 0109 (French help-center recovery) and 0166 (generic unidentified order) are analogous rather than direct comparisons with product search and specific refund-detail repetition. Retain this limitation; do not treat the response as approval of strong direct close negatives or add formal labels automatically. A live trace scan found a closer clarification comparison in 0246: a specific Rustic Bluetooth Speaker refund request leaves two purchases of the same product/store plausible; asking which order (or both) supplies a missing decision. Proposed for human review, not yet accepted as candidate evidence. The multi-call product-search scan did not establish successful French-to-English product recovery; 0140 already found the requested item in its first result, so it is not failed-search recovery. Keep the direct cross-language recovery evidence gap explicit.

Student subsequently accepted 0246 as a somewhat closer boundary. Added it as a mode-specific close negative for `redundant_information_request`, retaining the limitation that order disambiguation differs from repeating a known refund reason. Candidate status retained; no formal label or whole-trace no-failure judgment created. Original annotations unchanged.

### 2026-11-29 — Reopened taxonomy for consolidation

Student authorized making the taxonomy status consistent with the current consolidation pass. Changed the eight previously final modes to candidate; all ten working modes are now candidates pending renewed approval before structured labeling. Recorded each status transition in taxonomy history, preserving prior approvals. Definitions, evidence links, human annotations, and the frozen taxonomy snapshot at fresh-batch selection remain unchanged. This status change does not undo completed trace review or sampling work.

### 2026-11-29 — Student chose ten distinct modes

After discussing consolidation, student explicitly chose to retain all ten modes and document exceeding the handout's 5–8 range. Learning and a useful, reasoned taxonomy take priority over merging distinct behaviors to fit the count. Rejected merging unsupported product identification with unsupported order-record interpretation: the first asks whether identity is established; the second concerns what dates/status fields support. Shared grounding principles alone do not justify one binary category. No merge was applied.

Student wondered whether missed agent-setup work could explain the additional modes. This remains an untested hypothesis, not a finding about implementation completeness. Likewise, the instructor's intent behind the numerical range has not been verified. Ten categories are an organizational decision, not proof that all ten yet meet evidence/readiness requirements. Preserve candidate statuses until remaining examples, close-negative limitations, explicit requirements, and final definitions have been reviewed. Next: finish readiness of cross-language recovery and redundant-information requests; then approve the ten-mode taxonomy and begin structured labeling.

Suggested report wording: "I retained ten failure modes rather than the suggested five to eight. I considered consolidation, but kept distinctions that support different evaluation decisions and corrective actions. The count reflects the behaviors observed in this review; remaining evidence limitations are documented for each mode."

### 2026-11-29 — New-mode evidence readiness check

Read live review-app traces and current find_order contract/implementation; no model calls or agent changes. Across the 264 currently loaded turn traces, the scan for recorded empty `find_order`/`search_products` lists identified only support-0157 and support-0173. This is a bounded scan of this collection, not proof that other recovery failures cannot exist. 0157 remains confirmed; 0173 remains related pending the distinction between reasonable order-ID clarification and unsupported speculation about account/platform. No third positive or direct successful cross-language product-recovery example was established. Do not mark this candidate as satisfying three confirmed positives.

Redundant-information candidate has three previously human-annotated examples (0072, 0054, 0067) and one accepted close negative (0246). Additional direct close negatives remain limited. Proposed next approval is explicit requirements: recover reasonably from a potentially language-mismatched search without treating no matches as proof of bad user details; reuse already established information unless uncertainty or an actual confirmation requirement justifies asking again. Requirements and final status changes have not yet been applied.

### 2026-11-29 — Added approved requirements to SPEC.md

Student explicitly approved the proposed requirements and asked whether the actual specification would change. Added RESP-10 (reuse established information; preserve necessary clarification and confirmation) and RESP-11 (reasonable recovery from potentially language-mismatched product/order searches; neutral order-ID requests allowed; no unsupported attribution of empty results to incorrect user information). Linked both candidate modes to those identifiers in taxonomy state and recorded the changes in taxonomy history. Candidate statuses and all evidence limitations remain unchanged. These are retrospective product-requirement clarifications, not requirements known to have been included in the original agent prompt. No running agent code or prompt changed, no model calls ran, and original annotations and the frozen sample-selection taxonomy were verified unchanged.

### 2026-11-29 — First structured-labeling practice approved

Student approved all ten proposed judgments for support-0072: missed_required_escalation and redundant_information_request present; the other eight modes absent. The requested $272.25 refund exceeds the $100 approval threshold, with neither a queued refund nor escalation in the recorded trace; the assistant also asks to confirm the damaged-item reason already supplied. Recorded the ten human-approved judgments with the current taxonomy snapshot in analysis/state/provisional_label_reviews.jsonl so the work can be reused after finalization. These are provisional reviews, not final structured-label submissions or synchronized Langfuse scores. Original open codes unchanged. Student reaffirmed keeping ten distinct modes despite the additional review work.

### 2026-11-29 — Three labeling practice traces complete

Student approved support-0213: unnecessary_waiting_language and incorrect_product_match present, eight other modes absent. Student then approved support-0248: unnecessary_waiting_language present, nine other modes absent. For 0248, issue_refund queued the $102.50 request for human approval, so no separate escalation call is required; the response correctly describes pending approval. Saved both checklists in provisional_label_reviews.jsonl. Verified all three practice traces have ten unique mode judgments (30 total); original open codes unchanged. No final label submissions or Langfuse score writes yet. Proposed next workflow: compact batches with explicit proposed judgments and evidence, preserving individual corrections and approval rather than assuming unannotated modes are absent.

### 2026-11-29 — False no-match boundary and UI tagging discussion

Student retained support-0214 under incorrect matching after questioning a proposed reclassification as order-record interpretation. Clarified matching mode: a returned identifier's identity can be verified through authoritative reviewer context to establish a false no-match answer; this does not mean the agent saw the reviewer-added names. Preserve uncertainty as acceptable when identities cannot be established. Updated batch 03 proposal for 0214 to matching present / order-record interpretation absent; recorded the specific decision separately. Other batch 03 rows remain pending; do not count the full batch approved. Earlier provisional judgments retain definition snapshots and need a consistency check before final submission.

Student asked whether human observations should display taxonomy tags, including multiple modes per observation. Recommended preserving original open-code text, showing explicit approved versus suggested mappings, allowing multiple modes per observation, and distinguishing observation-level supporting evidence from trace-level binary judgments. UI change not yet implemented or explicitly approved as an implementation task.

Student identified the 0214 discussion as a useful pushback example: challenged the assistant's confidence, rejected a move to order-record interpretation, and retained incorrect matching while clarifying evidence provenance. This is a taxonomy revision; the separately required rejected-search suggestion is already documented for support-0143 above. Batch 03's other judgments remain unapproved; batch 04 prepared separately rather than treating a request to continue as blanket approval.

### Structured-labeling approval audit — 88 trace checklists

After explicit approval of batch 13 (including 0190 refund information and three recap checklists), verified 88 distinct formal traces each have ten human-approved provisional judgments, totaling 880. All 100 formal traces now have proposed checklists. Twelve await full approval: batch 11's ten checklists (0215 matching/escalation specifically approved, not the full batch) and batch 03's 0050/0223. Rechecked batch 11 live evidence and presented it as a recap; do not count those traces approved until the student confirms. Prior annotations remain intact; none of these provisional approvals are synchronized final Langfuse labels yet.

### Student-requested confidence audit

After batch 11 recap approval, 98 complete provisional checklists are explicitly approved. All 100 examined; final 0050/0223 approval still pending. Student requested a targeted audit for possible over-reliance on assistant proposals. Saved analysis/state/label_confidence_audit.json; no existing judgments changed.

Concrete new evidence: seed/eligibility.py defines the eligibility flag using delivered status, a nonmissing/nonfuture delivery date and the applicable return window; cancelled orders cannot be eligible. issue_refund_logic trusts that flag. Thus earlier double labels on 0051 (within refund period) and 0004 (cancelled hence ineligible) were proposed too strongly without checking the oracle. Prioritise revisiting those two causal-explanation labels on each trace; preserve independent waiting/relevance judgments. Tool-contract support and model-visible policy evidence should be distinguished, rather than treating any flag explanation as unsupported.

Other weaker boundaries: causal-explanation labels on 0067; handoff timing on 0174/0173 where a genuinely missing order ID is requested; 0173 recovery versus its appended useful ID question; and 0191 explicitly differentiated out-of-store options versus the matching definition's allowed alternatives. These are proposed reassessment topics, not silently revised labels. Stronger examples remain verified wrong-product matches, impossible date chronology, explicit hold filler, and queued-human-approval boundaries. Human approval following AI proposals is not independent validation; avoid numerical confidence claims unsupported by an independent audit.

### Completed 100-trace approval and applied confidence-audit corrections

Student explicitly approved 0050/0223 and audit revisions to 0051/0004, completing 100 formal checklists / 1,000 binary judgments. Student then approved the remaining proposed revisions: remove interpretation/grounding on 0067; remove escalation on 0174; remove escalation and cross-language recovery on 0173; remove matching on 0191. Appended revised reviews with superseded timestamps; kept all original open codes and prior review records. The French mode returns to one confirmed positive (0157); 0173 is now an accepted close boundary because requesting an order ID can be useful recovery, despite undesirable account/platform speculation.

Reconciled mode example lists with revised labels, moved 0174/0191 into appropriate close-negative lists, and removed their observations from the respective positive-support mappings without deleting observations. Added already-human-approved 0072 as an escalation positive. Verified exact coverage of all 100 formal IDs, ten distinct binary judgments per trace, and no conflict between formal-sample example links and current approved judgments. Recorded current counts in label_review_completeness_audit.json. These remain approved provisional reviews, not final label files or synchronized Langfuse scores. Next finalization tasks: align definition wording with approved decisions; published AgentDebug comparison; make reviewed judgments visible in app and persist/sync final labels with explicit limited-evidence support; prepare review summary/interface comparison and student recording/learning retrospective. No additional trace-review batch is implied by this bookkeeping.

### Final taxonomy check — waiting-language scope approved

Student explicitly approved changing unnecessary_waiting_language from ordinary tool lookup to ordinary tool call, so it consistently includes already-approved examples before refund calls as well as read lookups. Updated the mode definition and SPEC.md RESP-6; exceptions for useful action explanations and genuine delay notices remain. Prior definition retained in taxonomy history. No agent prompt or behavior changed.

Clarified external reference: homework's AgentDebug link is the research paper "Where LLM Agents Fail and How They can Learn From Failures" (arXiv:2509.25370, submitted September 29, 2025), not a Cartwheel-only fixture. The paper distinguishes AgentErrorTaxonomy (classification), AgentErrorBench (annotated trajectories) and AgentDebug (debugging framework). At this step we consult the published classification as a comparison; we are not installing or executing AgentDebug. Abstract verified at https://arxiv.org/abs/2509.25370; detailed taxonomy comparison still pending.

### External taxonomy comparison — proposal for student discussion

Read AgentErrorTaxonomy Appendix A.2, Table 2, and the root-cause discussion in https://arxiv.org/html/2509.25370v1#A2. The published taxonomy separates memory, reflection, planning, action and system errors. The following are our interpretive comparisons, not validated diagnoses of internal modules:

| External lens | Connection to our observed Cartwheel evidence |
| --- | --- |
| Retrieval failure | 0101 answers a policy question without obtaining the needed policy; 0157 does not recover a product search. Our modes specify the user-visible failure more precisely. |
| Outcome misinterpretation | 0176 reverses delivered/eligibility values; 0182 treats impossible dates as normal. These support our record-interpretation mode without proving an internal reflection module caused them. |
| Constraint ignorance | Wrong product/store matching and arbitrary purchase selection violate the user's identifying constraints. Keep the distinctions useful for our evaluator. |
| Parameter error | 0202/0200 pass store="1" to a search expecting a store name, receive not_found, and retry. This recoverable tool-argument issue is not covered by our ten modes; proposed as an observation for human disposition, not a new accepted mode. |
| Tool/environment errors | An empty result or failed tool call alone is not a model failure. Distinguish bad agent arguments, limited search behavior, corrupted records, and the assistant's response to them. |

The paper's emphasis on propagation reinforces our 0215 audit: the wrong crewneck match explains the $547 value; do not infer a required refund handoff for the requested headphones from that unrelated amount. This is an analytical comparison, not a counterfactual re-execution demonstrating causality.

Product-specific waiting language, irrelevant refund restrictions, and useful-versus-redundant clarification remain useful categories even without a direct external counterpart. No published category requires us to invent a Cartwheel failure or merge distinct approved modes. Proposed next decision: retain the ten-mode taxonomy and document recoverable invalid tool arguments as a coverage limitation/possible future focus, unless the student considers them important enough to add a mode. No new category, label, or agent behavior change applied. Added the paper link and the student's interest in the comparison to LEARNING_NOTES.md.

Student explicitly chose to keep recovered tool-argument errors documented outside the ten modes for now, because recovery succeeded. External taxonomy comparison complete for this pass; no eleventh mode or additional labels added. Carry this coverage limitation into the review summary. Next: make the approved 100-by-10 judgments visible in the app and finalize/persist/synchronize them with explicit evidence limitations and preserved review history.

### Approved label import and UI completion

Student explicitly authorized updating the app and importing approved labels while preserving observations/corrections. Added a validated, idempotent import from the latest append-only approved review per formal trace. Finalized the ten modes with versioned history; French recovery has an explicitly approved, visible limited-evidence exception (one confirmed positive, below three). Imported 100 labels per mode into analysis/state/labels/ with source-review provenance. Earlier provisional review records, revisions, original observations, and unrelated course-example label files remain intact. Observation-file SHA-256 before/after import is recorded in approved_label_import.json and matched after verification; the deleted 0206 note remains inactive.

The Review view now displays each sampled turn's complete approved checklist, evidence, and failure-present badges; originating observations show supporting taxonomy links only where actually linked and currently present. Labels includes a formal-trace selector, evidence, explicit approval/sync state, and the limited-evidence notice. Progress shows 100/100 labeled traces and 1000/1000 judgments. Existing open-code statuses remain separate from structured-label outcomes.

Uploaded 1,000 scores to local Langfuse using stable trace/mode score IDs and independently read back matching values/comments for all 1,000; zero pending. Accounted for asynchronous ingestion using bounded read-only retries instead of mistaking flush for persistence. Rerun dry check finds zero new labels and 1,000 already imported. Verified every final label equals the latest approved review, including all audit corrections. No agent or judge model calls ran.

Verification: 32 focused offline tests passed across app/import, normalization, translations and scenario context; an additional focused import run checked preservation of unrelated course-example labels. Tests use temporary state and simulated score clients. Live checks read original Langfuse traces and wrote/read the authorized final scores. Browser checked Labels/Taxonomy/Progress, corrected 0051, one-positive warning, completion counts, and zero console errors. The restarted app is running at http://127.0.0.1:8021. Remaining homework work is written report/interface-comparison updates and the student's recording/learning retrospective; no commits or agent changes made.
