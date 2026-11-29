# Homework 4 — Review summary

## What I reviewed

I completed a formal sample of **100 distinct turn traces** from the 264 final HW3 traces in Langfuse. The review interface grouped turns into conversations so I could see earlier context, while keeping labels attached to individual traces.

The sample used five non-overlapping selections: 15 uniform random picks, 15 cluster representatives, 30 role-balanced picks (10 each for Shopper, Merchant, and Support), 25 depth-search examples and close negatives, and 15 final random picks. The selection history is in `analysis/state/sample_manifest.json`.

I had already reviewed 88 traces before formal sampling began. We preserved that work and recorded prior exposure rather than treating all selections as fresh. The role batch reused 27 existing reviews and added three new ones. The final 15 were drawn from previously unreviewed sessions, excluding known earlier exposure.

## Final taxonomy and results

I kept **10 failure modes**, rather than merging distinct problems just to reach the handout's suggested 5–8. Each mode received a failure-present or failure-absent judgment on every formal trace: **1,000 human-approved judgments**, saved locally and verified in Langfuse. These are assisted human judgments, not automated judge outputs or independent double annotation.

| Failure mode | Failure present | Sample fraction |
| --- | ---: | ---: |
| `unnecessary_waiting_language` | 41 | 41% |
| `irrelevant_refund_information` | 20 | 20% |
| `missed_required_escalation` | 17 | 17% |
| `incorrect_product_match` | 15 | 15% |
| `ungrounded_policy_response` | 14 | 14% |
| `unsupported_order_record_interpretation` | 13 | 13% |
| `redundant_information_request` | 5 | 5% |
| `unresolved_order_ambiguity` | 4 | 4% |
| `unsupported_product_identification` | 3 | 3% |
| `failed_cross_language_search_recovery` | 1 | 1% |

These are **sample fractions**, not population prevalence estimates. Focused searches deliberately changed the sample composition, and several modes can occur in one trace. Definitions, supporting annotations, examples, boundaries, requirement sources, and proposed evaluator types are in `analysis/state/patterns.json`.

## Decisions that improved the taxonomy

We broadened `incorrect_product_match` to include overlooking an identifiable matching order, as well as answering about the wrong product. In **support-0213**, the tool returned Compact Planner order 4206 from Atlas Stationery, but the response failed to acknowledge it. During **support-0214**, I also pushed back on a proposed move to order-record interpretation. We kept it under matching and clarified that reviewer-added names can help verify returned IDs without implying the agent saw those names.

We rejected an incorrect-matching search suggestion for **support-0143**: a Support user had not specified a store, so exact-title results from several stores were acceptable. A hidden scenario target was not a user constraint.

A later confidence audit removed some overbroad labels. For example, an eligibility flag can support a refund decision under the tool contract; it does not automatically require another policy lookup. Necessary order-ID questions also remain acceptable. Original open-code observations were preserved even when the final taxonomy judgment differed.

## Specification changes

Review exposed expectations that needed to be explicit. We updated `SPEC.md` for waiting filler (RESP-6), refund relevance (RESP-7), matching and disambiguation (RESP-8), policy grounding (RESP-9), reusing supplied information (RESP-10), and reasonable search recovery (RESP-11). Supporting annotation IDs include, respectively:

- `5558c32d-2b4d-487e-a0ba-3243330d0351`
- `3c33ab69-3df4-4646-a2da-4348fec09e92`
- `46ae45b3-be2d-49e2-bbdf-3c876377c765`
- `bdb5e531-e001-4807-a5a9-88c1ecd6d877`
- `c7881828-05db-45e0-b4d3-e71a613fc006`
- `959d0ba7-e7d0-4b39-8bb1-f24a7546c6b9`

These are retrospective product-requirement clarifications. Updating the spec did not change the agent or the prompts that produced these traces.

## Stability, limitations, and takeaway

The final 15 traces revealed **one previously unseen consequential mode**: failed cross-language search recovery, confirmed in **support-0157**. Other findings extended already observed problems. We therefore did not add another fresh batch.

The French recovery mode has only one confirmed positive, below the handout's three-example minimum. I chose to retain it with that limitation visible. Some modes also have fewer than three strong close negatives; the evidence gaps are documented in the taxonomy. Reviewer database enrichment is clearly separated from recorded tool evidence and may not reconstruct historical data exactly.

We compared our categories with the published AgentDebug taxonomy and documented recovered tool-argument mistakes outside the ten modes. Optional Raindrop Workshop inspection was not performed.

My biggest takeaway was the value of close negatives: examples should catch the behavior I want to change without penalizing nearby behavior I want to preserve. The custom UI made those comparisons much easier by keeping conversations, readable tool results, translations, and my notes together. The interface decisions and remaining limitation are documented in `analysis/report/interface_comparison.md`.
