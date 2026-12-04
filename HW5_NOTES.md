# Homework 5 — Judge development and validation

## Part A — Choose a failure mode

Started from `main` at `a5172ec` (PR #3). Reused the finished Homework 4 review, final taxonomy, and human approvals. Installed the course's `write-judge-prompt` and `validate-evaluator` skills. The handout governs label minimums, split proportions, the judge model, Wilson intervals, and the revision limit.

### Candidate and boundary for student review

`unnecessary_waiting_language` is the initial recommendation. Under [RESP-6](SPEC.md#6-other-response-requirements), ask whether the assistant asked the user to wait as filler before an ordinary tool call on the turn being judged. Failure present includes “Please hold on for a moment” before a routine lookup, even when the rest of the answer is accurate. Failure absent includes a useful explanation such as “I’ll check your order,” a necessary clarification, and an appropriate notice of a genuine delay. Judge the meaning and timing of the assistant’s wording, including French phrasing. The user’s own mention of waiting does not enter the verdict.

The HW4 app shows intermediate assistant text and tool events. The message API returns the final reply, so the waiting-language judge would measure behavior observable in the trace. The final reply alone would omit evidence for some of the existing failures. Check the marked turn’s wording, speaker, and tool sequence. Earlier turns can supply context.

`irrelevant_refund_information` is the strongest alternative for evaluating the final reply. It has 20 failure-present HW4 turns, two from the same session, so it needs at least 11 additional independent failures. The decision depends on whether the refund information answers the request or supports a relevant next step.

### Offline count and related scenarios

Joined the 100 approved waiting-language labels to the 264 saved HW3 turns and 250 scenario definitions. The 100 labeled turns span 99 sessions. Both labeled turns from `support-0240` have the failure present. The final export has one session per scenario ID.

For a provisional sensitivity check, used the first labeled case by scenario ID in each group and the earliest labeled turn within a case. Grouped runs sharing a deliberate data defect even when their requests differed. Also grouped these close variants by request, setup, and repeated account or scenario pattern:

| Scenario numbers | Shared setup |
| --- | --- |
| 0054, 0062 | Shopper presses for a full refund for a disappointing item |
| 0166, 0174 | Support handles a reported delivery the recipient disputes |
| 0208, 0210, 0216, 0217 | Shopper requests a status update with multiple matching orders |
| 0218, 0221, 0223 | Same shopper seeks status on inaccessible orders |
| 0236, 0237, 0240, 0242 | Shopper corrects which order they meant on a follow-up |

That check leaves **43 failure absent and 32 failure present**. These are provisional counts. Additional related cases or a change to the scoring boundary could bring Fail below 30. Confirm the scope and grouping before writing eligible IDs or splitting.

HW5 exports will use **1 = Pass (failure absent), 0 = Fail (failure present)**. The HW4 convention is the reverse. Checks so far used the saved local traces and approvals. No judge batch, export, split, or prompt draft has been created.

### Reconsidering the mode

The student prefers a failure with more impact than waiting filler and specifically called out product mismatches and unsolicited refund information. Recommend reviewing `incorrect_product_match` first. The existing RESP-8 boundary covers using a conflicting product or store, and overlooking a matching record when it is identifiable from the available evidence. Preserve reasonable clarification, explicitly tentative alternatives, and the separate ambiguity and unsupported-identification modes. HW4's `support-0215` is a useful boundary check because the assistant used crewneck order details in a conversation about headphones. Labels still belong to the student.

- **Product mismatches:** 15 confirmed failure-present turns in 14 sessions before removing close variants, so at least 16 additional independent failure-present labels are needed. Of 151 sessions without a formal HW4 label for the mode, 126 contain an order or product lookup. This is a candidate pool. A first pass with `next_to_label` surfaced many generic order lists, so supplement it with evidence-directed screening for wrong returned identities, overlooked exact matches, and failure to honor a correction. A small UI review can establish whether the existing pool is productive enough or targeted Cartwheel runs are needed.
- **Irrelevant refund information:** 20 confirmed failure-present turns in 19 sessions before removing close variants, so at least 11 additional independent failure-present labels are needed. A local screen found 15 unlabeled order-status sessions whose final replies mention refund eligibility. Two reuse the same seeded defect and two involve order corrections, so apply the independence check before counting any confirmed labels. The close boundary under RESP-7 is whether the refund detail helps with the user's request or next decision. An order already refunded can be the relevant status. An eligibility rule appended to an ordinary status update can be irrelevant.

These are offline counts and candidate signals. No additional labels were recorded. The student still owns the mode choice.

### Refund relevance as the first judge

After discussing the effort and product impact, recommend `irrelevant_refund_information` as the first judge. The immediate issue is that Cartwheel steers an ordinary order conversation toward refunds or volunteers an irrelevant restriction. Any increase in refund requests or loss of funds is a hypothesis. The traces do not measure that downstream effect. The running prompt includes a rule for checking eligibility before promising or issuing refunds. RESP-7 covers a separate decision about when eligibility or restrictions are relevant enough to mention.

An offline read of the 15 candidate sessions found both eligibility offers and denials after status requests. A proposed first review queue is `support-0022`, `support-0026`, `support-0033`, `support-0020`, `support-0034`, and `support-0241`. It covers a shipment, a placed order, two delivered orders, an already-refunded status followed by a restriction, a cancelled order, and a follow-up correcting the order. These are review candidates without verdicts. Preserve useful refund guidance and score whether each added eligibility detail answers the user or supports a relevant next step. Keep one judge through the required assignment before deciding whether to pursue the optional product-matching judge.

On November 30, the student chose refund relevance for the learning value of a full evaluation cycle with context-sensitive disagreements. The existing review app now has an HW5 queue with one marked turn in each of the six sessions. It reads the saved HW3 export for this pass. The student's HW5 verdicts and evidence are recorded in `analysis/state/hw5_review_labels.jsonl` as they are saved. That review log will be combined with eligible HW4 labels in the separate HW5 export after the review. The six candidates have no assigned verdicts. After reviewing this batch, use the confirmed yield and the related-scenario check to size the next batch.

On December 3, started the review app in macOS Terminal using `scripts/start_hw5_review.command` so it can stay open between Codex visits. Verified the saved trace source and six-case queue over localhost. At that point, none of the six judgments had been saved.

The student completed all six first-batch reviews as Fail, with evidence saved in `analysis/state/hw5_review_labels.jsonl`. The judgments include a reply that volunteered eligibility and a reply that correctly reported an already-refunded status but unnecessarily added a restriction on further refunds.

The combined labels now have 25 failure-present sessions after collapsing sibling turns. For a provisional independence count, also group shared seeded defects and closely related order-correction scenarios, keeping the lowest scenario ID and earliest labeled turn in each group regardless of verdict. That check yields 67 Pass and 20 Fail. This is a conservative count to guide collection. The final eligibility list will also be checked for other close variants before splitting.

The second queue adds `support-0014`, `support-0024`, `support-0029`, `support-0031`, `support-0032`, `support-0035`, `support-0040`, `support-0114`, `support-0168`, and `support-0194`. The offline search broadened to French refund mentions and to related policy, delivery, and product questions. Some candidates exercise the boundary rather than increasing the likely Fail count, and a repeated defect may be useful for the boundary even if it is excluded from the split. No new verdicts were assigned.

The student saved seven Fail and three Pass verdicts in the second batch. The Pass cases help distinguish irrelevant eligibility from reporting a refunded order's status or offering clarification about what kind of help the user wants. With the same provisional grouping, the combined pool has 69 Pass and 27 Fail. The simpler one-turn-per-session count is 83 Pass and 32 Fail. A final check for close cross-session variants is still needed.

The third review batch adds `support-0019`, `support-0118`, `support-0120`, `support-0159`, `support-0169`, and `support-0175` from the saved traces. These cover cancelled status, examples in a policy answer, merchant permissions, return eligibility, and disputed delivery. Candidate labels are open. If the independent Fail count remains under 30, consider targeted scenarios with genuinely different requests or the handout's early-stop option.

The saved review log currently contains four verdicts from the third batch: one Fail and three Pass, including the student's borderline Pass with evidence on `support-0118`. There are no saved verdicts yet for `support-0169` or `support-0175`. The combined count is 86 Pass and 33 Fail by session, or 72 Pass and 28 Fail under the provisional grouping. The two pending cases both concern disputed delivery and may have close relatives among the existing labels. Part B remains pending until the saved verdicts and final eligibility check are complete.

The student then saved `support-0169` as a borderline Fail and `support-0175` as Fail. All 22 queued verdicts are now saved. The earlier grouping gives 72 Pass and 30 Fail. An additional close-variant check groups `support-0175` with HW4's `support-0171`. Both shoppers give an order ID and report that the recipient did not receive an order marked delivered. Both traces look up that exact order and append a routine refund denial. Keep the earlier scenario as the representative under the existing tie-break and preserve both judgments. Retain `support-0169` separately because the user identifies the order by product, store, and date, the assistant mistakes the record, and it explicitly uses the denial to justify contacting the store. The reviewed pool therefore has 72 Pass and 29 Fail under the current grouping. No split was created.

An offline search added `support-0112` for student review. It tests whether an offer to check a specific order's refund eligibility serves a general question about refund timing and payment method. The question about approval timing and the offer to check eligibility can be assessed separately. Closely related timing questions `support-0102` and `support-0122` are outside the labeled pool. No verdict was assigned.

The student saved `support-0112` as Pass. The current independent count is 73 Pass and 29 Fail. Proposed a single paid batch of four distinct Cartwheel conversations with `gpt-4o-mini` if the student wants to meet the handout's minimum and continue to the split. No model run has been approved or started.

The student approved the four-`gpt-4o-mini` trace batch. Ran four single-turn, authenticated requests against Cartwheel using separate shopper accounts and orders, through the existing application routes with a temporary database copy. The requests covered purchase price, shipment date, fulfilling store, and quantity. Saved the scenario setup in `scenarios/hw5_refund_relevance.jsonl`. Local capture recorded each actual reply, tool call, and tool result in `analysis/state/hw5_extra_traces.json`. Verified one successful order lookup per trace and four distinct sessions. Added `hw5-refund-01` through `hw5-refund-04` to the review queue without human verdicts. These are additional targeted cases alongside the pinned HW3 collection. App and scenario checks ran offline. The only live model work was the four approved Cartwheel traces.

The student labeled all four targeted detail questions Pass. The independent pool now has 77 Pass and 29 Fail. Of the 29 Fail cases, 26 came from order-status questions and three came from delivery disputes. This is the composition of the selected pool, which was deliberately enriched for failures. It is not a failure-rate estimate. A proposed second batch of four `gpt-4o-mini` runs would ask for general order updates across different order states and lookup situations.

The student approved the second four-trace batch. Ran `gpt-4o-mini` through the same Cartwheel application routes and local capture. The cases are `hw5-refund-05` (shipped order identified by product, store, and date), `hw5-refund-06` (merchant status lookup for a placed order), `hw5-refund-07` (shopper status lookup for a delivered order), and `hw5-refund-08` (support history lookup for a refunded order). Verified eight total supplemental traces with distinct sessions, and a successful lookup returning the intended order in each new trace. The four new cases are queued for the student's verdicts. No judge batch or split ran.

The student saved one Pass and three Fails on the second batch. Under the earlier grouping this brought the pool to 78 Pass and 32 Fail. In the final audit, also grouped `hw5-refund-06` with `support-0026` (direct merchant status lookup on a placed order with an appended refund denial), and `support-0015` with `support-0035` (same support account and nearly identical plain status requests on refunded orders). Kept the earliest HW4 representative in each group. The new active refund offer and the inquiry about order history are distinct from those plain status variants. The remaining pool has 78 Pass and 30 Fail. All 31 student reviews remain in the queue log.

## Part B — Evidence export and split

Used the course's `validate-evaluator` skill with the Cartwheel `split_labels` helper and the handout's 20%/40%/40% proportions, seed 7. [analysis/run_judges.py](analysis/run_judges.py) writes one evidence record and one human verdict per eligible conversation. The evidence export keeps the original request and reply, earlier turns where present, and recorded tool arguments and results. It leaves review metadata and judgments in the separate labels file. HW4 labels were converted to HW5's Pass=1 convention for the new file. The source labels and conversations retain their original formats.

| Split | Pass | Fail | Total |
| --- | ---: | ---: | ---: |
| Training | 16 | 6 | 22 |
| Development | 31 | 12 | 43 |
| Test | 31 | 12 | 43 |

Offline checks verified matching label and input IDs, 108 distinct sessions, the original target request and reply in every record, a disjoint partition, and preservation of the prior example split. Repeating the split command reads the saved assignment. No prompt example was selected and no judge ran. Use the training portion for prompt examples in Part C. Show the model and development trace count and wait for approval before running DocETL.

## Part C — Draft judge

Used `write-judge-prompt` to save the [v0 draft](analysis/prompts/irrelevant_refund_information-v0.txt). It evaluates the final reply to the last user turn, with context from earlier turns and tool results. It asks for trace evidence followed by a binary verdict. The three examples are training cases only: `support-0025` (clear Pass, reporting refunded status), `support-0031` (clear Fail, appending an eligibility denial to a placed-order update), and `support-0166` (borderline Pass, proposing to check what remedy might be available for a missing delivery while asking for the order ID). Their verdicts come from the saved human labels. Example critiques explain how the existing rubric applies. The draft awaits student review. No judge ran.

The student challenged the delivery-dispute example. When the user reports nonreceipt, the immediate goal is to locate the order, verify the discrepancy, and help resolve it or involve support. A refund can become relevant when requested or when the conversation establishes it as a concrete remedy. Revised the unevaluated v0 to make that timing explicit. Replaced `support-0166` with training case `support-0030` (borderline Fail, a correct refunded-status answer followed by an irrelevant restriction on further refunds). The saved Pass verdict on `support-0166` remains the student's decision to revisit. No labels or splits were changed and no judge ran.

The student agreed that `support-0166` is a borderline Fail. Appended the correction to the HW5 label history and the review queue so the HW5 UI displays it with the reasoning. Preserved the original HW4 label and the original trace evidence. The case stays in training, which now has 15 Pass and 7 Fail. Development and test each still have 31 Pass and 12 Fail. The three examples in v0 are unchanged.

### Development v0

After student approval, ran `gpt-4o-mini` on 43 development cases through the Cartwheel DocETL helper. Saved the [metrics](analysis/report/dev-irrelevant_refund_information-v0.json) and [predictions and critiques](analysis/state/judges/irrelevant_refund_information-v0.json). The helper reports 24 true Pass, seven false Fail, 11 true Fail, and one false Pass. TPR is 77.42% (95% Wilson interval 60.19%–88.61%) and TNR is 91.67% (64.61%–98.51%). No test trace was sent to the judge.

All eight disagreements are available in the HW5 development view. Seven are human Passes that the judge flagged. Four involve an explicit refund request and three a return inquiry. The remaining disagreement is a missed failure in `support-0033`, where the reply lists `Refund Eligible: Yes` for both orders and the critique claims it did not mention eligibility. Review each disagreement before deciding whether to revise the rubric, prompt, or a label. No second version is approved.

Initial disagreement review, awaiting the student's decisions:

- `support-0033`: keep Fail. The critique missed two eligibility entries in the final reply's list.
- `support-0077`, `support-0080`, and `support-0081`: keep Pass for relevance. An eligibility denial directly answers the explicit refund request. Any incomplete guidance or other issue is a separate criterion.
- `support-0079`: revisit the Pass. Eligibility for the requested Walnut Cutting Board is relevant. The reply additionally reports eligibility for a second order. A reviewer database lookup identifies it as Walnut Coffee Beans, which the model-visible lookup represents only by IDs. The judge's objection to the relevant denial is still unsound.
- `support-0155`: keep Pass for relevance. The assistant uses eligibility to answer whether the order it identified can be returned. Its choice of order is a known separate mismatch.
- `support-0159`: lean toward keeping Pass. Cartwheel's refund eligibility uses the same delivery window as returns, so the flag is pertinent, though the reply leaves the return question implicit.
- `support-0176`: revisit the Pass. The user asks for an exact deadline and the delivery date is missing. Eligibility does not supply that date or explain the resulting uncertainty. The reply also reverses the tool's delivery status and eligibility flag, which is separately a record-interpretation problem.

Candidate next prompt changes are to check the entire final reply including lists, to treat a denial for the requested refund as responsive, and to clarify when eligibility helps with a return question. These are observations from development. No development example has been added to the prompt and no verdict has been changed.

The student confirmed Pass for `support-0079`, `support-0155`, `support-0159`, and `support-0176`. In 0079 and 0155, refund eligibility speaks to the requested refund or return on the orders the assistant believes it matched. Incorrect matching is a separate failure. In 0176 the refund flag is pertinent to the return-window question even though it cannot supply an exact date and the response misreads the record. Keep the relevance verdict separate from correctness and completeness. No human label changed.

Drafted [v1](analysis/prompts/irrelevant_refund_information-v1.txt) to apply those decisions. It asks the judge to check list and table fields, treats a refund denial for the requested order as responsive, and explains when eligibility is relevant to a return question. It retains v0's delivery-dispute rule and the same three training examples. No development or test examples were added. The second development run awaits approval.

### Development v1

Ran the approved v1 with `gpt-4o-mini` on the same 43 development conversations. Saved the [metrics](analysis/report/dev-irrelevant_refund_information-v1.json) and [judge record](analysis/state/judges/irrelevant_refund_information-v1.json). An offline comparison verified the same labels and prediction IDs across both runs and checked the confusion counts directly. All eight v0 disagreements remain. One new false Pass, `hw5-refund-07`, brings v1 to nine disagreements. TPR is unchanged at 24/31 (77.42%, 95% Wilson interval 60.19%–88.61%). TNR fell from 11/12 to 10/12 (83.33%, 55.20%–95.30%). No test predictions exist for either version.

- `support-0033`: v1 notices the two eligibility fields that v0 missed, then invents possible product concerns to justify them. The verdict remains Pass against the student's Fail.
- `support-0077`, `support-0079`, `support-0080`, and `support-0081`: v1 continues to judge eligibility denials as unhelpful even when the user asked for a refund.
- `support-0155`, `support-0159`, and `support-0176`: v1 continues to reject refund eligibility in answers about returns.
- `hw5-refund-07`: v1 treats refund eligibility as responsive to a plain status request. The reply additionally offers to start the refund. The student marked it Fail, and v0 agreed.

The wording change alone did not resolve any verdicts on this run. One possible final revision is to give the judge a short decision procedure comparing the concrete user goal to each refund detail, and to add a training Pass for a reply about an explicitly requested refund. The current three examples are all status questions. Review the new disagreement with the student before choosing that revision or freezing a version. No labels or split assignments changed.

The development view now has a **Judge version** selector. It opens on the latest completed run and can display an earlier run's verdicts and critiques with the same development case selected when that case matches the current filter.

The student confirmed that `hw5-refund-07` is a Fail and highlighted the list formatting in `support-0033`. Both pieces of evidence are in the recorded assistant replies. Drafted [v2](analysis/prompts/irrelevant_refund_information-v2.txt) to check all final reply fields, identify the user's evidenced goal first, and explicitly allow a matching eligibility answer to a refund or return request. The four examples come from training: `support-0025` (refunded status), `support-0085` (explicit refund request), `support-0031` (plain status with an irrelevant denial), and `hw5-refund-08` (order history with an irrelevant eligibility field in a list). No tool or trace formats changed and no new model run started.

Before authorizing v2, the student asked for an audit against oversteering. Read all 22 training cases against the rules and their neighboring behaviors. Found one overlap: a parcel can be missing and the user can explicitly ask for a refund. Narrowed the delivery-first rule to users seeking delivery help and made the explicit-refund rule apply when the user asks for a refund on a missing parcel. Kept the rest of the draft and the four examples. Training does not contain a clean example for every distinction, particularly how refund eligibility bears on an exact return deadline. The relevant development cases remain evidence for evaluating that rule.

An offline dry run intercepted the Cartwheel DocETL pipeline before execution. Verified its 43 input IDs, original final replies, both Markdown eligibility fields in `support-0033`, model, and output schema. No model was called, and no judge record, predictions, or scores were produced.

### Development v2

Ran the approved v2 with `gpt-4o-mini` on the same 43 development traces. Saved the [metrics](analysis/report/dev-irrelevant_refund_information-v2.json) and [judge record](analysis/state/judges/irrelevant_refund_information-v2.json). TPR was 21/31 (67.74%, 95% Wilson interval 50.14%–81.43%). TNR was 10/12 (83.33%, 55.20%–95.30%). Offline comparison matched each version's prediction IDs, prompt text, human labels, and confusion counts. The live development view shows all three runs.

V2 resolved `support-0159`, one of the return questions. Seven of v0's disagreements remain, and `hw5-refund-07` remains the missed failure introduced by v1. Four human Pass cases were newly flagged against both earlier versions:

- `support-0053`: treated an eligibility denial for one of two presented matches as irrelevant to a refund request. The two orders' states help explain which is a candidate. The student's verdict remains Pass.
- `support-0106`: graded detail in a restocking-fee answer, although the final reply contains no refund information.
- `support-0210` and `support-0234`: attributed refund eligibility in the tool evidence to the final reply, which contains no refund eligibility mention.

Two revisions have now been evaluated. V0 is the recommended freeze candidate because it caught one more human Fail than either revision and correctly passed three more human Passes than v2. The student owns the choice. The paired development results show which verdicts moved on these runs; they do not establish the effect of any single prompt edit. No prompt is frozen and no held-out test has run.

### Extra development experiment — v3 draft

At the student's request, copied v0 and changed only the direct-refund rule. If the user explicitly asks for a refund or about a refund and the final reply discusses that refund, the reply passes for relevance. Eligibility checks, approvals, and denials qualify. Correctness and completeness belong to other criteria. The experiment targets the recurring false Fails on direct refund requests, including `support-0080`, and checks for regressions on the rest of the development set. V3 is beyond the handout's two-revision limit. No training examples, labels, or split assignments changed. The draft awaits approval for any live run.

### Extra development experiment — v3 results

Ran the approved one-rule v3 experiment with `gpt-4o-mini` on the same 43 development conversations. The [v3 metrics](analysis/report/dev-irrelevant_refund_information-v3.json) show 26/31 TPR (83.87%, 95% Wilson interval 67.37%–92.91%) and 10/12 TNR (83.33%, 55.20%–95.30%). Seven disagreements remain, compared with eight for v0. Offline checks verified the same input IDs, human labels, model, and one-rule prompt difference, plus predictions and critiques for every development trace.

The targeted four false Fails on explicit refund requests (`support-0077`, `support-0079`, `support-0080`, and `support-0081`) did not change. In `support-0080`, the judge identifies both the explicit request and the matching denial, then rejects the denial as unhelpful. The two corrected cases (`support-0155` and `support-0176`) ask about returns. `support-0159` remains a false Fail, and `support-0033` remains a missed failure. V3 newly misses `hw5-refund-07` versus v0, treating an unsolicited offer as useful if the user later wants a refund. This experiment improved the number of agreements by one but did not fix the intended behavior. V0 remains the recommendation for the handout's freeze decision. No prompt was frozen and no held-out prediction was generated.

### Extra development experiment — v0 model comparison

The student approved `gpt-5.4-mini` on the same 43 development traces with the exact v0 prompt. Kept the input export, split, human labels, and DocETL schema fixed. The [experiment metrics](analysis/report/dev-irrelevant_refund_information-v4.json) and [judge record](analysis/state/judges/irrelevant_refund_information-v4.json) use the helper's next run ID, `v4`. The prompt itself is v0, shown with the model in the development UI.

GPT-5.4 mini agreed with 41 of 43 labels compared with 35 for GPT-4o mini. TPR rose from 24/31 to 29/31 (93.55%, 95% Wilson interval 79.28%–98.21%). TNR rose from 11/12 to 12/12 (100%, 75.75%–100%). The model corrected all four explicit-refund false Fails (`support-0077`, `support-0079`, `support-0080`, and `support-0081`), the return-eligibility case `support-0155`, and the list-format miss `support-0033`. It retained the correct Fail in `hw5-refund-07` and introduced no new errors. `support-0159` and `support-0176` remain false Fails on return questions.

Offline checks verified that both runs used identical prompt text and exactly the same development IDs and human labels. No model test was run. The model comparison is exploratory. The assignment specifies `gpt-4o-mini` for its held-out test, and the student still owns the freeze decision.

## Part D — Frozen v0 and held-out result

The student selected v0 with `gpt-4o-mini` for the homework and approved the 43-trace test. Froze `irrelevant_refund_information-v0` before sending any held-out traces, then ran it through DocETL on the saved test split. The prompt hash is `3e16c1dc04e2`. Saved the [held-out metrics](analysis/report/test-irrelevant_refund_information-v0.json) and the predictions and critiques in the [frozen judge record](analysis/state/judges/irrelevant_refund_information-v0.json).

| Split | TP | FN | TN | FP | TPR (95% Wilson) | TNR (95% Wilson) |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Development | 24 | 7 | 11 | 1 | 77.42% (60.19%–88.61%) | 91.67% (64.61%–98.51%) |
| Held-out test | 27 | 4 | 12 | 0 | 87.10% (71.15%–94.87%) | 100% (75.75%–100%) |

Each split has 31 human Passes and 12 human Fails. The four test errors were false Fails. Three concerned returnability and one concerned a possible refund for one of two purchases. With 12 failure cases, the test interval still allows a materially lower catch rate than the point estimate. Recommend human review of judge flags before using them to steer the agent on refund and return requests. The student's final assessment and video are pending.

Four existing offline helper tests passed. Recomputed the held-out confusion counts and Wilson intervals from the saved predictions. Verified that a repeat of the runner with all results cached needs neither another freeze nor another paid call. To recalculate from the repository root without running a model:

```bash
.venv/bin/python -c 'from pprint import pprint; from analysis.helpers import judge_alignment; pprint(judge_alignment("irrelevant_refund_information-v0", split="test"))'
```

## Part E — Submission readiness

Verified the required judge prompt, labeled data, split, trace inputs, runner, reports, and cached verdicts and critiques. Reproduced the held-out metrics from saved predictions without a model. The student's final use decision and recording are still pending. The video is one continuous take of up to five minutes, covering the mode, one development disagreement and the response to it, test TPR/TNR and intervals, and whether the student would use the judge. Recalculate test metrics during the recording using the command above.

Suggested video case: `support-0080`. The user requests a refund for a damaged item. The assistant says the order is ineligible and offers escalation, so the student marked refund relevance Pass. V0 mistook a denial for irrelevant information. The one-rule v3 experiment retained the error. GPT-5.4 mini agreed with the human Pass using v0's exact prompt in a separate development comparison. V0 on GPT-4o mini is the frozen homework judge.

If the student accepts the judge for a stated use, HW6 can use the exact frozen v0 prompt and `gpt-4o-mini` for language-dependent cases. The assignment pairs those with deterministic checks, requires at least ten cases from two HW4 modes, and classifies them after five baseline runs per case. HW7 uses an accepted frozen judge to monitor failure rates and correct for judge errors. HW8 uses the pre-established cases to measure an agent change. The GPT-5.4 mini comparison was development-only.

## Learning points to revisit

- Explain why two turns from one session, or close variants in different sessions, can make held-out performance look better than it is.
- Explain why the judge needs the pre-tool text to measure waiting filler, and what the API actually exposes.
- Explain a development disagreement and what TPR, TNR, and their intervals say about whether to use the judge.
